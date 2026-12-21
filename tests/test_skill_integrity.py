"""
Test suite for validating q-agent skill integrity, schemas, and metadata.
"""

import json
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


class TestSkillIntegrity(unittest.TestCase):
    def test_skill_json_exists_and_valid(self):
        skill_json_path = ROOT_DIR / "skill.json"
        self.assertTrue(skill_json_path.exists(), "skill.json must exist in project root")

        with skill_json_path.open(encoding="utf-8") as f:
            data = json.load(f)

        required_fields = ["name", "version", "description", "author", "license", "entrypoint"]
        for field in required_fields:
            self.assertIn(field, data, f"skill.json is missing required field: {field}")
            self.assertTrue(bool(data[field]), f"skill.json field '{field}' must not be empty")

        self.assertEqual(data["name"], "q-agent")
        self.assertEqual(data["entrypoint"], "SKILL.md")

    def test_skill_md_frontmatter(self):
        skill_md_path = ROOT_DIR / "SKILL.md"
        self.assertTrue(skill_md_path.exists(), "SKILL.md must exist in project root")

        content = skill_md_path.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---"), "SKILL.md must start with YAML frontmatter delimiter '---'")

        parts = content.split("---", 2)
        self.assertGreaterEqual(len(parts), 3, "SKILL.md frontmatter must be enclosed by two '---' delimiters")

        frontmatter = parts[1]
        self.assertIn("name: q-agent", frontmatter)
        self.assertIn("description:", frontmatter)
        self.assertRegex(frontmatter, r"(?m)^version: \d+\.\d+\.\d+$")

    def test_version_consistency(self):
        skill_json = json.loads((ROOT_DIR / "skill.json").read_text(encoding="utf-8"))
        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        version = skill_json["version"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"version: {version}", skill_md)
        self.assertIn(f"# q-agent v{version} —", skill_md)
        readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"package v{version}", readme)
        self.assertIn(f"badge/version-{version}-green.svg", readme)
        changelog = (ROOT_DIR / "CHANGELOG.md").read_text(encoding="utf-8")
        releases = [line for line in changelog.splitlines() if line.startswith("## [") and " - " in line]
        self.assertTrue(releases)
        self.assertTrue(releases[0].startswith(f"## [{version}] - "), releases[0])
        self.assertIn("## [2.12.1] - 2026-11-04", changelog)

    def test_audit_manifest_reference_exists(self):
        manifest_path = ROOT_DIR / "references" / "audit-manifest.yml"
        self.assertTrue(manifest_path.exists(), "references/audit-manifest.yml must exist")

        content = manifest_path.read_text(encoding="utf-8")
        self.assertIn("version:", content)
        self.assertIn("levels:", content)
        self.assertIn("waves:", content)
        self.assertIn("items:", content)

        # Verify all 17 audit items (A01-A17) are defined with wave assignments
        for i in range(1, 18):
            item_id = f"A{i:02d}"
            self.assertIn(f'- id: "{item_id}"', content, f"Missing audit item {item_id}")

        # Verify strategic evolution items (E01-E05)
        for i in range(1, 6):
            item_id = f"E{i:02d}"
            self.assertIn(f'- id: "{item_id}"', content, f"Missing strategic evolution item {item_id}")

        # Verify wave definitions in manifest
        for wave_num in range(1, 6):
            self.assertIn(f'  {wave_num}:', content, f"Missing wave {wave_num} definition")

    def test_bugfix_template_exists_and_valid(self):
        bugfix_path = ROOT_DIR / "templates" / "bugfix-template.md"
        self.assertTrue(bugfix_path.exists(), "templates/bugfix-template.md must exist")
        content = bugfix_path.read_text(encoding="utf-8")
        self.assertIn("DEFECTO OBSERVADO", content)
        self.assertIn("COMPORTAMIENTO ESPERADO", content)
        self.assertIn("INVARIANTES INTACTOS", content)
        self.assertIn("TEST REPRODUCTOR MANDATORIO", content)
        self.assertIn("TERMINAL EVIDENCE GATE", content)

    def test_task_log_template_wave_support(self):
        task_log_path = ROOT_DIR / "templates" / "task-log-template.md"
        self.assertTrue(task_log_path.exists(), "templates/task-log-template.md must exist")
        content = task_log_path.read_text(encoding="utf-8")
        self.assertIn("WAVE-BASED EXECUTION", content)
        self.assertIn("Wave 1", content)
        self.assertIn("Wave 2", content)
        self.assertIn("Wave 3", content)

    def test_q_agent_json_guardrails(self):
        q_agent_json_path = ROOT_DIR / "templates" / "q-agent.json"
        self.assertTrue(q_agent_json_path.exists(), "templates/q-agent.json must exist")
        data = json.loads(q_agent_json_path.read_text(encoding="utf-8"))
        self.assertIn("guardrails", data)
        self.assertIn("fs_write_allowed", data["guardrails"])
        self.assertIn("fs_write_denied", data["guardrails"])
        self.assertIn("shell_denied", data["guardrails"])

    def test_adversarial_review_skill_exists_and_registered(self):
        skill_path = ROOT_DIR / "skills" / "q-adversarial-review" / "SKILL.md"
        self.assertTrue(skill_path.exists(), "skills/q-adversarial-review/SKILL.md must exist")
        content = skill_path.read_text(encoding="utf-8")
        self.assertIn("name: q:adversarial-review", content)
        self.assertIn("Context Isolation", content)
        self.assertIn("ARQ-01", content)

        skill_json = json.loads((ROOT_DIR / "skill.json").read_text(encoding="utf-8"))
        self.assertIn("q-adversarial-review", skill_json.get("skills", []))

    def test_q_skillvault_assistant_exists_and_registered(self):
        skill_path = ROOT_DIR / "skills" / "q-skillvault-assistant" / "SKILL.md"
        self.assertTrue(skill_path.exists(), "skills/q-skillvault-assistant/SKILL.md must exist")
        content = skill_path.read_text(encoding="utf-8")
        self.assertIn("name: q:skillvault-assistant", content)
        self.assertIn("context-retrieval.md", content)
        self.assertIn("link-project", content)

        skill_json = json.loads((ROOT_DIR / "skill.json").read_text(encoding="utf-8"))
        self.assertIn("q-skillvault-assistant", skill_json.get("skills", []))

        index = (ROOT_DIR / "skills" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("q-skillvault-assistant", index)

    def test_q_researcher_exists_and_registered(self):
        skill_path = ROOT_DIR / "skills" / "q-researcher" / "SKILL.md"
        self.assertTrue(skill_path.exists(), "skills/q-researcher/SKILL.md must exist")
        content = skill_path.read_text(encoding="utf-8")
        self.assertIn("name: q:researcher", content)
        self.assertIn("context-retrieval.md", content)
        self.assertIn("Research Synthesis", content)
        self.assertIn("no-lookup-needed", content)
        self.assertIn("q-deliberate", content)

        skill_json = json.loads((ROOT_DIR / "skill.json").read_text(encoding="utf-8"))
        self.assertIn("q-researcher", skill_json.get("skills", []))

        index = (ROOT_DIR / "skills" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("q-researcher", index)

        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("skills/q-researcher", skill_md)
        self.assertIn("2d (Hecho faltante concreto)", skill_md)

    def test_install_script_runtimes_include_copilot(self):
        install_sh_path = ROOT_DIR / "install.sh"
        self.assertTrue(install_sh_path.exists(), "install.sh must exist in project root")
        content = install_sh_path.read_text(encoding="utf-8")
        self.assertIn("GitHub Copilot", content)
        self.assertIn("${HOME}/.copilot/skills/q-agent", content)
        self.assertIn("Gentle AI", content)
        self.assertIn("${HOME}/.agents/skills/q-agent", content)
        self.assertIn("${HOME}/.local/bin/q-agent", content)

    def test_install_script_runtimes_include_cursor(self):
        install_sh_path = ROOT_DIR / "install.sh"
        self.assertTrue(install_sh_path.exists(), "install.sh must exist in project root")
        content = install_sh_path.read_text(encoding="utf-8")
        self.assertIn("Cursor", content)
        self.assertIn("${HOME}/.cursor/skills/q-agent", content)

    def test_all_skills_respect_200_line_budget(self):
        root_skill = ROOT_DIR / "SKILL.md"
        lines = len(root_skill.read_text(encoding="utf-8").splitlines())
        self.assertLessEqual(lines, 200, f"Root SKILL.md exceeds 200 lines ({lines} lines)")

        skills_dir = ROOT_DIR / "skills"
        for child_skill in skills_dir.glob("*/SKILL.md"):
            child_lines = len(child_skill.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(child_lines, 200, f"{child_skill} exceeds 200 lines ({child_lines} lines)")

    def test_skills_index_exists(self):
        index_path = ROOT_DIR / "skills" / "INDEX.md"
        self.assertTrue(index_path.exists(), "skills/INDEX.md catalog must exist")
        content = index_path.read_text(encoding="utf-8")
        self.assertIn("q-adversarial-review", content)
        self.assertIn("q-audit-readonly", content)
        self.assertIn("q-delegate-context", content)

    def test_codegraph_contract_in_dual_engine_and_prompts(self):
        dual_engine = (ROOT_DIR / "references" / "dual-engine.md").read_text(encoding="utf-8")
        self.assertIn("codegraph init -y", dual_engine)
        self.assertIn("codegraph_explore", dual_engine)
        self.assertIn("codegraph impact", dual_engine)

        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("CodeGraph Auto-Init", skill_md)

        budgeting = (ROOT_DIR / "references" / "context-budgeting.md").read_text(encoding="utf-8")
        self.assertIn("codegraph init -y", budgeting)
        self.assertIn("codegraph impact", budgeting)

        p04 = (ROOT_DIR / "prompts" / "P04_odd_feature_log.md").read_text(encoding="utf-8")
        self.assertIn("codegraph init -y", p04)
        self.assertIn("codegraph impact", p04)

    def test_executive_brief_template_and_prompt_contract(self):
        brief_template_path = ROOT_DIR / "templates" / "EXECUTIVE_BRIEF.md"
        self.assertTrue(brief_template_path.exists(), "templates/EXECUTIVE_BRIEF.md must exist")
        brief_content = brief_template_path.read_text(encoding="utf-8")
        self.assertIn("CORE VALUE LOOP", brief_content)
        self.assertIn("HOJA DE RUTA POR OLAS", brief_content)
        self.assertIn("GRAFO DE PROCESOS Y TOPOLOGÍA", brief_content)
        self.assertIn("THE 3 AM TEST", brief_content)
        self.assertIn("COMPUERTA DE APROBACIÓN HUMANA", brief_content)

        brief_prompt_path = ROOT_DIR / "prompts" / "P02b_executive_brief.md"
        self.assertTrue(brief_prompt_path.exists(), "prompts/P02b_executive_brief.md must exist")
        prompt_content = brief_prompt_path.read_text(encoding="utf-8")
        self.assertIn("id: P02b_EXECUTIVE_BRIEF", prompt_content)
        self.assertIn("templates/EXECUTIVE_BRIEF.md", prompt_content)

        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("[Paso 2.5] Compuerta de Arquitectura Ejecutiva", skill_md)

        plans_md = (ROOT_DIR / "references" / "plans.md").read_text(encoding="utf-8")
        self.assertIn("P02b_executive_brief.md", plans_md)
        self.assertIn("Step 2.5: Compuerta de Arquitectura Ejecutiva", plans_md)

    def test_q_deploy_exists_and_registered(self):
        skill_path = ROOT_DIR / "skills" / "q-deploy" / "SKILL.md"
        self.assertTrue(skill_path.exists(), "skills/q-deploy/SKILL.md must exist")
        content = skill_path.read_text(encoding="utf-8")
        self.assertIn("name: q:deploy", content)
        self.assertIn("printf '%s'", content)
        self.assertIn("deploy-ledger.md", content)

        refs_dir = ROOT_DIR / "skills" / "q-deploy" / "references"
        for ref in (
            "preflight-and-secrets.md",
            "ledger-and-recovery.md",
            "adapters.md",
            "post-deploy-gate.md",
        ):
            self.assertTrue((refs_dir / ref).is_file(), f"Missing q-deploy reference: {ref}")

        skill_json = json.loads((ROOT_DIR / "skill.json").read_text(encoding="utf-8"))
        self.assertIn("q-deploy", skill_json.get("skills", []))

        index = (ROOT_DIR / "skills" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("q-deploy", index)

        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("skills/q-deploy", skill_md)
        self.assertIn("Paso 8.5", skill_md)

    def test_product_readiness_reference_and_wiring(self):
        ref_path = ROOT_DIR / "references" / "product-readiness.md"
        self.assertTrue(ref_path.is_file(), "references/product-readiness.md must exist")
        ref_content = ref_path.read_text(encoding="utf-8")
        self.assertIn("OWASP Top 10:2025", ref_content)
        self.assertIn("/settings/system", ref_content)
        self.assertIn("Cookie Banner", ref_content)

        brief = (ROOT_DIR / "templates" / "EXECUTIVE_BRIEF.md").read_text(encoding="utf-8")
        self.assertIn("references/product-readiness.md", brief)

        p09 = (ROOT_DIR / "prompts" / "P09_compliance_audit.md").read_text(encoding="utf-8")
        self.assertIn("OWASP Top 10:2025", p09)
        self.assertIn("--check-product", p09)

        audit_skill = (ROOT_DIR / "skills" / "q-audit-readonly" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("OWASP Top 10:2025", audit_skill)
        self.assertIn("references/product-readiness.md", audit_skill)

    def test_constrained_hosts_reference_and_template_defaults(self):
        ref_path = ROOT_DIR / "references" / "constrained-hosts.md"
        self.assertTrue(ref_path.is_file(), "references/constrained-hosts.md must exist")
        ref_content = ref_path.read_text(encoding="utf-8")
        for term in (
            "project_rules.path",
            "PENDING-HANDOFF",
            "MIRROR",
            "AUDIT_REGISTER.md",
            "observability.timezone",
            "DECIDED",
            "ANSWERED-NOT-DONE",
            "SKIPPED-UNCHANGED",
            "validate_audit.py",
        ):
            self.assertIn(term, ref_content)

        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        for term in ("references/constrained-hosts.md", "PENDING-HANDOFF", "REAL"):
            self.assertIn(term, skill_md)

        plan_c = (ROOT_DIR / "workflows" / "plan-c-audit.md").read_text(encoding="utf-8")
        self.assertIn("audit/AUDIT_REGISTER.md", plan_c)
        self.assertIn("references/constrained-hosts.md", plan_c)
        self.assertIn("Fase C5:", plan_c)
        c5_section = plan_c.split("### Fase C5:", 1)[1]
        self.assertIn("audit/AUDIT_REGISTER.md", c5_section)

        recorder = (ROOT_DIR / "references" / "flight-recorder.md").read_text(encoding="utf-8")
        for term in ("observability.timezone", "MIRROR", "PENDING-HANDOFF", "OVERRIDE", "[AUDIT]"):
            self.assertIn(term, recorder)

        config = json.loads((ROOT_DIR / "templates" / "q-agent.json").read_text(encoding="utf-8"))
        self.assertIsNone(config["observability"]["timezone"])
        self.assertEqual(config["host"]["execution"], "local")
        self.assertEqual(config["host"]["mirror_stale_minutes"], 90)
        self.assertIsNone(config["project_rules"]["path"])

    def test_declarative_blueprint_and_workflow_config_defaults(self):
        bp_path = ROOT_DIR / "workflows" / "blueprint.yaml"
        schema_path = ROOT_DIR / "schemas" / "blueprint.schema.json"
        self.assertTrue(bp_path.is_file(), "workflows/blueprint.yaml must exist")
        self.assertTrue(schema_path.is_file(), "schemas/blueprint.schema.json must exist")

        skill_md = (ROOT_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("workflows/blueprint.yaml", skill_md)
        self.assertIn("schemas/blueprint.schema.json", skill_md)

        config = json.loads((ROOT_DIR / "templates" / "q-agent.json").read_text(encoding="utf-8"))
        wf = config["workflow"]
        self.assertEqual(wf["blueprint"], "workflows/blueprint.yaml")
        self.assertEqual(wf["autonomy"], "escalate_tradeoffs")
        self.assertEqual(wf["merge_policy"], "human_only")
        self.assertEqual(wf["review_policy"], "always_adversarial")
        self.assertEqual(wf["gate_overrides"], {})


if __name__ == "__main__":
    unittest.main()
