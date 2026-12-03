"""Manifest and legacy BLUEPRINT.md validation checks for q-audit-validator."""

import fnmatch
import json
import os
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from technical_helpers import BASE_IGNORED_DIRS  # noqa: E402

# ── Legacy mode constants ────────────────────────────────────────────────────

MANDATORY_BLUEPRINT_SECTIONS = [
    ("Vision / Scope / Topology", [r"visi[oó]n", r"alcance", r"topolog[ií]a", r"bounded context"]),
    ("Frontend UI/UX", [r"interfaz gr[aá]fica", r"frontend", r"ui/ux", r"design system", r"a11y"]),
    ("DevOps / GitHub CI/CD", [r"devops", r"github", r"ci/cd", r"pipeline", r"workflow"]),
    ("Security / OWASP", [r"seguridad", r"owasp"]),
    ("Endpoints Catalog / Flow", [r"endpoints?", r"cat[aá]logo", r"flujo"]),
    ("Actionable Improvement Plan (P0/P1/P2)", [r"plan de mejora", r"quick wins", r"p0", r"p1", r"p2"]),
]

VALID_SEVERITIES = {"none", "low", "medium", "high", "critical"}
REQUIRED_SECTIONS = ["## Summary", "## Violations", "## Severity", "## EARS Spec"]


# ── Manifest mode helpers ───────────────────────────────────────────────────

def load_manifest(manifest_path: Path) -> dict:
    """Minimal YAML parser for the audit-manifest.yml (no PyYAML dependency)."""
    try:
        import yaml  # type: ignore
        with manifest_path.open(encoding="utf-8") as f:
            return yaml.safe_load(f)
    except ImportError:
        pass

    content = manifest_path.read_text(encoding="utf-8", errors="replace")
    return {"items": parse_manifest_items(content)}


def manifest_scalar(value: str) -> str:
    """Read the manifest's quoted/plain scalar subset, including inline comments."""
    value = value.strip()
    if value.startswith('"'):
        parsed, end = json.JSONDecoder().raw_decode(value)
        if value[end:].strip() and not value[end:].lstrip().startswith("#"):
            raise ValueError("Unsupported manifest scalar suffix")
        return str(parsed)
    if value.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)'\s*(?:#.*)?", value)
        if not match:
            raise ValueError("Invalid single-quoted manifest scalar")
        return match.group(1).replace("''", "'")
    return re.split(r"\s+#", value, maxsplit=1)[0].strip()


def parse_manifest_items(content: str) -> list[dict]:
    """Parse each canonical item independently; never zip unrelated field lists."""
    items = []
    for block in re.split(r"(?m)^\s+- id:\s*", content)[1:]:
        lines = block.splitlines()
        item_id = manifest_scalar(lines[0])
        fields = {}
        patterns = []
        in_scope = False
        for line in lines[1:]:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            field = re.match(r"^\s+(\w+):\s*(.*)$", line)
            if field:
                key, value = field.groups()
                in_scope = key == "scope_patterns"
                if in_scope and value.strip() not in ("", "[]"):
                    raise ValueError("scope_patterns must be a block list")
                fields[key] = manifest_scalar(value)
            elif in_scope:
                entry = re.match(r"^\s+-\s+(.+)$", line)
                if not entry:
                    raise ValueError("Invalid scope_patterns entry")
                patterns.append(manifest_scalar(entry.group(1)))
        items.append({
            "id": item_id,
            "slug": fields.get("slug", "unknown"),
            "level": int(fields.get("level", "0")),
            "wave": int(fields.get("wave", "0")),
            "category": fields.get("category", "unknown"),
            "scope_patterns": patterns,
            "output": fields.get("output", f"audit/{item_id}.md"),
            "required_sections": ["summary", "violations", "severity", "ears_spec"],
            "type": "strategic_evolution" if item_id.startswith("E") else "defect_compliance",
        })

    return items


def parse_frontmatter(content: str) -> dict:
    """Extract YAML-like frontmatter from markdown between --- delimiters."""
    fm: dict = {}
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return fm
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, _, value = line.partition(":")
            fm[key.strip()] = value.strip().strip('"').strip("'")
    return fm


