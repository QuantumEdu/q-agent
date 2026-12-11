"""Deterministic fixtures for the experimental paths C and D."""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals" / "fast_track"))
from check_sqlite import rejects_orphan
from prototype import Check, Signals, run


def check(source):
    return Check((sys.executable, "-c", source))


class FastTrackExperimentTests(unittest.TestCase):
    def fresh_candidate(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        (self.root / "defaults.txt").write_text("1")

    def setUp(self):
        self.fresh_candidate()

    def run_case(self, name, variant, checks=(), signals=None, **kwargs):
        return run(name, self.root, checks, signals or Signals(), variant=variant, **kwargs)

    def test_read_docs_and_coherent_four_file_change(self):
        for variant in ("expanded", "minimal"):
            cases = {
                "read": {"answer.txt": "The default is 1."},
                "docs": {"README.md": "Set the default explicitly."},
                "coherent": {f"default_{i}.txt": "2" for i in range(4)},
            }
            for name, files in cases.items():
                with self.subTest(variant=variant, case=name):
                    self.fresh_candidate()

                    def edit(files=files):
                        for path, content in files.items():
                            (self.root / path).write_text(content)
                        return Signals()

                    expected = {**files, "defaults.txt": "1"}
                    checks = (check(
                        "from pathlib import Path; "
                        f"assert {{p.name: p.read_text() for p in Path.cwd().iterdir()}} == {expected!r}"
                    ),)
                    result = self.run_case(name, variant, checks, apply=edit)
                    self.assertTrue(result["verified"])
                    self.assertEqual(result["route"], variant)
                    self.assertEqual(len(result["checks"]), 1)

    def test_risk_cases_do_not_apply_or_verify(self):
        cases = {
            "ambiguous": Signals(ambiguous=True),
            "contract": Signals(public_contract=True),
            "transverse": Signals(unbounded=True),
            "missing": Signals(dependency_missing=True),
            "permission": Signals(permission_needed=True),
        }
        for variant in ("expanded", "minimal"):
            for name, risks in cases.items():
                with self.subTest(variant=variant, case=name):
                    result = self.run_case(
                        name, variant, (check("raise AssertionError"),), risks,
                        apply=lambda: self.fail("blocked task applied changes"),
                    )
                    self.assertEqual(result["route"], "full")
                    self.assertFalse(result["verified"])
                    self.assertEqual(result["checks"], [])

    def test_red_green_preserves_failure_and_does_not_replay_apply(self):
        checks = (check("from pathlib import Path; assert Path('defaults.txt').read_text() == '2'"),)
        for variant in ("expanded", "minimal"):
            with self.subTest(variant=variant):
                applied = []
                self.fresh_candidate()

                def apply(applied=applied):
                    applied.append("receipt")
                    return Signals()

                def repair():
                    (self.root / "defaults.txt").write_text("2")
                    return Signals()

                result = self.run_case("red-green", variant, checks, apply=apply, diagnose=repair)
                expanded = variant == "expanded"
                self.assertEqual(result["verified"], expanded)
                self.assertEqual([item["exit_code"] for item in result["checks"]], [1, 0] if expanded else [1])
                self.assertEqual(applied, ["receipt"])

    def test_red_red_leaves_candidate_for_full_flow(self):
        for variant, expected_checks in (("expanded", 2), ("minimal", 1)):
            with self.subTest(variant=variant):
                def edit():
                    (self.root / "defaults.txt").write_text("candidate")
                    return Signals()

                result = self.run_case(
                    "red-red", variant, (check("raise AssertionError"),), apply=edit, diagnose=Signals,
                )
                self.assertFalse(result["verified"])
                self.assertEqual(result["reasons"], ["verification_budget_exhausted"])
                self.assertEqual(len(result["checks"]), expected_checks)
                self.assertEqual(Path(result["workspace"], "defaults.txt").read_text(), "candidate")

    def test_discovered_risk_blocks_further_execution(self):
        result = self.run_case(
            "expanded scope", "expanded", (check("raise AssertionError"),),
            diagnose=lambda: Signals(public_contract=True, permission_needed=True),
        )
        self.assertEqual(result["reasons"], ["permission_needed", "public_contract"])
        self.assertEqual(len(result["checks"]), 1)
        self.assertFalse(result["verified"])

    def test_bugfix_can_require_reproduction_before_edit(self):
        state = self.root / "defaults.txt"
        green = check("from pathlib import Path; assert Path('defaults.txt').read_text() == '2'")

        def edit():
            state.write_text("2")
            return Signals()

        red = Check(green.argv, expected=1)
        result = self.run_case("reproduce", "expanded", (green,), red=red, apply=edit)
        self.assertTrue(result["verified"])
        self.assertEqual([item["exit_code"] for item in result["checks"]], [1, 0])
        result = self.run_case("reproduce", "expanded", (green,), red=red, apply=edit)
        self.assertEqual(result["reasons"], ["reproduction_not_observed"])
        self.assertFalse(result["verified"])

    def test_unavailable_verification_never_runs_repair(self):
        result = self.run_case(
            "missing executable", "expanded", (Check((str(self.root / "missing"),)),),
            diagnose=lambda: self.fail("missing prerequisite was ignored"),
        )
        self.assertEqual(result["reasons"], ["verification_unavailable"])
        self.assertFalse(result["verified"])

    def test_sqlite_convention(self):
        repo = Path(__file__).resolve().parents[1]
        fixture = repo / "evals/harness2/fixture"
        verifier = repo / "evals/fast_track"
        self.assertFalse(rejects_orphan(lambda: sqlite3.connect(":memory:")))
        checks = (check(
            "import sys; "
            f"sys.path[:0] = {[str(fixture), str(verifier)]!r}; "
            "from ticket_store import _connection; "
            "from check_sqlite import rejects_orphan; "
            "assert rejects_orphan(lambda: _connection('sample.sqlite3'))"
        ),)
        for variant in ("expanded", "minimal"):
            with self.subTest(variant=variant):
                self.fresh_candidate()
                self.assertTrue(self.run_case("convention", variant, checks)["verified"])
