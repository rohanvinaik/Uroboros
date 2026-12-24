"""Campaign environment identity, with enumerated volatile identifier exclusions.

Policy 1 excludes only invocation/session identifiers below. Their presence and
hashed values remain in the raw inventory. Every other variable, including model,
Python, sandbox, locale and resource configuration, participates in comparison.
Values are hashed rather than disclosed. No prefix rule, incident waiver, ignored
exception, or mutation of the process environment is permitted. The campaign
records this policy and compares stable_digest before and after every live cell.
"""

from __future__ import annotations

import hashlib
import json

POLICY = "uroboros.campaign-environment/1"
VOLATILE_IDENTIFIERS = {
    "CODEX_TOOL_CALL_ID": "tool invocation identity",
    "CODEX_THREAD_ID": "conversation identity",
    "CODEX_TURN_ID": "turn identity",
    "CODEX_SESSION_ID": "client session identity",
    "CLAUDE_CODE_SESSION_ID": "client session identity",
    "GEMINI_SESSION_ID": "client session identity",
    "TERM_SESSION_ID": "terminal session identity",
    "ITERM_SESSION_ID": "terminal session identity",
}


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fingerprint(environment):
    """Return raw and comparison identities without disclosing environment values."""
    if not isinstance(environment, dict) or any(type(k) is not str or type(v) is not str
                                                for k, v in environment.items()):
        raise ValueError("campaign:environment_invalid")
    raw = {key: _digest(value) for key, value in sorted(environment.items())}
    stable = {key: value for key, value in raw.items() if key not in VOLATILE_IDENTIFIERS}
    return {"policy": POLICY, "exclusion_policy": dict(VOLATILE_IDENTIFIERS),
            "raw": raw, "raw_digest": _digest(raw), "stable": stable,
            "stable_digest": _digest({"policy": POLICY, "exclusions": VOLATILE_IDENTIFIERS, "values": stable})}


def compare(before, after):
    """Name policy/configuration drift; session-only changes are recorded separately."""
    if before["policy"] != after["policy"] or before["exclusion_policy"] != after["exclusion_policy"]:
        return {"status": "drifted", "code": "campaign:environment_policy_changed"}
    changed = [key for key in sorted(set(before["raw"]) | set(after["raw"]))
               if before["raw"].get(key) != after["raw"].get(key)]
    meaningful = [key for key in changed if key not in VOLATILE_IDENTIFIERS]
    return {"status": "drifted" if meaningful else "matched", "configuration_changed": meaningful,
            "volatile_changed": [key for key in changed if key in VOLATILE_IDENTIFIERS]}