STRATEGIC_REQUIRED_SECTIONS = [
    "## Summary",
    "## Current Bottlenecks",
    "## Proposed Architecture",
    "## Expected Impact",
]

OBSERVED_OPEN = re.compile(r"\[(?:OBSERVADO|OBSERVED)\b", re.IGNORECASE)
OBSERVED_TAG = re.compile(
    r"\[(?:OBSERVADO|OBSERVED)\s*:\s*([^\]#\n]+?)\s*#L(\d+)(?:-L?(\d+))?\s*\]",
    re.IGNORECASE,
)


def item_sections(content: str) -> tuple[str, dict[str, str]]:
    """Ignore template comments and fenced examples when finding real headings."""
    body = re.sub(r"\A---\s*\n.*?\n---[^\n]*\n?", "", content, count=1, flags=re.DOTALL)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    sections: dict = {}
    heading = None
    fence = None
    visible = []
    for line in body.splitlines():
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        visible.append(line)
        match = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if match:
            heading = match.group(1).lower()
            sections.setdefault(heading, [])
        elif heading is not None:
            sections[heading].append(line)
    return "\n".join(visible), {key: "\n".join(value).strip() for key, value in sections.items()}


def source_file(path: Path, root: Path) -> bool:
    """Only real project sources, never generated audits or outside-root aliases."""
    try:
        relative = path.resolve().relative_to(root.resolve())
        return path.is_file() and relative.parts[0] not in (BASE_IGNORED_DIRS | {"audit"})
    except (ValueError, OSError, RuntimeError):
        return False


def scope_files(cwd: Path, patterns: list[str]) -> list[str]:
    matches = []
    for directory, dirs, files in os.walk(cwd):
        dirs[:] = [name for name in dirs if name not in BASE_IGNORED_DIRS | {"audit"}]
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(cwd).as_posix()
            for pattern in patterns:
                tail = pattern[3:] if pattern.startswith("**/") else pattern
                candidate = name if "/" not in tail else relative
                if (fnmatch.fnmatchcase(candidate, tail)
                        or (pattern.startswith("**/") and fnmatch.fnmatchcase(relative, "*/" + tail))):
                    if source_file(path, cwd):
                        matches.append(relative)
                    break
    return matches


def evidence_errors(body: str, cwd: Path) -> tuple[list[str], int]:
    errors = []
    valid = 0
    for opener in OBSERVED_OPEN.finditer(body):
        tag = OBSERVED_TAG.match(body, opener.start())
        if tag is None:
            errors.append("INVALID EVIDENCE: malformed observed citation.")
            continue
        raw, start, end = tag.groups()
        target = cwd / raw.strip().strip("`")
        if not source_file(target, cwd):
            errors.append(f"INVALID EVIDENCE: '{raw}' is not an existing project source file.")
            continue
        try:
            count = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            errors.append(f"INVALID EVIDENCE: '{raw}' is unreadable.")
            continue
        first, last = int(start), int(end or start)
        if not 1 <= first <= last <= count:
            errors.append(f"INVALID EVIDENCE: '{raw}' line range is out of range.")
        else:
            valid += 1
    return errors, valid


