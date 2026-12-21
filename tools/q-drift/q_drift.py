#!/usr/bin/env python3
"""
q_drift.py - Drift report for q-agent: design docs vs. real tree (MVP).

Zero external dependencies (stdlib only, Python >= 3.10).

Idea adapted from the Elephant-Goldfish Model drift-report skill
(Google, Apache-2.0; see ATTRIBUTION.md): a checked-in design document
is only useful while it still describes the code. This tool compares the
file paths referenced in BLUEPRINT.md (and docs/designs/*.md when the
directory exists) against the real filesystem and reports only the
differences. It is a detector, not a judge: it never edits docs or code.

Scope of this MVP (deliberate):
  - Referenced FILE paths that no longer exist on disk (missing-file).
  - Referenced files that exist but are empty (empty-file).
  - NOT in scope yet: symbol-level drift (a function named in a doc but
    renamed in code), and the reverse check (code never mentioned in any
    doc). Both are documented as future work in skills/q-design-review.

Exit codes:
  0: no drift detected.
  2: drift found (findings listed in the report).
  1: usage error (no doc files found / unreadable input).
"""

import argparse
import json
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from blueprint_checks import check_blueprint  # noqa: E402

# A token counts as a "referenced path" when it looks like a repo-relative
# file path: it has a known top-level directory, or a file extension.
KNOWN_TOP_DIRS = (
    "tools/", "skills/", "tests/", "docs/", "references/", "prompts/",
    "templates/", "workflows/", "examples/", "evals/", "odd/", "q-tasks/",
    "bin/", "scripts/", ".github/",
)
PATH_RE = re.compile(r"[A-Za-z0-9_.\-/]+\.[A-Za-z0-9]{1,6}\b")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE_RE = re.compile(r"`([^`\n]+)`")


def _looks_like_path(token):
    token = token.strip().strip(",;:\"'()[]<>")
    if not token or token.startswith(("http://", "https://", "mailto:", "#")):
        return None
    token = token.split("#", 1)[0]
    if token.startswith("./"):
        token = token[2:]
    if token.startswith("/") or ".." in Path(token).parts:
        return None
    # Template placeholders (<feature>, <ID>) and range shorthands
    # (audit/A01-A17.md) are not literal files; skip them, do not report.
    if "<" in token or ">" in token:
        return None
    base = token.rsplit("/", 1)[-1]
    if re.fullmatch(r"[A-Za-z]+\d+-[A-Za-z]+\d+\.[A-Za-z0-9]{1,6}", base):
        return None
    if token.startswith(KNOWN_TOP_DIRS):
        return token
    if PATH_RE.fullmatch(token) and "/" in token:
        return token
    return None


def extract_references(text):
    """Collect repo-relative file paths mentioned in one document."""
    found = []
    seen = set()
    candidates = []
    candidates.extend(LINK_RE.findall(text))
    candidates.extend(CODE_RE.findall(text))
    # Bare tokens, line by line, to avoid matching prose across lines.
    for line in text.splitlines():
        candidates.extend(line.split())
    for raw in candidates:
        path = _looks_like_path(raw)
        if path and path not in seen:
            seen.add(path)
            found.append(path)
    return found


def check_doc(doc_path, root):
    """Return findings for one document: missing or empty referenced files."""
    findings = []
    try:
        text = doc_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [{"doc": str(doc_path), "reference": "", "kind": "unreadable-doc",
                 "detail": str(exc)}]
    for ref in extract_references(text):
        target = root / ref
        if not target.exists():
            findings.append({"doc": str(doc_path), "reference": ref,
                             "kind": "missing-file",
                             "detail": f"referenced in {doc_path.name} but not on disk"})
        elif target.is_file() and target.stat().st_size == 0:
            findings.append({"doc": str(doc_path), "reference": ref,
                             "kind": "empty-file",
                             "detail": f"referenced in {doc_path.name} but 0 bytes on disk"})
    return findings


def collect_docs(root, extra_docs):
    """Default doc set: BLUEPRINT.md + docs/designs/*.md (when present)."""
    docs = []
    for candidate in extra_docs:
        path = Path(candidate)
        if not path.is_absolute():
            path = root / path
        if path.is_dir():
            docs.extend(sorted(path.glob("*.md")))
        elif path.is_file():
            docs.append(path)
        else:
            raise FileNotFoundError(f"doc path not found: {candidate}")
    if not extra_docs:
        blueprint = root / "BLUEPRINT.md"
        if blueprint.is_file():
            docs.append(blueprint)
        designs = root / "docs" / "designs"
        if designs.is_dir():
            docs.extend(sorted(designs.glob("*.md")))
    return docs


