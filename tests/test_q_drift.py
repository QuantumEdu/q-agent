import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TOOL_PATH = ROOT_DIR / "tools" / "q-drift" / "q_drift.py"


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, str(TOOL_PATH), *args],
        capture_output=True, text=True, cwd=cwd or str(ROOT_DIR),
    )


def build_tree(base, blueprint_refs, extra_files=None):
    """Create a fake repo root: BLUEPRINT.md + the given real files."""
    base = Path(base)
    (base / "BLUEPRINT.md").write_text(
        "# Blueprint\n\n" + "\n".join(blueprint_refs) + "\n", encoding="utf-8"
    )
    for rel in (extra_files or []):
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("real content\n", encoding="utf-8")
    return base


class TestQDriftCLI(unittest.TestCase):
    def test_clean_tree_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, [
                "See `tools/q-merge-gate/q_merge_gate.py` for the gate.",
                "Docs live in [the skill](skills/q-fuzz/SKILL.md).",
            ], extra_files=[
                "tools/q-merge-gate/q_merge_gate.py",
                "skills/q-fuzz/SKILL.md",
            ])
            proc = run_cli("--root", tmp, "--json")
            self.assertEqual(proc.returncode, 0)
            report = json.loads(proc.stdout)
            self.assertEqual(report["drift_found"], 0)

    def test_missing_file_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, [
                "See `tools/q-merge-gate/q_merge_gate.py` for the gate.",
                "See `tools/q-does-not-exist/missing.py` for the old plan.",
            ], extra_files=["tools/q-merge-gate/q_merge_gate.py"])
            proc = run_cli("--root", tmp, "--json")
            self.assertEqual(proc.returncode, 2)
            report = json.loads(proc.stdout)
            self.assertEqual(report["drift_found"], 1)
            finding = report["findings"][0]
            self.assertEqual(finding["kind"], "missing-file")
            self.assertEqual(finding["reference"],
                             "tools/q-does-not-exist/missing.py")

    def test_empty_file_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = build_tree(tmp, ["See `docs/empty.md`."],
                              extra_files=["docs/empty.md"])
            (base / "docs" / "empty.md").write_text("", encoding="utf-8")
            proc = run_cli("--root", tmp, "--json")
            self.assertEqual(proc.returncode, 2)
            report = json.loads(proc.stdout)
            self.assertEqual(report["findings"][0]["kind"], "empty-file")

    def test_human_output_lists_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, ["See `tools/gone.py`."])
            proc = run_cli("--root", tmp)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("DRIFT", proc.stdout)
            self.assertIn("tools/gone.py", proc.stdout)

    def test_missing_doc_path_errors(self):
        proc = run_cli("--root", ".", "--docs", "no-such-doc.md")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not found", proc.stderr)

    def test_no_docs_in_empty_tree_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli("--root", tmp, "--json")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("error", proc.stderr.lower())

    def test_placeholders_and_ranges_are_not_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, [
                "Tasks live in `odd/tasks/<feature>.md`.",
                "Dispatches 17 items (`audit/A01-A17.md`) in parallel.",
                "See `tools/q-merge-gate/q_merge_gate.py`.",
            ], extra_files=["tools/q-merge-gate/q_merge_gate.py"])
            proc = run_cli("--root", tmp, "--json")
            self.assertEqual(proc.returncode, 0)
            report = json.loads(proc.stdout)
            self.assertEqual(report["drift_found"], 0)

    def test_external_links_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_tree(tmp, [
                "See [EGM](https://github.com/google/elephant-goldfish-model).",
                "See `tools/q-merge-gate/q_merge_gate.py`.",
            ], extra_files=["tools/q-merge-gate/q_merge_gate.py"])
            proc = run_cli("--root", tmp, "--json")
            self.assertEqual(proc.returncode, 0)

    def test_check_cli_detects_unknown_flag_and_accepts_known(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = build_tree(tmp, [
                "Run `python3 tools/q-sample/sample.py --known-flag --ghost-flag`.",
            ], extra_files=["tools/q-sample/sample.py"])
            (base / "tools" / "q-sample" / "sample.py").write_text(
                "import argparse\np = argparse.ArgumentParser()\np.add_argument('--known-flag')\n",
                encoding="utf-8",
            )
            # Without --check-cli, existing behavior stays green
            default_proc = run_cli("--root", tmp, "--json")
            self.assertEqual(default_proc.returncode, 0)

            # With --check-cli, --ghost-flag is flagged
            cli_proc = run_cli("--root", tmp, "--check-cli", "--json")
            self.assertEqual(cli_proc.returncode, 2)
            report = json.loads(cli_proc.stdout)
            self.assertEqual(report["drift_found"], 1)
            self.assertEqual(report["findings"][0]["kind"], "unknown-cli-flag")
            self.assertIn("--ghost-flag", report["findings"][0]["reference"])

    def test_check_schema_detects_unknown_key_and_accepts_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = build_tree(tmp, [
                "Valid: `merge_gate.max_loc`. Drifted: `merge_gate.nonexistent_knob`.",
            ])
            (base / "templates").mkdir(parents=True, exist_ok=True)
            (base / "templates" / "q-agent.json").write_text(
                json.dumps({"merge_gate": {"max_loc": 500}}),
                encoding="utf-8",
            )
            # Opt-in only: default mode ignores schema keys
            self.assertEqual(run_cli("--root", tmp, "--json").returncode, 0)

            schema_proc = run_cli("--root", tmp, "--check-schema", "--json")
            self.assertEqual(schema_proc.returncode, 2)
            report = json.loads(schema_proc.stdout)
            self.assertEqual(report["drift_found"], 1)
            self.assertEqual(report["findings"][0]["kind"], "unknown-schema-key")
            self.assertEqual(report["findings"][0]["reference"], "merge_gate.nonexistent_knob")

    def test_check_schema_validates_host_and_project_rules_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = build_tree(tmp, [
                "Valid: `host.execution`, `host.mirror_stale_minutes`, `project_rules.path`, `observability.timezone`.",
                "Invalid: `host.bogus_flag`, `project_rules.unknown_key`.",
            ])
            (base / "templates").mkdir(parents=True, exist_ok=True)
            (base / "templates" / "q-agent.json").write_text(
                (ROOT_DIR / "templates" / "q-agent.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            schema_proc = run_cli("--root", tmp, "--check-schema", "--json")
            self.assertEqual(schema_proc.returncode, 2)
            report = json.loads(schema_proc.stdout)
            refs = {
                f["reference"]
                for f in report["findings"]
                if f["kind"] == "unknown-schema-key"
            }
            self.assertEqual(refs, {"host.bogus_flag", "project_rules.unknown_key"})

    def test_check_schema_validates_workflow_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = build_tree(tmp, [
                "Valid: `workflow.autonomy`, `workflow.merge_policy`, `workflow.review_policy`, `workflow.gate_overrides`.",
                "Invalid: `workflow.bogus_policy`.",
            ])
            (base / "templates").mkdir(parents=True, exist_ok=True)
            (base / "templates" / "q-agent.json").write_text(
                (ROOT_DIR / "templates" / "q-agent.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            schema_proc = run_cli("--root", tmp, "--check-schema", "--json")
            self.assertEqual(schema_proc.returncode, 2)
            report = json.loads(schema_proc.stdout)
            refs = {
                f["reference"]
                for f in report["findings"]
                if f["kind"] == "unknown-schema-key"
            }
            self.assertEqual(refs, {"workflow.bogus_policy"})

    def test_check_product_is_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = build_tree(tmp, ["See `README.md`."], extra_files=["README.md"])
            (base / "README.md").write_text("Coming soon!\n", encoding="utf-8")
            (base / "next.config.ts").write_text(
                "export default { typescript: { ignoreBuildErrors: true } };\n",
                encoding="utf-8",
            )
            default_proc = run_cli("--root", tmp, "--json")
            self.assertEqual(default_proc.returncode, 0)

    def test_check_product_detects_escape_hatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "next.config.ts").write_text(
                "export default { typescript: { ignoreBuildErrors: true } };\n",
                encoding="utf-8",
            )
            (base / "package.json").write_text(
                json.dumps({"scripts": {"db:push": "drizzle-kit push"}}),
                encoding="utf-8",
            )
            proc = run_cli("--root", tmp, "--check-product", "--json")
            self.assertEqual(proc.returncode, 2)
            report = json.loads(proc.stdout)
            kinds = [f["kind"] for f in report["findings"]]
            self.assertEqual(kinds.count("escape-hatch"), 2)

    def test_check_product_detects_discoverability_contradiction(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "public").mkdir()
            (base / "public" / "robots.txt").write_text(
                "User-agent: *\nDisallow: /\n", encoding="utf-8"
            )
            (base / "public" / "sitemap.xml").write_text("<urlset/>\n", encoding="utf-8")
            proc = run_cli("--root", tmp, "--check-product", "--json")
            self.assertEqual(proc.returncode, 2)
            report = json.loads(proc.stdout)
            self.assertEqual(report["findings"][0]["kind"], "discoverability-contradiction")

    def test_check_product_detects_stale_promises_and_placeholders_ignoring_code_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "README.md").write_text(
                "# App\n\n```md\nComing soon\n[COMPANY NAME]\n```\n\n`[INSERT LATER]`\n",
                encoding="utf-8",
            )
            clean_proc = run_cli("--root", tmp, "--check-product", "--json")
            self.assertEqual(clean_proc.returncode, 0)

            (base / "privacy.md").write_text(
                "# Privacy\n\nOwned by [COMPANY NAME]. Dashboard coming soon.\n",
                encoding="utf-8",
            )
            drift_proc = run_cli("--root", tmp, "--check-product", "--json")
            self.assertEqual(drift_proc.returncode, 2)
            report = json.loads(drift_proc.stdout)
            kinds = {f["kind"] for f in report["findings"]}
            self.assertEqual(kinds, {"stale-promise", "unresolved-placeholder"})

    def test_check_product_clean_repo_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "README.md").write_text("# Clean App\n\nReady.\n", encoding="utf-8")
            (base / "package.json").write_text(
                json.dumps({"scripts": {"build": "next build", "db:migrate": "drizzle-kit migrate"}}),
                encoding="utf-8",
            )
            (base / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
            (base / "sitemap.xml").write_text("<urlset/>\n", encoding="utf-8")
            proc = run_cli("--root", tmp, "--check-product", "--json")
            self.assertEqual(proc.returncode, 0)
            report = json.loads(proc.stdout)
            self.assertEqual(report["drift_found"], 0)


if __name__ == "__main__":
    unittest.main()
