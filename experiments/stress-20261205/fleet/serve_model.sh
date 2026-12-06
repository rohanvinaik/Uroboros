#!/usr/bin/env bash
# The model server for the fleet run: a second `ollama serve` beside Rohan's service, which is never touched.
#
#   serve_model.sh          start it, in the foreground, owned by owned-run (it closes with its owner; start this with the
#                           runner's own background mechanism, never with nohup or disown)
#   serve_model.sh check    from the pilot node, through the fleet's own run: GET /api/tags lists qwen3.5:4b
#
# His service listens on 127.0.0.1:11434 and is left alone. This one binds to the laptop's tailnet IPv4 only, port 11435,
# shares the installed models (same user, same ~/.ollama), and answers four requests at once.
#
# His service's settings, read 2026-12-05 from its launch environment (~/Library/LaunchAgents/sh.brew.ollama.plist, and the
# running process's environment): OLLAMA_FLASH_ATTENTION=1 and OLLAMA_KV_CACHE_TYPE=q8_0. No other OLLAMA_* variable is set
# there, in particular no OLLAMA_CONTEXT_LENGTH: the context length (32768 on its runner) is the server default or the
# request's, so the second server, with the same defaults, takes the same. These two are set below; if the plist changes, so
# does this.
set -euo pipefail

IP="$(tailscale ip -4 | head -n 1)"
PORT=11435
MODEL="qwen3.5:4b"
PILOT="${PILOT_NODE:-squishhub}"
FLEET="${SQUISHOS_FLEET:-$HOME/Projects/SquishOS/.venv/bin/squishos-fleet}"

case "${1:-serve}" in
  serve)
    [ -n "$IP" ] || { echo "no tailnet IPv4 (tailscale ip -4 printed nothing)" >&2; exit 2; }
    echo "serving on ${IP}:${PORT} (his service on 127.0.0.1:11434 is not touched)" >&2
    exec "$HOME/Projects/SquishOS/ops/agents/bin/owned-run" --label uroboros-corpus-model -- \
      env OLLAMA_HOST="${IP}:${PORT}" OLLAMA_NUM_PARALLEL=4 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve
    ;;
  check)
    out="$("$FLEET" run "$PILOT" --timeout 60 -- "curl -s --max-time 20 http://${IP}:${PORT}/api/tags")"
    if printf '%s' "$out" | grep -q "\"${MODEL}\""; then
      echo "ok: ${PILOT} sees ${MODEL} at http://${IP}:${PORT}"
    else
      echo "NOT OK: ${PILOT} did not list ${MODEL} at http://${IP}:${PORT} (got: ${out:0:200})" >&2
      exit 1
    fi
    ;;
  *) echo "usage: serve_model.sh [serve|check]" >&2; exit 2 ;;
esac
