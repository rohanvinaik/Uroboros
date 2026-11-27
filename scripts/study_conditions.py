"""Validator for the OPTIONAL pre-run study conditions document.

The document is operator-declared context supplied to capture before a run.
It records declared workload and controlled factors only. It is kept apart
from observed facts and hidden grades, and it is never an input to public
generation: store the validated result in the archive, not in generation input.

Annotation is optional. To run without one, simply omit the file; this module
is only called when a file was supplied. Nothing here evaluates code, infers
labels, or scores anything. Operators state values; we only check shape.

Format (JSON, version "uroboros-study/1"):

  {
    "format": "uroboros-study/1",
    "operation_types": ["refactor", "bugfix"],      # required, may be empty
    "comparison_axes": ["model", "prompt"],         # required, may be empty
    "conditions": {"temperature": "0.2"},           # optional, str -> scalar
    "predicted_difficulty": {"label": "hard",       # optional
                             "rationale": "..."},
    "comparison_group": "batch-7",                  # optional, string
    "external_measures": [                          # optional list
      {"name": "...", "value": 12.5, "units": "...",
       "basis": "...", "issuer": "...", "standing": "..."}
    ]
  }

External measures are attributed claims, not facts we verified: name, value,
units, basis, issuer and standing are all required together, and standing
must say explicitly what authority the issuer claims.

Stable family/project identity is managed by the case already and is not part
of this document; unknown keys are rejected so it cannot sneak in here.
"""

import math

FORMAT = "uroboros-study/1"

TOP_KEYS = {
    "format",
    "operation_types",
    "comparison_axes",
    "conditions",
    "predicted_difficulty",
    "comparison_group",
    "external_measures",
}
REQUIRED_KEYS = ("format", "operation_types", "comparison_axes")
DIFFICULTY_KEYS = {"label", "rationale"}
MEASURE_KEYS = ("name", "value", "units", "basis", "issuer", "standing")


class StudyConditionsError(ValueError):
    """Raised when a study conditions document is malformed."""


def _nonempty_str(value, where):
    if not isinstance(value, str) or not value.strip():
        raise StudyConditionsError(f"{where} must be a non-empty string")
    return value


def _distinct_strings(value, where):
    if not isinstance(value, list):
        raise StudyConditionsError(f"{where} must be an array")
    out = []
    for i, item in enumerate(value):
        out.append(_nonempty_str(item, f"{where}[{i}]"))
    if len(set(out)) != len(out):
        raise StudyConditionsError(f"{where} entries must be distinct")
    return out


def _is_number(value):
    # bool is a subclass of int; a boolean is not a number here.
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _finite(value):
    return isinstance(value, int) or math.isfinite(value)


def _conditions(value):
    if not isinstance(value, dict):
        raise StudyConditionsError("conditions must be an object")
    out = {}
    for key, item in value.items():
        _nonempty_str(key, "conditions key")
        # Simple scalars only; null is rejected rather than treated as unset.
        if isinstance(item, (bool, str)) or (_is_number(item) and _finite(item)):
            out[key] = item
        else:
            raise StudyConditionsError(
                f"conditions[{key!r}] must be a string, boolean or finite number"
            )
    return out


def _difficulty(value):
    if not isinstance(value, dict):
        raise StudyConditionsError("predicted_difficulty must be an object")
    unknown = set(value) - DIFFICULTY_KEYS
    if unknown:
        raise StudyConditionsError(
            f"predicted_difficulty has unknown keys: {sorted(unknown)}"
        )
    if "label" not in value:
        raise StudyConditionsError("predicted_difficulty requires label")
    out = {"label": _nonempty_str(value["label"], "predicted_difficulty.label")}
    if "rationale" in value:
        out["rationale"] = _nonempty_str(
            value["rationale"], "predicted_difficulty.rationale"
        )
    return out


def _measures(value):
    if not isinstance(value, list):
        raise StudyConditionsError("external_measures must be an array")
    out = []
    for i, item in enumerate(value):
        where = f"external_measures[{i}]"
        if not isinstance(item, dict):
            raise StudyConditionsError(f"{where} must be an object")
        unknown = set(item) - set(MEASURE_KEYS)
        if unknown:
            raise StudyConditionsError(f"{where} has unknown keys: {sorted(unknown)}")
        missing = [k for k in MEASURE_KEYS if k not in item]
        if missing:
            raise StudyConditionsError(f"{where} is missing {missing}")
        measure = {}
        for key in MEASURE_KEYS:
            if key == "value":
                v = item[key]
                if not _is_number(v) or not _finite(v):
                    raise StudyConditionsError(
                        f"{where}.value must be a finite number (zero is allowed)"
                    )
                measure[key] = v
            else:
                measure[key] = _nonempty_str(item[key], f"{where}.{key}")
        out.append(measure)
    return out


def validate(data):
    """Validate a parsed study conditions document and return a clean dict.

    Raises StudyConditionsError on any problem. Never evaluates anything and
    never fills in values the operator did not declare.
    """
    if not isinstance(data, dict):
        raise StudyConditionsError("study document must be an object")
    unknown = set(data) - TOP_KEYS
    if unknown:
        raise StudyConditionsError(f"unknown keys: {sorted(unknown)}")
    for key in REQUIRED_KEYS:
        if key not in data:
            raise StudyConditionsError(f"missing required key: {key}")
    if data["format"] != FORMAT:
        raise StudyConditionsError(f"format must be {FORMAT!r}")

    out = {
        "format": FORMAT,
        "operation_types": _distinct_strings(
            data["operation_types"], "operation_types"
        ),
        "comparison_axes": _distinct_strings(
            data["comparison_axes"], "comparison_axes"
        ),
    }
    if "conditions" in data:
        out["conditions"] = _conditions(data["conditions"])
    if "predicted_difficulty" in data:
        out["predicted_difficulty"] = _difficulty(data["predicted_difficulty"])
    if "comparison_group" in data:
        out["comparison_group"] = _nonempty_str(
            data["comparison_group"], "comparison_group"
        )
    if "external_measures" in data:
        out["external_measures"] = _measures(data["external_measures"])
    return out
