import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("lru_trace_check.py")


def put(key):
    return {"op": "set", "key": key}


def get(key, hit):
    return {"op": "get", "key": key, "hit": hit}


class Tests(unittest.TestCase):
    def run_fixture(self, trace, capacity, expected_exit):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "trace.json"
            fixture.write_text(json.dumps(trace), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(CLI), str(fixture),
                                     "--capacity", str(capacity)],
                                    capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, expected_exit, result.stderr)
        return json.loads(result.stdout) if expected_exit != 2 else result.stderr

    def test_zero_flags_retained_entries(self):
        trace = [put(x) for x in "abcd"] + [get(x, True) for x in "abcd"]
        report = self.run_fixture(trace, 0, 1)
        self.assertEqual([x["step"] for x in report["mismatches"]], [5, 6, 7, 8])

    def test_zero_consistently_misses(self):
        trace = [put("a"), get("a", False), put("a"), get("a", False)]
        self.assertEqual(self.run_fixture(trace, 0, 0)["reads"], 2)

    def test_get_refreshes_order(self):
        self.run_fixture([put("a"), put("b"), get("a", True), put("c"),
                          get("b", False), get("a", True), get("c", True)], 2, 0)

    def test_overwrite_refreshes_order_without_growing(self):
        self.run_fixture([put("a"), put("b"), put("a"), put("c"),
                          get("b", False), get("a", True)], 2, 0)

    def test_clear_evicts_all_keys(self):
        self.run_fixture([put("a"), {"op": "clear"}, get("a", False)], 1, 0)

    def test_mismatch_cannot_alter_the_reference_state(self):
        self.assertEqual(self.run_fixture([put("a"), get("a", False), get("a", True)], 1, 1)
                         ["mismatches"], [{"step": 2, "expected_hit": True, "observed_hit": False}])

    def test_reads_must_be_boolean_and_present(self):
        self.assertIn("Boolean hit", self.run_fixture([get("a", 1)], 1, 2))
        self.assertIn("no observed reads", self.run_fixture([put("a")], 1, 2))

    def test_invalid_capacity(self):
        self.assertIn("nonnegative integer", self.run_fixture([get("a", False)], -1, 2))
