#!/usr/bin/env python3
"""
q-audit-validator: Deterministic Output Quality Gate for q-agent Plan C.
Zero external dependencies. Two operating modes:

  --mode legacy   : validates monolithic BLUEPRINT.md deliverables (backward compat)
  --mode manifest : validates individual A{ID}-{slug}.md files against audit-manifest.yml
                    produces AUDIT_GAPS.json for the orchestrator retry loop
  --mode technical: deterministic zero-dependency gate validating CI, DR, Observability, and API contracts

Usage:
  python validate_audit.py [--cwd PATH] [--mode legacy|manifest|technical|contracts] [--manifest PATH] [--level 0|1|2] [--strict] [--require-verified] [--json]
"""

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from manifest_checks import (  # noqa: E402, F401
    MANDATORY_BLUEPRINT_SECTIONS,
    REQUIRED_SECTIONS,
    VALID_SEVERITIES,
    evidence_errors,
    item_sections,
    load_manifest,
    manifest_scalar,
    parse_frontmatter,
    parse_manifest_items,
    scope_files,
    source_file,
    validate_item_file,
    validate_legacy,
    validate_manifest,
)
from technical_auditors import (  # noqa: E402, F401
    _audit_api_contracts,
    _audit_ci_integrity,
    _audit_disaster_recovery,
    _audit_observability,
)
from technical_contracts import (  # noqa: E402, F401
    audit_technical_contracts,
    render_terminal_report,
    validate_technical,
)
from technical_helpers import (  # noqa: E402, F401
    BASE_IGNORED_DIRS,
    DOC_IGNORED_DIRS,
    _strip_shell_comment,
    annotate_evidence_levels,
    code_lines,
    find_files,
    line_evidence,
    list_workflow_files,
    safe_read,
    strip_install_commands,
    workflow_run_lines,
)

# ── Entry point ──────────────────────────────────────────────────────────────

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="q-audit-validator: Deterministic audit quality gate for q-agent Plan C"
    )
    parser.add_argument("--cwd", default=".", help="Project root directory")
    parser.add_argument(
        "--mode",
        choices=["legacy", "manifest", "technical", "contracts"],
        default="legacy",
        help="legacy = monolithic BLUEPRINT.md, manifest = individual A*.md files, technical/contracts = deterministic technical contracts gate",
    )
    parser.add_argument(
        "--manifest",
        default=None,
        help="Path to audit-manifest.yml (required for manifest mode)",
    )
    parser.add_argument(
        "--level",
        type=int,
        default=0,
        help="Audit maturity level (0=MVP, 1=Growth, 2=Maturity)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors in technical mode",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON in technical mode",
    )
    parser.add_argument(
        "--require-verified",
        action="store_true",
        help="Technical mode: downgrade keyword-only (DETECTED) passes to warnings",
    )

    args = parser.parse_args()
    cwd = Path(args.cwd)

    if args.mode in ("technical", "contracts"):
        sys.exit(validate_technical(cwd, strict=args.strict, json_output=args.json, require_verified=args.require_verified))
    elif args.mode == "manifest":
        manifest_path = Path(args.manifest) if args.manifest else (
            Path(__file__).parent.parent.parent / "references" / "audit-manifest.yml"
        )
        sys.exit(validate_manifest(cwd, manifest_path, args.level))
    else:
        sys.exit(validate_legacy(cwd))


if __name__ == "__main__":
    main()
