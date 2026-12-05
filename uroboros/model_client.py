"""The one Ollama client (docs/BUILD_SPEC.md, L0), used by reader.py, review.py and writer.py.

It reports only what came back, with the Writer codes from codes.py (replied, reply_incomplete, unavailable). It
retries nothing and supplies no defaults for num_predict or timeout: the caller passes both, and budgets come from
budget.py. The host is the explicit `host` argument, else the OLLAMA_HOST environment variable, else DEFAULT_HOST.
Standard library only.
"""

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

from uroboros import codes

MODEL = "qwen3.5:4b"
DEFAULT_HOST = "http://localhost:11434"  # overridden by the OLLAMA_HOST environment variable if set


@dataclass(frozen=True)
class Reply:
    code: str  # one of codes.codes_of("writer"): "replied", "reply_incomplete", "unavailable"
    text: str  # the message content returned ("" when unavailable)
    done_reason: str | None
    prompt_tokens: int | None  # Ollama prompt_eval_count
    reply_tokens: int | None  # Ollama eval_count
    request: dict  # the exact JSON payload sent
    error: str | None  # the transport or HTTP error text when unavailable, else None
    content: str | None = None  # the message content as Ollama returned it, kept whatever the done_reason (text is "" when unavailable)
    thinking: str | None = None  # the message's thinking text, when Ollama returned one
    timings: dict | None = None  # Ollama's duration fields (total, load, prompt eval, eval), when it returned any


def classify(done_reason: str | None, error: str | None) -> str:
    """The Writer code for a response. An error is unavailable; "stop" is replied; "length" is reply_incomplete."""
    if error is not None:
        return "unavailable"
    if done_reason == "stop":
        return "replied"
    if done_reason == "length":
        return "reply_incomplete"
    return "unavailable"


def _resolve_host(host: str | None) -> str:
    """The explicit host argument wins, then OLLAMA_HOST, then DEFAULT_HOST. A host without a scheme gets http://."""
    if host is None:
        host = os.environ.get("OLLAMA_HOST", DEFAULT_HOST)
    if "://" not in host:
        host = f"http://{host}"
    return host


def _payload(
    messages: list[dict],
    *,
    num_predict: int,
    temperature: float,
    format: dict | None,
    num_ctx: int | None,
    think: bool | None,
    model: str,
) -> dict:
    options: dict = {"temperature": temperature, "num_predict": num_predict}
    if num_ctx is not None:
        options["num_ctx"] = num_ctx
    payload: dict = {"model": model, "messages": messages, "stream": False, "options": options}
    if format is not None:
        payload["format"] = format
    if think is not None:
        payload["think"] = think
    return payload


def _post(url: str, payload: dict, timeout: float) -> dict:
    """POST the payload and return the decoded JSON object. Raises on any transport, HTTP or decoding fault."""
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        body = response.read()
    decoded = json.loads(body.decode("utf-8"))
    if not isinstance(decoded, dict):
        raise ValueError("response is not a JSON object")
    return decoded


def _unavailable(payload: dict, error: str) -> Reply:
    return Reply(
        code="unavailable",
        text="",
        done_reason=None,
        prompt_tokens=None,
        reply_tokens=None,
        request=payload,
        error=error,
    )


TIMING_KEYS = ("total_duration", "load_duration", "prompt_eval_duration", "eval_duration")


def _timings(body: dict) -> dict | None:
    found = {key: body[key] for key in TIMING_KEYS if key in body}
    return found or None


def _from_body(payload: dict, body: dict) -> Reply:
    message = body.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str):
        return _unavailable(payload, "response has no message.content")
    thinking = message.get("thinking") if isinstance(message, dict) and isinstance(message.get("thinking"), str) else None
    timings = _timings(body)
    done_reason = body.get("done_reason")
    code = classify(done_reason, None)
    if code == "unavailable":
        # classify has no transport error to report, so the error names the cause: the done_reason that came back.
        return Reply(
            code=code,
            text="",
            done_reason=done_reason,
            prompt_tokens=body.get("prompt_eval_count"),
            reply_tokens=body.get("eval_count"),
            request=payload,
            error=f"done_reason: {done_reason}",
            content=content,
            thinking=thinking,
            timings=timings,
        )
    return Reply(
        code=code,
        text=content,
        done_reason=done_reason,
        prompt_tokens=body.get("prompt_eval_count"),
        reply_tokens=body.get("eval_count"),
        request=payload,
        error=None,
        content=content,
        thinking=thinking,
        timings=timings,
    )


def chat(
    messages: list[dict],
    *,
    num_predict: int,
    timeout: float,
    format: dict | None = None,
    temperature: float = 0.0,
    num_ctx: int | None = None,
    think: bool | None = None,
    host: str | None = None,
    model: str = MODEL,
) -> Reply:
    """One non-streaming chat call to {host}/api/chat. Never raises for model or transport faults."""
    payload = _payload(
        messages,
        num_predict=num_predict,
        temperature=temperature,
        format=format,
        num_ctx=num_ctx,
        think=think,
        model=model,
    )
    url = f"{_resolve_host(host)}/api/chat"
    try:
        body = _post(url, payload, timeout)
    except urllib.error.HTTPError as exc:
        reply = _unavailable(payload, f"HTTP {exc.code}: {exc.reason}")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        reply = _unavailable(payload, f"{type(exc).__name__}: {exc}")
    else:
        reply = _from_body(payload, body)
    assert reply.code in codes.codes_of("writer"), reply.code
    return reply
