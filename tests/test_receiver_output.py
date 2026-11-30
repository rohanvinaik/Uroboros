"""Tests for receiver_output.repetition and the Ollama stream observation in model.chat."""

import json
import unittest
from unittest import mock

from uroboros.harness import model, receiver_output


def _block(n: int) -> str:
    base = "abcdefghijklmnopqrstuvwxyz0123456789-"
    return (base * (n // len(base) + 1))[:n]


class FakeResp:
    def __init__(self, lines):
        self.lines = [json.dumps(x).encode() + b"\n" if isinstance(x, dict) else x for x in lines]
        self.read_count = 0
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.closed = True
        return False

    def __iter__(self):
        for line in self.lines:
            self.read_count += 1
            yield line


def _chunk(content="", thinking="", done=False, **extra):
    message = {"role": "assistant", "content": content}
    if thinking:
        message["thinking"] = thinking
    return {"message": message, "done": done, **extra}


class DetectorTests(unittest.TestCase):
    def test_periodic_with_partial_final_cycle(self):
        period = 2227
        block = _block(period)
        text = "preamble unrelated " + block * 4 + block[:500]
        found = receiver_output.repetition(text)
        self.assertIsNotNone(found)
        self.assertEqual(found["code"], "receiver:exact_output_repetition")
        self.assertEqual(found["period_bytes"], period)
        self.assertGreaterEqual(found["copies"], 4)
        self.assertGreaterEqual(found["repeated_bytes"], period * 4)
        self.assertEqual(len(found["block_sha256"]), 64)

    def test_overlapping_expected_period(self):
        block = _block(100)
        found = receiver_output.repetition(block * 12)
        self.assertIsNotNone(found)
        self.assertEqual(found["period_bytes"] % 100, 0)
        self.assertGreaterEqual(found["copies"], 4)

    def test_one_and_two_repeats_rejected(self):
        block = _block(600)
        self.assertIsNone(receiver_output.repetition(block))
        self.assertIsNone(receiver_output.repetition(block * 2))

    def test_unrelated_text_rejected(self):
        text = "".join(str(i * 7919 % 10007) + "," for i in range(1200))
        self.assertIsNone(receiver_output.repetition(text))

    def test_whitespace_rejected(self):
        self.assertIsNone(receiver_output.repetition(" " * 8000))
        self.assertIsNone(receiver_output.repetition("\n" * 8000))

    def test_short_rejected(self):
        self.assertIsNone(receiver_output.repetition(_block(64) * 8))

    def test_body_prefix_uses_direct_authorized_slots_and_ignores_quoted_delimiters(self):
        prefix = '{"bodies":{"closed":[{"value":"} [\\\""}],"open":[{"value":"cut'
        self.assertEqual(receiver_output.body_prefix(prefix, ["closed", "open"]),
                         {"closed_bodies": ["closed"], "open_body": "open"})
        self.assertIsNone(receiver_output.body_prefix(prefix, ["closed"]))
        self.assertIsNone(receiver_output.body_prefix(prefix.replace('"open"', '"closed"'), ["closed"]))


class StreamTests(unittest.TestCase):
    def _chat(self, lines):
        resp = FakeResp(lines)
        payload = {"model": "m", "messages": [], "stream": True, "options": {}}
        with mock.patch("urllib.request.urlopen", return_value=resp):
            result = model.chat("http://x", payload, 5.0, api="ollama")
        return result, resp

    def test_terminal_stream_keeps_telemetry(self):
        lines = [
            _chunk(content="hel", thinking="hmm"),
            _chunk(content="lo"),
            _chunk(content="!", done=True, done_reason="stop", prompt_eval_count=3, eval_count=4,
                   eval_duration=2_000_000, total_duration=5_000_000, load_duration=1_000_000),
        ]
        (content, telemetry), _ = self._chat(lines)
        self.assertEqual(content, "hello!")
        self.assertEqual(telemetry["done_reason"], "stop")
        self.assertEqual(telemetry["prompt_tokens"], 3)
        self.assertEqual(telemetry["output_tokens"], 4)
        self.assertEqual(telemetry["api"], "ollama")
        self.assertNotIn("receiver_output", telemetry)

    def test_early_stop_ignores_later_chunks(self):
        block = _block(200)
        lines = [_chunk(content="intro ")]
        lines += [_chunk(content=block) for _ in range(8)]
        lines += [_chunk(content="LATE") for _ in range(5)]
        lines.append(_chunk(done=True, done_reason="stop"))
        (content, telemetry), resp = self._chat(lines)
        self.assertNotIn("LATE", content)
        self.assertLess(resp.read_count, len(lines))
        self.assertEqual(telemetry["api"], "ollama")
        evidence = telemetry["receiver_output"]
        self.assertEqual(evidence["code"], "receiver:exact_output_repetition")
        self.assertEqual(evidence["channel"], "content")
        self.assertNotIn("done_reason", telemetry)
        self.assertNotIn("output_tokens", telemetry)
        self.assertTrue(resp.closed)

    def test_thinking_channel_not_mixed_into_reply(self):
        block = _block(200)
        lines = [_chunk(thinking=block) for _ in range(8)]
        lines.append(_chunk(done=True))
        (content, telemetry), _ = self._chat(lines)
        self.assertEqual(content, "")
        self.assertEqual(telemetry["receiver_output"]["channel"], "thinking")

    def test_invalid_json_refused(self):
        with self.assertRaises(model.TransportError):
            self._chat([_chunk(content="a"), b"not json\n"])

    def test_incomplete_stream_refused(self):
        with self.assertRaises(model.TransportError) as ctx:
            self._chat([_chunk(content="a"), _chunk(content="b")])
        self.assertIn("bad_stream", str(ctx.exception))

    def test_active_stream_is_closed_at_elapsed_deadline(self):
        resp = FakeResp([_chunk(content="a"), _chunk(content="b"), _chunk(content="c", done=True)])
        payload = {"model": "m", "messages": [], "stream": True, "options": {}}
        with mock.patch("urllib.request.urlopen", return_value=resp) as urlopen, mock.patch.object(
            model.time, "monotonic", side_effect=[0, 0, 1, 4, 5]
        ):
            with self.assertRaisesRegex(model.TransportError, "stream_deadline"):
                model.chat("http://x", payload, 5.0, api="ollama")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 5.0)
        self.assertEqual(resp.read_count, 2)
        self.assertTrue(resp.closed)

    def test_nonstring_content_refused(self):
        with self.assertRaises(model.TransportError):
            self._chat([{"message": {"content": 5}, "done": False}])

    def test_nonstream_payload_unchanged(self):
        payload = {"model": "m", "messages": [], "stream": False, "options": {}}
        raw = {"message": {"content": "ok"}, "done_reason": "stop", "eval_count": 2}
        with mock.patch.object(model, "_post", return_value=raw) as post:
            content, telemetry = model.chat("http://x", payload, 5.0, api="ollama")
        post.assert_called_once()
        self.assertEqual(content, "ok")
        self.assertEqual(telemetry["done_reason"], "stop")

    def test_request_payload_stream_false(self):
        payload, _ = model.request_payload("ollama", "m", [], None, {}, None, "")
        self.assertIs(payload["stream"], False)


if __name__ == "__main__":
    unittest.main()
