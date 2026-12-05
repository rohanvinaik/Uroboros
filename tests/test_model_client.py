"""The one Ollama client reports only what came back (uroboros/model_client.py). No test calls a real Ollama."""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from uroboros import model_client
from uroboros.model_client import DEFAULT_HOST, MODEL, chat, classify


class _StubServer(ThreadingHTTPServer):
    received: list[dict]
    response: tuple[int, bytes]


class _Stub(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        server = self.server
        assert isinstance(server, _StubServer)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        server.received.append({"path": self.path, "payload": json.loads(raw.decode("utf-8"))})
        status, body = server.response
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # keep test output quiet
        pass


@pytest.fixture
def stub():
    server = _StubServer(("127.0.0.1", 0), _Stub)
    server.received = []
    server.response = (200, b"{}")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def _url(server) -> str:
    host, port = server.server_address
    return f"http://{host}:{port}"


def _serve(server, status: int, body: dict | bytes) -> None:
    raw = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    server.response = (status, raw)


MESSAGES = [{"role": "user", "content": "say hi"}]


def test_classify_error_is_unavailable_whatever_the_reason():
    assert classify("stop", "boom") == "unavailable"
    assert classify("length", "boom") == "unavailable"


def test_classify_stop_is_replied():
    assert classify("stop", None) == "replied"


def test_classify_length_is_reply_incomplete():
    assert classify("length", None) == "reply_incomplete"


def test_classify_other_or_missing_reason_is_unavailable():
    assert classify(None, None) == "unavailable"
    assert classify("load", None) == "unavailable"


def test_chat_stop_is_replied(stub):
    _serve(stub, 200, {"message": {"role": "assistant", "content": "hi there"},
                       "done_reason": "stop", "prompt_eval_count": 7, "eval_count": 3})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "replied"
    assert reply.text == "hi there"
    assert reply.done_reason == "stop"
    assert reply.prompt_tokens == 7
    assert reply.reply_tokens == 3
    assert reply.error is None
    sent = stub.received[0]
    assert sent["path"] == "/api/chat"
    assert reply.request == sent["payload"]


def test_chat_length_is_reply_incomplete(stub):
    _serve(stub, 200, {"message": {"content": "partial"}, "done_reason": "length",
                       "prompt_eval_count": 5, "eval_count": 32})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "reply_incomplete"
    assert reply.text == "partial"
    assert reply.reply_tokens == 32
    assert reply.error is None


def test_chat_http_500_is_unavailable(stub):
    _serve(stub, 500, {"error": "model crashed"})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "unavailable"
    assert reply.text == ""
    assert reply.done_reason is None
    assert reply.prompt_tokens is None and reply.reply_tokens is None
    assert reply.error is not None and "500" in reply.error
    assert reply.request == stub.received[0]["payload"]


def test_chat_invalid_json_is_unavailable(stub):
    _serve(stub, 200, b"not json at all")
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "unavailable"
    assert reply.text == ""
    assert reply.error is not None


def test_chat_transport_error_on_closed_port_is_unavailable():
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    reply = chat(MESSAGES, num_predict=32, timeout=2, host=f"http://127.0.0.1:{port}")
    assert reply.code == "unavailable"
    assert reply.text == ""
    assert reply.error is not None
    assert reply.request["model"] == MODEL


def test_optional_keys_absent_when_none(stub):
    _serve(stub, 200, {"message": {"content": "x"}, "done_reason": "stop"})
    chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    payload = stub.received[0]["payload"]
    assert payload == {
        "model": MODEL,
        "messages": MESSAGES,
        "stream": False,
        "options": {"temperature": 0.0, "num_predict": 32},
    }


def test_optional_keys_present_when_given(stub):
    _serve(stub, 200, {"message": {"content": "x"}, "done_reason": "stop"})
    schema = {"type": "object"}
    reply = chat(MESSAGES, num_predict=8, timeout=5, format=schema, num_ctx=4096,
                 think=False, host=_url(stub), temperature=0.5)
    payload = stub.received[0]["payload"]
    assert payload["format"] == schema
    assert payload["think"] is False
    assert payload["options"] == {"temperature": 0.5, "num_predict": 8, "num_ctx": 4096}
    assert reply.request == payload


def test_host_defaults_to_environment_then_constant(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    assert model_client._resolve_host(None) == DEFAULT_HOST
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")
    assert model_client._resolve_host(None) == "http://127.0.0.1:9"
    assert model_client._resolve_host("http://127.0.0.1:7") == "http://127.0.0.1:7"


def test_host_without_scheme_gets_http_prefix(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:11434")
    assert model_client._resolve_host(None) == "http://127.0.0.1:11434"
    assert model_client._resolve_host("localhost:9") == "http://localhost:9"


def test_unavailable_without_transport_error_names_done_reason(stub):
    _serve(stub, 200, {"message": {"content": "partial"}, "done_reason": "load"})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "unavailable"
    assert reply.text == ""
    assert reply.done_reason == "load"
    assert reply.error == "done_reason: load"


def test_missing_done_reason_error_says_none(stub):
    _serve(stub, 200, {"message": {"content": "x"}})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "unavailable"
    assert reply.error == "done_reason: None"


def test_the_thinking_the_timings_and_the_content_as_returned_are_kept(stub):
    _serve(stub, 200, {"message": {"content": "hi", "thinking": "let me think"}, "done_reason": "stop",
                       "total_duration": 9, "load_duration": 1, "prompt_eval_duration": 2, "eval_duration": 3})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.text == "hi" and reply.content == "hi" and reply.thinking == "let me think"
    assert reply.timings == {"total_duration": 9, "load_duration": 1, "prompt_eval_duration": 2, "eval_duration": 3}


def test_the_content_is_kept_unblanked_for_a_done_reason_that_makes_the_reply_unavailable(stub):
    _serve(stub, 200, {"message": {"content": "partial", "thinking": "hmm"}, "done_reason": "load"})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.code == "unavailable" and reply.text == "" and reply.content == "partial" and reply.thinking == "hmm"
    assert reply.timings is None


def test_what_did_not_come_back_is_none_not_empty(stub):
    _serve(stub, 200, {"message": {"content": "x"}, "done_reason": "stop"})
    reply = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert reply.thinking is None and reply.timings is None
    stub.response = (500, b"{}")
    down = chat(MESSAGES, num_predict=32, timeout=5, host=_url(stub))
    assert down.content is None and down.thinking is None and down.timings is None