CLI_CMD_RE = re.compile(r"\bpython3?[ \t]+(tools/[A-Za-z0-9_.\-/]+\.py)[ \t]+([^\n#;&|>]+)")
LONG_FLAG_RE = re.compile(r"--[a-zA-Z][a-zA-Z0-9-]*")
SCHEMA_TOP_SECTIONS = (
    "runtime",
    "execution_authority",
    "workspace",
    "quality_gates",
    "merge_gate",
    "models",
    "observability",
    "host",
    "project_rules",
    "workflow",
    "context_retrieval",
    "integrations",
    "audit",
    "guardrails",
)


def _collect_tool_flags(script_path: Path) -> set[str]:
    """Collect all --flag tokens defined across a tool script and its sibling .py files."""
    flags: set[str] = {"--help"}
    candidates = [script_path]
    if script_path.parent.is_dir():
        candidates.extend(sorted(script_path.parent.glob("*.py")))
    for py_file in dict.fromkeys(candidates):
        try:
            src = py_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        flags.update(LONG_FLAG_RE.findall(src))
    return flags


def check_cli_flags(doc_path: Path, root: Path) -> list[dict[str, str]]:
    """Verify --flags used in documented `python3 tools/.../*.py` commands exist in code."""
    findings: list[dict[str, str]] = []
    try:
        text = doc_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return findings

    tool_flags_cache: dict[Path, set[str]] = {}
    seen_pairs: set[tuple[str, str]] = set()
    for match in CLI_CMD_RE.finditer(text):
        rel_script, arg_str = match.group(1), match.group(2)
        script_path = root / rel_script
        if not script_path.is_file():
            continue
        if script_path not in tool_flags_cache:
            tool_flags_cache[script_path] = _collect_tool_flags(script_path)
        known_flags = tool_flags_cache[script_path]
        for flag in LONG_FLAG_RE.findall(arg_str):
            pair = (rel_script, flag)
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            if flag not in known_flags:
                findings.append({
                    "doc": str(doc_path),
                    "reference": f"{rel_script} {flag}",
                    "kind": "unknown-cli-flag",
                    "detail": f"flag {flag} documented in {doc_path.name} not found in {rel_script}",
                })
    return findings


def _flatten_schema_keys(data: object, prefix: str = "") -> set[str]:
    """Flatten nested JSON object keys into dot-separated paths."""
    keys: set[str] = set()
    if isinstance(data, dict):
        for key, value in data.items():
            if not isinstance(key, str) or key.startswith("$"):
                continue
            full = f"{prefix}.{key}" if prefix else key
            keys.add(full)
            keys.update(_flatten_schema_keys(value, full))
    return keys


def check_schema_sync(
    doc_path: Path, root: Path, schema_path: Path | None = None
) -> list[dict[str, str]]:
    """Verify documented `.q-agent.json` dot-paths against templates/q-agent.json."""
    findings: list[dict[str, str]] = []
    target_schema = schema_path or (root / "templates" / "q-agent.json")
    if not target_schema.is_file():
        return findings
    try:
        schema_data = json.loads(target_schema.read_text(encoding="utf-8"))
        text = doc_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return findings

    valid_keys = _flatten_schema_keys(schema_data)
    section_re = re.compile(
        r"\b(" + "|".join(SCHEMA_TOP_SECTIONS) + r")(?:\.[a-zA-Z_][a-zA-Z0-9_]*)+"
    )
    seen: set[str] = set()
    for code_span in CODE_RE.findall(text):
        for match in section_re.finditer(code_span):
            dot_path = match.group(0)
            if dot_path in seen:
                continue
            seen.add(dot_path)
            if dot_path not in valid_keys:
                findings.append({
                    "doc": str(doc_path),
                    "reference": dot_path,
                    "kind": "unknown-schema-key",
                    "detail": (
                        f"schema key '{dot_path}' documented in {doc_path.name} "
                        f"not found in {target_schema.name}"
                    ),
                })
    return findings


def _strip_fenced_and_inline_code(text: str) -> str:
    """Remove fenced code blocks and inline code spans before scanning prose."""
    out_lines: list[str] = []
    in_fence = False
    fence_marker = ""
    for line in text.splitlines():
        stripped = line.lstrip()
        if not in_fence:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = True
                fence_marker = stripped[:3]
                continue
            cleaned = re.sub(r"`[^`\n]+`", " ", line)
            out_lines.append(cleaned)
        else:
            if stripped.startswith(fence_marker):
                in_fence = False
                fence_marker = ""
    return "\n".join(out_lines)


