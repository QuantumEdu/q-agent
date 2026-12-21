"""Unit tests for workflows/blueprint.yaml, its JSON schema, and q-drift --check-blueprint."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
DRIFT_TOOL = ROOT_DIR / "tools" / "q-drift" / "q_drift.py"
BLUEPRINT_PATH = ROOT_DIR / "workflows" / "blueprint.yaml"
SCHEMA_PATH = ROOT_DIR / "schemas" / "blueprint.schema.json"

sys.path.insert(0, str(ROOT_DIR / "tools" / "q-drift"))
import blueprint_checks  # noqa: E402


def run_drift(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(DRIFT_TOOL), *args],
        capture_output=True,
        text=True,
        cwd=str(ROOT_DIR),
    )


def write_minimal_repo(base: Path, blueprint_yaml: str, config: dict | None = None) -> tuple[Path, Path]:
    bp = base / "workflows" / "blueprint.yaml"
    bp.parent.mkdir(parents=True, exist_ok=True)
    bp.write_text(blueprint_yaml, encoding="utf-8")

    prompt = base / "prompts" / "p.md"
    prompt.parent.mkdir(parents=True, exist_ok=True)
    prompt.write_text("# prompt\n", encoding="utf-8")

    cfg = base / ".q-agent.json"
    if config is not None:
        cfg.write_text(json.dumps(config), encoding="utf-8")
    return bp, cfg


BASE_BP = """\
schemaVersion: "0.1.0"
name: "demo"
description: "Minimal test blueprint"

policies:
  autonomy:
    default: "escalate_tradeoffs"
    choices: ["always_ask", "escalate_tradeoffs", "decide_routine"]

start:
  to:
    - stage: "alpha"
      when: "Always start at alpha."

stages:
  alpha:
    worker_mode: "inline"
    description: "First stage"
    prompt: "prompts/p.md"
    gates:
      executive_brief:
        kind: "human"
        overridable: true
        when: "Optional brief."
      terminal_evidence:
        kind: "mechanical"
        overridable: false
        when: "Always required."
    to:
      - stage: "end"
        when: "Done."
"""


class TestDeclarativeBlueprint(unittest.TestCase):
    def test_stdlib_parser_loads_repo_blueprint_with_expected_stages(self):
        stdlib_data = blueprint_checks.load_blueprint_yaml(BLUEPRINT_PATH, force_stdlib=True)
        self.assertIsInstance(stdlib_data, dict)
        self.assertEqual(stdlib_data["name"], "q-agent")
        self.assertEqual(stdlib_data["schemaVersion"], "0.1.0")
        self.assertEqual(len(stdlib_data["stages"]), 12)
        self.assertIn("autonomy", stdlib_data["policies"])
        self.assertIn("merge_policy", stdlib_data["policies"])
        self.assertIn("review_policy", stdlib_data["policies"])

        try:
            import yaml  # type: ignore[import-untyped]
        except ImportError:
            yaml = None
        if yaml is not None:
            pyyaml_data = yaml.safe_load(BLUEPRINT_PATH.read_text(encoding="utf-8"))
            self.assertEqual(stdlib_data, pyyaml_data)

    def test_blueprint_json_schema_is_valid(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        for key in ("schemaVersion", "name", "start", "stages"):
            self.assertIn(key, schema["required"])
        for defn in ("policy", "transition", "gate", "stage"):
            self.assertIn(defn, schema["$defs"])

    def test_cli_check_blueprint_passes_on_repo(self):
        proc = run_drift("--root", ".", "--check-blueprint", "--json")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["drift_found"], 0)

    def test_detects_unknown_stage_target(self):
        broken = BASE_BP.replace('stage: "end"', 'stage: "nonexistent"')
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            bp, _ = write_minimal_repo(base, broken)
            proc = run_drift("--root", tmp, "--check-blueprint", "--blueprint", str(bp), "--json")
            self.assertEqual(proc.returncode, 2)
            kinds = {f["kind"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("unknown-stage-target", kinds)

    def test_detects_missing_blueprint_ref(self):
        broken = BASE_BP.replace('"prompts/p.md"', '"prompts/missing.md"')
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            bp, _ = write_minimal_repo(base, broken)
            proc = run_drift("--root", tmp, "--check-blueprint", "--blueprint", str(bp), "--json")
            self.assertEqual(proc.returncode, 2)
            kinds = {f["kind"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("missing-blueprint-ref", kinds)

    def test_detects_cycle_with_no_path_to_end(self):
        loop = BASE_BP.replace('stage: "end"', 'stage: "beta"') + """
  beta:
    worker_mode: "inline"
    description: "Loops back to alpha"
    to:
      - stage: "alpha"
        when: "Forever."
