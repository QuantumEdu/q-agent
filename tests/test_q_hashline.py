import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TOOL_PATH = ROOT_DIR / "tools" / "q-hashline" / "q_hashline.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL_PATH), *args],
        capture_output=True,
        text=True,
        cwd=str(ROOT_DIR),
    )


class TestQHashlineCLI(unittest.TestCase):
    def test_annotate_and_verify_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.py"
            sample.write_text("alpha = 1\nbeta = 2\ngamma = 3\n", encoding="utf-8")

            ann = run_cli("annotate", str(sample), "--json")
            self.assertEqual(ann.returncode, 0, ann.stderr)
            records = json.loads(ann.stdout)
            self.assertEqual(len(records), 3)
            self.assertEqual(records[1]["text"], "beta = 2")
            anchor_2 = records[1]["anchor"]

            ver = run_cli("verify", str(sample), "--anchor", anchor_2, "--json")
            self.assertEqual(ver.returncode, 0)
            self.assertTrue(json.loads(ver.stdout)["valid"])

    def test_verify_detects_drift_with_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.py"
            sample.write_text("line one\nline two\n", encoding="utf-8")
            records = json.loads(run_cli("annotate", str(sample), "--json").stdout)
            stale_anchor = records[1]["anchor"]

            # Simulate external edit shifting line 2
            sample.write_text("inserted\nline one\nline two\n", encoding="utf-8")
            ver = run_cli("verify", str(sample), "--anchor", stale_anchor, "--json")
            self.assertEqual(ver.returncode, 2)
            payload = json.loads(ver.stdout)
            self.assertFalse(payload["valid"])
            self.assertEqual(payload["mismatches"][0]["reason"], "hash-mismatch")

    def test_apply_single_and_range_edit_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "module.py"
            sample.write_text("a = 1\nb = 2\nc = 3\nd = 4\n", encoding="utf-8")
            records = json.loads(run_cli("annotate", str(sample), "--json").stdout)

            res = run_cli(
                "apply",
                str(sample),
                "--anchor", records[1]["anchor"],
                "--end-anchor", records[2]["anchor"],
                "--replace", "bc = 23",
                "--json",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(sample.read_text(encoding="utf-8"), "a = 1\nbc = 23\nd = 4\n")

    def test_apply_refuses_stale_anchor_without_modifying_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "module.py"
            sample.write_text("x = 1\ny = 2\n", encoding="utf-8")
            records = json.loads(run_cli("annotate", str(sample), "--json").stdout)
            stale_anchor = records[0]["anchor"]

            sample.write_text("x = 999\ny = 2\n", encoding="utf-8")
            res = run_cli(
                "apply",
                str(sample),
                "--anchor", stale_anchor,
                "--replace", "x = 2",
                "--json",
            )
            self.assertEqual(res.returncode, 2)
            self.assertEqual(sample.read_text(encoding="utf-8"), "x = 999\ny = 2\n")

    def test_apply_batch_edits_json_and_overlap_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "batch.txt"
            sample.write_text("one\ntwo\nthree\nfour\n", encoding="utf-8")
            records = json.loads(run_cli("annotate", str(sample), "--json").stdout)

            edits_file = Path(tmp) / "edits.json"
            edits_file.write_text(json.dumps([
                {"anchor": records[0]["anchor"], "replace": "ONE"},
                {"anchor": records[2]["anchor"], "end_anchor": records[3]["anchor"], "replace": "THREE_FOUR"},
            ]), encoding="utf-8")

            res = run_cli("apply", str(sample), "--edits-json", str(edits_file), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(sample.read_text(encoding="utf-8"), "ONE\ntwo\nTHREE_FOUR\n")

            # Overlapping ranges must be rejected with exit 2
            records2 = json.loads(run_cli("annotate", str(sample), "--json").stdout)
            overlap_file = Path(tmp) / "overlap.json"
            overlap_file.write_text(json.dumps([
                {"anchor": records2[0]["anchor"], "end_anchor": records2[1]["anchor"], "replace": "A"},
                {"anchor": records2[1]["anchor"], "replace": "B"},
            ]), encoding="utf-8")
            ov = run_cli("apply", str(sample), "--edits-json", str(overlap_file), "--json")
            self.assertEqual(ov.returncode, 2)
            self.assertEqual(json.loads(ov.stdout)["reason"], "overlapping-edits")

    def test_invalid_anchor_and_missing_file_exit_1(self) -> None:
        missing = run_cli("annotate", "/nonexistent/path/file.py")
        self.assertEqual(missing.returncode, 1)

        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "f.py"
            sample.write_text("hello\n", encoding="utf-8")
            bad = run_cli("verify", str(sample), "--anchor", "not-an-anchor")
            self.assertEqual(bad.returncode, 1)


if __name__ == "__main__":
    unittest.main()