STALE_PROMISE_RE = re.compile(r"\bcoming\s+soon\b", re.IGNORECASE)
UNRESOLVED_PLACEHOLDER_RE = re.compile(
    r"\[(?:INSERT(?:\s+[^\]]+)?|COMPANY\s+NAME|YOUR\s+COMPANY|GOVERNING\s+JURISDICTION)\]",
    re.IGNORECASE,
)
ESCAPE_HATCH_NEXT_RE = re.compile(
    r"\b(ignoreBuildErrors|ignoreDuringBuilds)\s*:\s*true\b"
)
DRIZZLE_PUSH_RE = re.compile(r"\bdrizzle-kit\s+push\b")


def _collect_product_prose_files(root: Path, docs: list[Path]) -> list[Path]:
    """Collect checked-in docs, README.md, and legal/privacy/terms files."""
    candidates: list[Path] = list(docs)
    readme = root / "README.md"
    if readme.is_file():
        candidates.append(readme)
    for base in (root, root / "docs"):
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            if not entry.is_file():
                continue
            low = entry.name.lower()
            if (
                low.startswith(("privacy", "terms", "legal"))
                and low.endswith((".md", ".html", ".txt"))
            ):
                candidates.append(entry)
    seen: set[Path] = set()
    unique: list[Path] = []
    for path in candidates:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(path)
    return unique


def _robots_blocks_all(text: str) -> tuple[bool, bool]:
    """Return (disallows_all_for_wildcard, has_sitemap_directive)."""
    disallows_all = False
    has_sitemap = False
    in_wildcard = False
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            in_wildcard = False
            continue
        low = line.lower()
        if low.startswith("user-agent:"):
            agent = line.split(":", 1)[1].strip()
            if agent == "*":
                in_wildcard = True
            else:
                in_wildcard = False
        elif low.startswith("disallow:") and in_wildcard:
            val = line.split(":", 1)[1].strip()
            if val == "/":
                disallows_all = True
        elif low.startswith("sitemap:"):
            has_sitemap = True
    return disallows_all, has_sitemap