def validate_item_file(item: dict, cwd: Path) -> list[str]:
    """Validate a single audit item file. Returns list of error strings."""
    errors = []
    output_path = cwd / item["output"]

    if not output_path.exists():
        errors.append(
            f"MISSING file: {item['output']} — "
            f"Item {item['id']} ({item['slug']}) was never produced."
        )
        return errors

    content = output_path.read_text(encoding="utf-8", errors="replace")
    fm = parse_frontmatter(content)
    body, sections = item_sections(content)
    status = fm.get("status")
    citation_errors, valid_citations = evidence_errors(body, cwd)
    errors.extend(citation_errors)

    # Frontmatter checks
    if status not in ("complete", "not_assessed"):
        errors.append(
            f"INCOMPLETE {item['output']}: frontmatter 'status' is '{fm.get('status', 'missing')}', "
            f"expected 'complete' or 'not_assessed' for an empty scope."
        )

    # Strategic items (E01-E05) vs Defect items (A01-A17)
    is_strategic = item["id"].startswith("E") or item.get("type") == "strategic_evolution"

    if is_strategic:
        for section in STRATEGIC_REQUIRED_SECTIONS:
            if section[3:].lower() not in sections:
                errors.append(
                    f"MISSING SECTION '{section}' in strategic item {item['output']}."
                )
        if status == "not_assessed":
            errors.append("INVALID STATUS: strategic items must be complete.")
    else:
        required = ("summary", "violations", "ears spec")
        for section in required:
            if section not in sections:
                errors.append(f"MISSING SECTION '## {section}' in {item['output']}.")
        if not ({"severity", "severity justification"} & sections.keys()):
            errors.append(f"MISSING SECTION '## Severity' in {item['output']}.")
        if len(sections.get("summary", "")) < 20:
            errors.append("EMPTY SUMMARY: describe the inspected files (at least 20 characters).")

        patterns = item.get("scope_patterns") or []
        matched = scope_files(cwd, patterns) if patterns else []
        if status == "not_assessed":
            if matched:
                errors.append("INVALID STATUS: not_assessed is only allowed when scope matches no file.")
            if "severity" in fm:
                errors.append("INVALID STATUS: not_assessed must omit severity.")
            return errors
        if patterns and not matched and not valid_citations:
            errors.append("EMPTY SCOPE: cite inspected source files or use not_assessed without severity.")
        severity = fm.get("severity", "").lower()
        if severity not in VALID_SEVERITIES:
            errors.append(
                f"INVALID SEVERITY in {item['output']}: '{severity}' is not one of "
                f"{sorted(VALID_SEVERITIES)}."
            )

        if severity in VALID_SEVERITIES - {"none"}:
            violations = sections.get("violations", "")
            if not re.search(r"\[(?:OBSERVADO|OBSERVED|INFERIDO|INFERRED|CONFLICTO|CONFLICT)\b",
                             violations, re.IGNORECASE):
                errors.append("UNSUPPORTED SEVERITY: findings require evidence under ## Violations.")
            if not re.search(r"\b(?:SHALL|DEBER[AÁ])\b", sections.get("ears spec", ""), re.IGNORECASE):
                errors.append("MISSING EARS: findings require SHALL or DEBERÁ under ## EARS Spec.")

    return errors


# ── Legacy mode validation ───────────────────────────────────────────────────

def validate_legacy(cwd: Path) -> int:
    errors = []
    warnings = []

    print(f"\n[q-agent] Validating Plan C Audit Deliverables (legacy mode): {cwd.resolve()}\n")

    blueprint_path = cwd / "BLUEPRINT.md"
    if not blueprint_path.exists():
        errors.append("[CRITICAL] BLUEPRINT.md does not exist at project root.")
    else:
        content = blueprint_path.read_text(encoding="utf-8", errors="replace")
        lines = content.splitlines()

        if len(lines) < 80:
            errors.append(
                f"[CRITICAL] BLUEPRINT.md is superficial or truncated ({len(lines)} lines). "
                "A complete q-agent Blueprint requires at least 80 detailed lines."
            )

        for section_name, patterns in MANDATORY_BLUEPRINT_SECTIONS:
            found = any(re.search(p, content, re.IGNORECASE) for p in patterns)
            if not found:
                errors.append(f"[OMISSION] BLUEPRINT.md is missing mandatory section: '{section_name}'.")

    constitution_path = cwd / "CONSTITUTION.md"
    if not constitution_path.exists():
        errors.append("[CRITICAL] CONSTITUTION.md does not exist at project root.")
    else:
        c_content = constitution_path.read_text(encoding="utf-8", errors="replace")
        if "ADR-" not in c_content:
            warnings.append("CONSTITUTION.md contains no ADR table entries.")

    cab_paths = [
        cwd / "audit" / "CAB_RP_AUDIT.md",
        cwd / "audit" / "AUDIT_REPORT.md",
        cwd / "CAB_RP_AUDIT.md",
    ]
    cab_file = next((p for p in cab_paths if p.exists()), None)
    if not cab_file:
        errors.append("[CRITICAL] No CAB-RP report found (audit/CAB_RP_AUDIT.md or audit/AUDIT_REPORT.md).")
    else:
        cab_content = cab_file.read_text(encoding="utf-8", errors="replace")
        if "Release" not in cab_content and "Veredicto" not in cab_content:
            warnings.append("CAB-RP report does not declare a Release Verdict.")

    remediation_paths = [
        cwd / "audit" / "REMEDIATION_ISSUES.md",
        cwd / "REMEDIATION_ISSUES.md",
    ]
    rem_file = next((p for p in remediation_paths if p.exists()), None)
    if not rem_file:
        errors.append("[CRITICAL] REMEDIATION_ISSUES.md not found.")
    else:
        rem_content = rem_file.read_text(encoding="utf-8", errors="replace")
        ears_kws = ["WHEN", "THE SYSTEM SHALL", "SO THAT", "IF"]
        if sum(1 for kw in ears_kws if kw in rem_content.upper()) < 2:
            errors.append("[FORMAT] REMEDIATION_ISSUES.md does not use EARS format.")

    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  {w}")
        print()

    if errors:
        print("FAILURES:")
        for e in errors:
            print(f"  {e}")
        print(
            "\nRESULT: REJECTED — Audit closed with critical omissions. "
            "Force agent to complete missing sections before closing the task.\n"
        )
        return 1

    print("RESULT: PASSED — All legacy audit deliverables meet q-agent v2.5.3 standard.\n")
    return 0


