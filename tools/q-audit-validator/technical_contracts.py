"""Technical contracts orchestration and terminal report rendering."""

from datetime import datetime, timezone
import json
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from technical_auditors import (  # noqa: E402
    _audit_api_contracts,
    _audit_ci_integrity,
    _audit_disaster_recovery,
    _audit_observability,
)
from technical_helpers import (  # noqa: E402
    DOC_IGNORED_DIRS,
    annotate_evidence_levels,
    find_files,
    list_workflow_files,
)

def audit_technical_contracts(cwd: Path, require_verified: bool = False) -> dict:
    target_dir = cwd.resolve()
    self_path = Path(__file__).resolve()

    report: dict = {
        "target": str(target_dir),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "contracts": {
            "A03_github_ci_integrity": {
                "id": "A03",
                "name": "GitHub & CI Integrity",
                "checks": [],
            },
            "A17_disaster_recovery": {
                "id": "A17",
                "name": "Disaster Recovery Contract",
                "checks": [],
            },
            "A14_observability_telemetry": {
                "id": "A14",
                "name": "Observability & Telemetry",
                "checks": [],
            },
            "A06_api_contracts": {
                "id": "A06",
                "name": "API Contracts Catalog",
                "checks": [],
            },
        },
        "summary": {
            "total": 0,
            "passed": 0,
            "warnings": 0,
            "critical": 0,
            "verdict": "PASSED",
        },
    }

    # Application source code files (avoiding self, sibling audit script, and documentation)
    audit_script_names = {
        "audit_api_contracts.js",
        "validate_audit.py",
        "manifest_checks.py",
        "technical_helpers.py",
        "technical_auditors.py",
        "technical_contracts.py",
    }
    code_files = find_files(
        target_dir,
        lambda name, path: path.resolve() != self_path
        and name not in audit_script_names
        and bool(re.search(r"\.(py|js|ts|jsx|tsx|go|rs|php|rb|java|cs)$", name, re.I)),
        max_depth=5,
        ignored_dirs=DOC_IGNORED_DIRS,
    )

    workflow_files = list_workflow_files(target_dir)
    _audit_ci_integrity(report, target_dir, workflow_files)
    _audit_disaster_recovery(report, target_dir, self_path, workflow_files)
    _audit_observability(report, target_dir, code_files)
    _audit_api_contracts(report, target_dir, self_path, code_files)

    annotate_evidence_levels(report, require_verified=require_verified)

    # ── Summary Calculations ─────────────────────────────────────────────────
    total = 0
    passed = 0
    warnings = 0
    critical = 0

    for contract in report["contracts"].values():
        for check in contract["checks"]:
            total += 1
            if check["severity"] == "CRITICAL" or check["status"] == "FAIL":
                critical += 1
            elif check["severity"] == "WARNING" or check["status"] == "WARN":
                warnings += 1
            else:
                passed += 1

    report["summary"]["total"] = total
    report["summary"]["passed"] = passed
    report["summary"]["warnings"] = warnings
    report["summary"]["critical"] = critical
    report["summary"]["verified"] = sum(
        1 for c in report["contracts"].values() for chk in c["checks"] if chk.get("evidence_level") == "VERIFIED"
    )
    report["summary"]["detected"] = sum(
        1 for c in report["contracts"].values() for chk in c["checks"] if chk.get("evidence_level") == "DETECTED"
    )

    return report


def render_terminal_report(report: dict, strict: bool = False) -> tuple[str, bool]:
    lines = []
    lines.append("================================================================================")
    lines.append("TECHNICAL CONTRACTS AUDIT REPORT")
    lines.append(f"Target: {report['target']}")
    lines.append(f"Timestamp: {report['timestamp']}")
    lines.append("Mode: Technical Contracts Gate (Zero-Dependency)")
    lines.append("================================================================================")
    lines.append("")

    for contract in report["contracts"].values():
        lines.append(f"[{contract['id']}] {contract['name']}")
        for check in contract["checks"]:
            if check["severity"] == "CRITICAL" or check["status"] == "FAIL":
                icon = "[FAIL]"
            elif check["severity"] == "WARNING" or check["status"] == "WARN":
                icon = "[WARN]"
            else:
                icon = f"[PASS:{check.get('evidence_level', 'DETECTED')}]"
            lines.append(f"  {icon} {check['name']}: {check['message']}")
        lines.append("")

    lines.append("================================================================================")
    lines.append(
        f"Summary: {report['summary']['passed']} passed ({report['summary']['verified']} verified, "
        f"{report['summary']['detected']} keyword-detected), {report['summary']['warnings']} warning(s), "
        f"{report['summary']['critical']} critical failure(s)"
    )
    lines.append("DETECTED = heuristic keyword match, not proof the mechanism works; use --require-verified to fail on it.")

    passed_verdict = False
    if report["summary"]["critical"] > 0:
        lines.append("Result: FAILED (Critical checks failed)")
        passed_verdict = False
    elif strict and report["summary"]["warnings"] > 0:
        lines.append("Result: FAILED (Strict mode: warnings treated as errors)")
        passed_verdict = False
    else:
        lines.append("Result: PASSED (All critical checks satisfied)")
        passed_verdict = True
    lines.append("================================================================================")

    return "\n".join(lines), passed_verdict


def validate_technical(cwd: Path, strict: bool = False, json_output: bool = False, require_verified: bool = False) -> int:
    report = audit_technical_contracts(cwd, require_verified=require_verified)
    text, passed = render_terminal_report(report, strict=strict)

    if json_output:
        report["summary"]["verdict"] = "PASSED" if passed else "FAILED"
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(text)

    return 0 if passed else 1

