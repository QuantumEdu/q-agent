"""Filesystem, workflow, and evidence helpers for technical contract audits."""

import re
import shlex
from pathlib import Path

# ── Technical Contracts mode helpers ──────────────────────────────────────────

BASE_IGNORED_DIRS = {
    ".git",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    ".env",
    "dist",
    "build",
    ".idea",
    ".vscode",
    "coverage",
    ".cache",
    ".turbo",
    ".next",
    ".nuxt",
}

DOC_IGNORED_DIRS = BASE_IGNORED_DIRS | {
    "references",
    "docs",
    "prompts",
    "templates",
    "odd",
    "audit",
    "tests",
    "test",
}


def find_files(
    base_dir: Path,
    filter_fn=None,
    max_depth: int = 4,
    ignored_dirs: set[str] = BASE_IGNORED_DIRS,
    current_depth: int = 0,
) -> list[Path]:
    if current_depth > max_depth or not base_dir.exists():
        return []
    results = []
    try:
        for entry in base_dir.iterdir():
            if entry.name in ignored_dirs:
                continue
            if entry.is_dir():
                results.extend(
                    find_files(
                        entry, filter_fn, max_depth, ignored_dirs, current_depth + 1
                    )
                )
            elif entry.is_file():
                if filter_fn is None or filter_fn(entry.name, entry):
                    results.append(entry)
    except (PermissionError, OSError):
        pass
    return results


def safe_read(file_path: Path, max_bytes: int = 131072) -> str:
    try:
        with file_path.open("r", encoding="utf-8", errors="replace") as f:
            return f.read(max_bytes)
    except (PermissionError, OSError):
        return ""


COMMENT_LINE = re.compile(r"^\s*(?:#|//|--|;|/?\*)")
INSTALL_COMMAND = re.compile(
    r"^\s*(?:sudo\s+)?(?:pip3?|python3?\s+-m\s+pip|uv\s+pip|npm|yarn|pnpm|apt(?:-get)?|brew|gem|go|cargo)\s+"
    r"(?:install|add|i|get)\b",
    re.I,
)

# Checks whose PASS rests on a structural fact (file presence, declarative config,
# executed CI command) rather than a keyword appearing somewhere in the tree.
VERIFIED_BY_PRESENCE = {"A03-GITIGNORE", "A03-WORKFLOWS", "A03-TRIGGERS", "A03-DEPENDABOT"}


def _strip_shell_comment(command: str) -> str:
    """Cut a ``#`` comment that starts a word outside quotes (``a #b`` yes, ``x#egg`` no)."""
    quote = ""
    for index, char in enumerate(command):
        if quote:
            if char == quote:
                quote = ""
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or command[index - 1] in " \t;&|"):
            return command[:index]
    return command


def strip_install_commands(command: str) -> str:
    """Drop install segments from a shell line (``pip install x && pytest`` -> ``pytest``).

    Commands are split on ``;``, ``&&``, ``||`` and ``&``; in a pipeline only the first
    command counts (``pip install x | tee pytest.log`` runs no tests). As in the shell, ``#``
    starts a comment only at a word start and outside quotes; URL fragments are kept.
    """
    command = _strip_shell_comment(command.rstrip().removesuffix("\\"))
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    lexer.commenters = ""
    segments: list[list[str]] = [[]]
    in_pipeline = False
    try:
        for token in lexer:
            if token == "|":
                in_pipeline = True
            elif token and set(token) <= set(";&|"):
                segments.append([])
                in_pipeline = False
            elif not in_pipeline:
                segments[-1].append(token)
    except ValueError:
        segments = [command.split()]
    # Output-only commands (echo "install pytest") run nothing.
    commands = (" ".join(seg) for seg in segments if seg and seg[0] not in ("echo", "printf"))
    return " && ".join(cmd for cmd in commands if not INSTALL_COMMAND.match(cmd))


def code_lines(content: str):
    """Yield (line_number, line) for lines that are not comments."""
    for number, line in enumerate(content.splitlines(), start=1):
        if line.strip() and not COMMENT_LINE.match(line):
            yield number, line


def workflow_run_lines(content: str):
    """Yield (line_number, command) for commands inside GitHub Actions ``run:`` steps."""
    block_indent = None
    for number, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if block_indent is not None:
            if not stripped or indent > block_indent:
                if stripped and not stripped.startswith("#"):
                    yield number, stripped
                continue
            block_indent = None
        match = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", line)
        if not match:
            continue
        rest = match.group(2).strip()
        if rest[:1] in ("|", ">"):
            block_indent = len(match.group(1))
        elif rest and not rest.startswith("#"):
            if len(rest) > 1 and rest[0] == rest[-1] and rest[0] in "'\"":
                rest = rest[1:-1]
            yield number, rest


def line_evidence(files: list[Path], target_dir: Path, regex: re.Pattern, lines_fn=code_lines, limit: int = 3) -> list[str]:
    """Return up to ``limit`` ``path:line`` references where ``regex`` matches a non-comment line."""
    hits: list[str] = []
    for f in files:
        for number, line in lines_fn(safe_read(f)):
            if regex.search(line):
                hits.append(f"{f.relative_to(target_dir)}:{number}")
                break
        if len(hits) >= limit:
            break
    return hits


def annotate_evidence_levels(report: dict, require_verified: bool = False) -> None:
    """Label each PASS as VERIFIED (structural fact) or DETECTED (heuristic keyword match).

    With ``require_verified`` a DETECTED pass is downgraded to a warning, so strict runs
    only certify contracts backed by structural evidence.
    """
    for contract in report["contracts"].values():
        for check in contract["checks"]:
            if check["status"] != "PASS":
                continue
            level = check.get("evidence_level") or (
                "VERIFIED" if check["id"] in VERIFIED_BY_PRESENCE else "DETECTED"
            )
            check["evidence_level"] = level
            check.setdefault("evidence", [])
            if require_verified and level == "DETECTED":
                check["status"] = "WARN"
                check["severity"] = "WARNING"
                check["message"] = f"Unverified (keyword heuristic only): {check['message']}"


def list_workflow_files(target_dir: Path) -> list[Path]:
    workflows_dir = target_dir / ".github" / "workflows"
    if not workflows_dir.is_dir():
        return []
    return [f for f in workflows_dir.iterdir() if f.is_file() and f.suffix.lower() in (".yml", ".yaml")]