"""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            bp, _ = write_minimal_repo(base, loop)
            proc = run_drift("--root", tmp, "--check-blueprint", "--blueprint", str(bp), "--json")
            self.assertEqual(proc.returncode, 2)
            kinds = {f["kind"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("no-path-to-end", kinds)

    def test_detects_unreachable_stage(self):
        orphan = BASE_BP + """
  orphan:
    worker_mode: "inline"
    description: "Never visited"
    to:
      - stage: "end"
        when: "Unreachable."
"""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            bp, _ = write_minimal_repo(base, orphan)
            proc = run_drift("--root", tmp, "--check-blueprint", "--blueprint", str(bp), "--json")
            self.assertEqual(proc.returncode, 2)
            kinds = {f["kind"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("unreachable-stage", kinds)

    def test_validates_workflow_policies_and_gate_overrides(self):
        cases = [
            (
                {"workflow": {"autonomy": "yolo"}},
                "invalid-workflow-policy",
            ),
            (
                {"workflow": {"gate_overrides": {"ghost_gate": "disabled"}}},
                "unknown-gate-override",
            ),
            (
                {"workflow": {"gate_overrides": {"terminal_evidence": "disabled"}}},
                "non-overridable-gate-disabled",
            ),
        ]
        for cfg_data, expected_kind in cases:
            with self.subTest(expected_kind=expected_kind):
                with tempfile.TemporaryDirectory() as tmp:
                    base = Path(tmp)
                    bp, cfg = write_minimal_repo(base, BASE_BP, cfg_data)
                    proc = run_drift(
                        "--root", tmp, "--check-blueprint",
                        "--blueprint", str(bp), "--config", str(cfg), "--json",
                    )
                    self.assertEqual(proc.returncode, 2)
                    kinds = {f["kind"] for f in json.loads(proc.stdout)["findings"]}
                    self.assertIn(expected_kind, kinds)

    def test_accepts_valid_overrides_on_real_blueprint(self):
        valid_cfg = {
            "workflow": {
                "blueprint": "workflows/blueprint.yaml",
                "autonomy": "decide_routine",
                "merge_policy": "human_only",
                "review_policy": "skip_fast_track",
                "gate_overrides": {
                    "executive_brief": "disabled",
                    "deploy_gate": "disabled",
                },
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / ".q-agent.json"
            cfg.write_text(json.dumps(valid_cfg), encoding="utf-8")
            proc = run_drift("--root", ".", "--check-blueprint", "--config", str(cfg), "--json")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["drift_found"], 0)

    def test_blocks_disabling_mandatory_deploy_signature_on_real_blueprint(self):
        bad_cfg = {
            "workflow": {
                "blueprint": "workflows/blueprint.yaml",
                "gate_overrides": {
                    "human_deploy_signature": "disabled",
                },
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / ".q-agent.json"
            cfg.write_text(json.dumps(bad_cfg), encoding="utf-8")
            proc = run_drift("--root", ".", "--check-blueprint", "--config", str(cfg), "--json")
            self.assertEqual(proc.returncode, 2)
            kinds = {f["kind"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("non-overridable-gate-disabled", kinds)


if __name__ == "__main__":
    unittest.main()