def check_product_drift(root: Path, docs: list[Path]) -> list[dict[str, str]]:
    """Check product-level drift: stale promises, placeholders, escape hatches, robots/sitemap."""
    findings: list[dict[str, str]] = []

    for prose_file in _collect_product_prose_files(root, docs):
        try:
            raw_text = prose_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        prose = _strip_fenced_and_inline_code(raw_text)
        if STALE_PROMISE_RE.search(prose):
            findings.append({
                "doc": str(prose_file),
                "reference": "coming soon",
                "kind": "stale-promise",
                "detail": f"stale 'coming soon' claim found in {prose_file.name}",
            })
        for match in UNRESOLVED_PLACEHOLDER_RE.finditer(prose):
            token = match.group(0)
            findings.append({
                "doc": str(prose_file),
                "reference": token,
                "kind": "unresolved-placeholder",
                "detail": f"unresolved legal/product placeholder '{token}' in {prose_file.name}",
            })
            break

    for cfg in sorted(root.glob("next.config.*")):
        if not cfg.is_file():
            continue
        try:
            cfg_text = cfg.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for match in ESCAPE_HATCH_NEXT_RE.finditer(cfg_text):
            key = match.group(1)
            findings.append({
                "doc": str(cfg),
                "reference": key,
                "kind": "escape-hatch",
                "detail": f"build/lint escape hatch '{key}: true' enabled in {cfg.name}",
            })

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        try:
            pkg_data = json.loads(pkg_json.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            pkg_data = {}
        scripts = pkg_data.get("scripts")
        if isinstance(scripts, dict):
            for name, cmd in scripts.items():
                if name == "db:push" or (isinstance(cmd, str) and DRIZZLE_PUSH_RE.search(cmd)):
                    findings.append({
                        "doc": str(pkg_json),
                        "reference": f"scripts.{name}",
                        "kind": "escape-hatch",
                        "detail": (
                            f"migration bypass script '{name}' in package.json "
                            "(use versioned migrations instead of drizzle-kit push)"
                        ),
                    })

    discoverable_artifacts = [
        rel for rel in (
            "sitemap.xml",
            "public/sitemap.xml",
            "src/app/sitemap.ts",
            "src/app/sitemap.tsx",
            "app/sitemap.ts",
            "app/sitemap.tsx",
            "llms.txt",
            "public/llms.txt",
        )
        if (root / rel).is_file()
    ]
    for robots_rel in ("robots.txt", "public/robots.txt"):
        robots_file = root / robots_rel
        if not robots_file.is_file():
            continue
        try:
            robots_text = robots_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        disallows_all, has_sitemap_dir = _robots_blocks_all(robots_text)
        if disallows_all and (has_sitemap_dir or discoverable_artifacts):
            artifacts_desc = ", ".join(discoverable_artifacts) if discoverable_artifacts else "Sitemap directive"
            findings.append({
                "doc": str(robots_file),
                "reference": f"{robots_rel} vs {artifacts_desc}",
                "kind": "discoverability-contradiction",
                "detail": (
                    f"{robots_rel} declares 'Disallow: /' while publishing {artifacts_desc}"
                ),
            })

    return findings


def run_drift(
    root,
    extra_docs,
    check_cli: bool = False,
    check_schema: bool = False,
    schema_path: Path | None = None,
    check_product: bool = False,
    check_blueprint_graph: bool = False,
    blueprint_path: Path | None = None,
    config_path: Path | None = None,
):
    """Run the drift check. Returns the report dict."""
    root = Path(root).resolve()
    try:
        docs = collect_docs(root, extra_docs)
    except FileNotFoundError as exc:
        return {"tool": "q-drift", "root": str(root), "docs_checked": [],
                "references_checked": 0, "findings": [],
                "error": str(exc), "exit_code": 1}
    findings = []
    references_checked = 0
    if not docs and not check_product and not check_blueprint_graph:
        return {"tool": "q-drift", "root": str(root), "docs_checked": [],
                "references_checked": 0, "findings": [],
                "error": "no design documents found (expected BLUEPRINT.md "
                         "or docs/designs/*.md; pass --docs explicitly)",
                "exit_code": 1}
    for doc in docs:
        doc_findings = check_doc(doc, root)
        references_checked += len(extract_references(
            doc.read_text(encoding="utf-8", errors="replace")))
        findings.extend(doc_findings)
        if check_cli:
            findings.extend(check_cli_flags(doc, root))
        if check_schema:
            findings.extend(check_schema_sync(doc, root, schema_path=schema_path))
    if check_product:
        findings.extend(check_product_drift(root, docs))
    if check_blueprint_graph:
        findings.extend(check_blueprint(root, blueprint_path=blueprint_path, config_path=config_path))
    return {
        "tool": "q-drift",
        "root": str(root),
        "docs_checked": [str(d) for d in docs],
        "references_checked": references_checked,
        "findings": findings,
        "drift_found": len(findings),
        "exit_code": 2 if findings else 0,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="q-agent drift report: checked-in docs vs. real tree (advisory; never edits)"
    )
    parser.add_argument("--root", default=".",
                        help="Repo root (default: current directory)")
    parser.add_argument("--docs", nargs="*", default=[],
                        help="Doc files/dirs to check (default: BLUEPRINT.md + docs/designs/*.md)")
    parser.add_argument("--check-cli", action="store_true",
                        help="Also verify documented --flags on python3 tools/.../*.py commands")
    parser.add_argument("--check-schema", action="store_true",
                        help="Also verify documented .q-agent.json dot-paths against templates/q-agent.json")
    parser.add_argument("--schema", default=None,
                        help="Optional path to q-agent.json schema template for --check-schema")
    parser.add_argument("--check-product", action="store_true",
                        help="Also check product/legal drift, escape hatches, and robots/sitemap contradictions")
    parser.add_argument("--check-blueprint", action="store_true",
                        help="Validate declarative workflows/blueprint.yaml graph, refs, and workflow config overrides")
    parser.add_argument("--blueprint", default=None,
                        help="Optional path to blueprint YAML for --check-blueprint")
    parser.add_argument("--config", default=None,
                        help="Optional path to .q-agent.json for --check-blueprint workflow validation")
    parser.add_argument("--json", action="store_true",
                        help="Output machine-readable JSON")
    args = parser.parse_args(argv)

    schema_path = Path(args.schema) if args.schema else None
    blueprint_path = Path(args.blueprint) if args.blueprint else None
    config_path = Path(args.config) if args.config else None
    report = run_drift(
        args.root,
        args.docs,
        check_cli=args.check_cli,
        check_schema=args.check_schema,
        schema_path=schema_path,
        check_product=args.check_product,
        check_blueprint_graph=args.check_blueprint,
        blueprint_path=blueprint_path,
        config_path=config_path,
    )
    if "error" in report:
        print(f"Error: {report['error']}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print("=" * 72)
        print(f"q-drift report — root={report['root']}")
        print(f"Docs checked: {len(report['docs_checked'])} | "
              f"References checked: {report['references_checked']}")
        if not report["findings"]:
            print("No drift detected.")
        else:
            print(f"DRIFT: {report['drift_found']} finding(s)")
            for finding in report["findings"]:
                print(f"  - [{finding['kind']}] {finding['reference']} "
                      f"(in {Path(finding['doc']).name}): {finding['detail']}")
            print("Next step: update the doc, restore the file, or record "
                  "an ADR if the divergence is intentional.")
        print("=" * 72)
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
