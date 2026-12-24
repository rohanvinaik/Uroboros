import copy
import unittest

from scripts.study_conditions import StudyConditionsError, validate


def base():
    return {
        "format": "uroboros-study/1",
        "operation_types": ["refactor", "bugfix"],
        "comparison_axes": ["model"],
    }


def measure(**over):
    m = {
        "name": "pass_rate",
        "value": 0.5,
        "units": "fraction",
        "basis": "public benchmark split A",
        "issuer": "Example Lab",
        "standing": "self-reported by issuer, not independently verified",
    }
    m.update(over)
    return m


class ValidDocuments(unittest.TestCase):
    def test_minimal(self):
        self.assertEqual(validate(base()), base())

    def test_empty_arrays_allowed(self):
        d = base()
        d["operation_types"] = []
        d["comparison_axes"] = []
        self.assertEqual(validate(d), d)

    def test_full(self):
        d = base()
        d["conditions"] = {"temperature": 0.2, "tools": True, "mode": "agent"}
        d["predicted_difficulty"] = {"label": "hard", "rationale": "legacy code"}
        d["comparison_group"] = "batch-7"
        d["external_measures"] = [measure()]
        self.assertEqual(validate(d), d)

    def test_difficulty_label_only(self):
        d = base()
        d["predicted_difficulty"] = {"label": "easy"}
        self.assertEqual(validate(d), d)

    def test_zero_measure_value_ok(self):
        d = base()
        d["external_measures"] = [measure(value=0), measure(name="b", value=0.0)]
        self.assertEqual(len(validate(d)["external_measures"]), 2)

    def test_zero_condition_value_ok(self):
        d = base()
        d["conditions"] = {"retries": 0}
        self.assertEqual(validate(d)["conditions"]["retries"], 0)

    def test_input_not_mutated(self):
        d = base()
        d["conditions"] = {"a": 1}
        snapshot = copy.deepcopy(d)
        validate(d)
        self.assertEqual(d, snapshot)


class Malformed(unittest.TestCase):
    def bad(self, d):
        with self.assertRaises(StudyConditionsError):
            validate(d)

    def test_not_object(self):
        for v in (None, [], "x", 3, True):
            self.bad(v)

    def test_missing_required(self):
        for key in ("format", "operation_types", "comparison_axes"):
            d = base()
            del d[key]
            self.bad(d)

    def test_wrong_format(self):
        d = base()
        d["format"] = "uroboros-study/2"
        self.bad(d)

    def test_unknown_key(self):
        d = base()
        d["family"] = "x"
        self.bad(d)

    def test_arrays_wrong_type(self):
        for key in ("operation_types", "comparison_axes"):
            for v in (None, "a", {"a": 1}, 0, False):
                d = base()
                d[key] = v
                self.bad(d)

    def test_array_items_bad(self):
        for item in ("", "  ", None, 0, False, 1.5, ["a"], {}):
            d = base()
            d["operation_types"] = [item]
            self.bad(d)

    def test_array_duplicates(self):
        d = base()
        d["comparison_axes"] = ["model", "model"]
        self.bad(d)

    def test_conditions_not_object(self):
        for v in (None, [], "x", 0, False):
            d = base()
            d["conditions"] = v
            self.bad(d)

    def test_conditions_null_and_nested(self):
        for v in (None, [], {}, [1]):
            d = base()
            d["conditions"] = {"k": v}
            self.bad(d)

    def test_conditions_empty_key(self):
        d = base()
        d["conditions"] = {"": 1}
        self.bad(d)

    def test_conditions_nonfinite(self):
        for v in (float("nan"), float("inf")):
            d = base()
            d["conditions"] = {"k": v}
            self.bad(d)

    def test_difficulty_bad(self):
        for v in (
            None,
            "hard",
            [],
            {},
            {"rationale": "x"},
            {"label": ""},
            {"label": None},
            {"label": 1},
            {"label": "a", "score": 3},
            {"label": "a", "rationale": None},
        ):
            d = base()
            d["predicted_difficulty"] = v
            self.bad(d)

    def test_comparison_group_bad(self):
        for v in (None, "", " ", 0, False, ["a"]):
            d = base()
            d["comparison_group"] = v
            self.bad(d)

    def test_measures_not_array(self):
        for v in (None, {}, "x", 0, False):
            d = base()
            d["external_measures"] = v
            self.bad(d)

    def test_measure_not_object(self):
        for v in (None, "x", 1, []):
            d = base()
            d["external_measures"] = [v]
            self.bad(d)

    def test_measure_missing_field(self):
        for key in ("name", "value", "units", "basis", "issuer", "standing"):
            m = measure()
            del m[key]
            d = base()
            d["external_measures"] = [m]
            self.bad(d)

    def test_measure_unknown_field(self):
        d = base()
        d["external_measures"] = [measure(extra=1)]
        self.bad(d)

    def test_measure_null_fields(self):
        for key in ("name", "value", "units", "basis", "issuer", "standing"):
            d = base()
            d["external_measures"] = [measure(**{key: None})]
            self.bad(d)

    def test_measure_empty_strings(self):
        for key in ("name", "units", "basis", "issuer", "standing"):
            d = base()
            d["external_measures"] = [measure(**{key: "  "})]
            self.bad(d)

    def test_measure_boolean_as_number(self):
        for v in (True, False):
            d = base()
            d["external_measures"] = [measure(value=v)]
            self.bad(d)

    def test_measure_string_number(self):
        d = base()
        d["external_measures"] = [measure(value="0.5")]
        self.bad(d)

    def test_measure_nonfinite(self):
        for v in (float("nan"), float("inf"), float("-inf")):
            d = base()
            d["external_measures"] = [measure(value=v)]
            self.bad(d)


if __name__ == "__main__":
    unittest.main()