# ── Manifest mode validation ─────────────────────────────────────────────────

def validate_manifest(cwd: Path, manifest_path: Path, level: int) -> int:
    print(
        f"\n[q-agent] Validating Atomic Audit Items (manifest mode)\n"
        f"  Project: {cwd.resolve()}\n"
        f"  Manifest: {manifest_path.resolve()}\n"
        f"  Active level: {level} (includes items level <= {level})\n"
    )

    if not manifest_path.exists():
        print(f"[CRITICAL] Manifest not found: {manifest_path}")
        return 1

    data = load_manifest(manifest_path)
    all_items = data.get("items", [])
    active_items = [item for item in all_items if item.get("level", 0) <= level]

    if not active_items:
        print(f"[WARNING] No items found for level <= {level} in manifest.")
        return 1

    all_errors = {}
    for item in active_items:
        item_errors = validate_item_file(item, cwd)
        if item_errors:
            all_errors[item["id"]] = item_errors

    # Print detailed results
    passed = [item["id"] for item in active_items if item["id"] not in all_errors]
    failed = list(all_errors.keys())

    print(f"Results: {len(passed)}/{len(active_items)} items PASSED\n")

    if passed:
        print(f"  Passed: {', '.join(passed)}")

    if failed:
        print(f"  Failed: {', '.join(failed)}\n")
        for item_id, errors in all_errors.items():
            print(f"  [{item_id}]")
            for err in errors:
                print(f"    - {err}")
        print()

    # Produce AUDIT_GAPS.json for orchestrator retry loop
    audit_dir = cwd / "audit"
    audit_dir.mkdir(exist_ok=True)
    gaps_path = audit_dir / "AUDIT_GAPS.json"

    if all_errors:
        gaps = {
            "level": level,
            "total_active": len(active_items),
            "passed": len(passed),
            "failed": len(failed),
            "gaps": [
                {
                    "id": item_id,
                    "errors": errs,
                    "output": next(
                        (i["output"] for i in active_items if i["id"] == item_id), ""
                    ),
                }
                for item_id, errs in all_errors.items()
            ],
        }
        gaps_path.write_text(json.dumps(gaps, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  AUDIT_GAPS.json written: {gaps_path}")
        print(
            "\nRESULT: REJECTED — Audit items are incomplete. "
            "Orchestrator should retry failed IDs from AUDIT_GAPS.json (max 2 attempts).\n"
        )
        return 1

    # Clean up gaps file if all pass
    if gaps_path.exists():
        gaps_path.unlink()

    print("RESULT: PASSED — All active audit items are complete and valid.\n")
    return 0
