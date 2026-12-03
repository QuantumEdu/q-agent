"""Project scanning and session persistence for q-cockpit."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
COCKPIT_HOME = Path(os.environ.get("Q_COCKPIT_HOME") or os.environ.get("GRILL_HOME") or (Path.home() / ".q-cockpit"))

_observability: Any = sys.modules.get("cockpit_observability")
if _observability is None:
    _spec = importlib.util.spec_from_file_location("cockpit_observability", HERE / "cockpit_observability.py")
    assert _spec is not None and _spec.loader is not None
    _observability = importlib.util.module_from_spec(_spec)
    sys.modules[_spec.name] = _observability
    _spec.loader.exec_module(_observability)


def get_git_root(cwd: Optional[Path] = None) -> Path:
    """Resolve the git common root or fallback to cwd."""
    target = cwd or Path.cwd()
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=target,
            capture_output=True,
            text=True,
            check=True,
        )
        common_dir = Path(res.stdout.strip())
        return common_dir.parent.resolve()
    except Exception:
        return target.resolve()


def project_key(root: Path) -> str:
    """Generate safe directory key from root path."""
    return re.sub(r"^[/\\]+", "", str(root)).replace("/", "-").replace("\\", "-").replace(":", "-")


class SessionManager:
    """Manages sessions on disk with zero external dependencies."""

    def __init__(self, base_home: Path = COCKPIT_HOME):
        self.base_home = base_home
        self.sessions_root = self.base_home / "sessions"
        self.sessions_root.mkdir(parents=True, exist_ok=True)

    def get_project_sessions_dir(self, p_key: str) -> Path:
        p_dir = self.sessions_root / p_key
        p_dir.mkdir(parents=True, exist_ok=True)
        return p_dir

    def create_session(self, root: Path, topic: str, doc_path: Optional[str] = None) -> Path:
        p_key = project_key(root)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        session_dir = self.get_project_sessions_dir(p_key) / timestamp
        session_dir.mkdir(parents=True, exist_ok=True)

        target_doc = doc_path or f"docs/{re.sub(r'[^a-zA-Z0-9_-]', '-', topic.lower())}-design.md"

        state = {
            "version": "2.0.0",
            "topic": topic,
            "doc": target_doc,
            "project_root": str(root),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "interviewing",  # interviewing | visualizing | approved | finished
            "questions": [],
            "threads": [],
            "gates": {
                "P03_metaorchestration": {"status": "pending", "updated_at": None, "notes": ""},
                "P04_scope_freeze": {"status": "pending", "updated_at": None, "notes": ""},
                "P08_deploy_gate": {"status": "pending", "updated_at": None, "notes": ""},
            },
        }

        self.write_json(session_dir / "state.json", state)
        # Touch events.jsonl
        (session_dir / "events.jsonl").touch(exist_ok=True)
        return session_dir

    def get_latest_session(self, root: Path) -> Optional[Path]:
        p_key = project_key(root)
        p_dir = self.sessions_root / p_key
        if not p_dir.is_dir():
            return None
        sessions = sorted([s for s in p_dir.iterdir() if s.is_dir()], reverse=True)
        return sessions[0] if sessions else None

    @staticmethod
    def read_json(path: Path) -> Dict[str, Any]:
        if not path.exists():
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def write_json(path: Path, data: Dict[str, Any]) -> None:
        tmp = path.with_suffix(f".tmp.{os.getpid()}")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        tmp.replace(path)

    @staticmethod
    def append_event(session_dir: Path, event: Dict[str, Any]) -> None:
        events_file = session_dir / "events.jsonl"
        event_record = _observability.native_record(event)
        # Legacy callers own these event fields, not native receipt attribution.
        for key in ("operation", "outcome", "request_id"):
            if key in event:
                event_record[key] = event[key]
        with open(events_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(event_record, ensure_ascii=False) + "\n")


class ProjectScanner:
    """Scans project repository for tasks, constitution, git status, and artifacts."""

    @staticmethod
    def scan_git_info(root: Path) -> Dict[str, Any]:
        info: Dict[str, Any] = {"branch": "unknown", "clean": True, "diff": "", "recent_commits": []}
        try:
            b_res = subprocess.run(
                ["git", "branch", "--show-current"], cwd=root, capture_output=True, text=True, check=True
            )
            info["branch"] = b_res.stdout.strip()

            s_res = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True)
            info["clean"] = len(s_res.stdout.strip()) == 0

            # Calculate slice LOC count (heurística ~400 LOC)
            loc_res = subprocess.run(["git", "diff", "--numstat", "HEAD"], cwd=root, capture_output=True, text=True)
            stat_out = loc_res.stdout if (loc_res.returncode == 0 and loc_res.stdout.strip()) else ""
            if not stat_out.strip():
                loc_res2 = subprocess.run(["git", "diff", "--numstat", "HEAD~1..HEAD"], cwd=root, capture_output=True, text=True)
                if loc_res2.returncode == 0:
                    stat_out = loc_res2.stdout
            add_tot = 0
            del_tot = 0
            for line in stat_out.splitlines():
                p = line.strip().split("\t")
                if len(p) >= 3 and p[0].isdigit() and p[1].isdigit():
                    add_tot += int(p[0])
                    del_tot += int(p[1])
            info["slice_loc"] = add_tot + del_tot

            l_res = subprocess.run(
                ["git", "log", "-5", "--pretty=format:%h|%an|%ar|%s"],
                cwd=root,
                capture_output=True,
                text=True,
            )
            commits = []
            for line in l_res.stdout.strip().split("\n"):
                if line:
                    parts = line.split("|", 3)
                    if len(parts) == 4:
                        commits.append({"hash": parts[0], "author": parts[1], "relative": parts[2], "message": parts[3]})
            info["recent_commits"] = commits
            info["commit_sha"] = commits[0]["hash"] if commits else "unknown"
            info["latest_commit"] = commits[0] if commits else None
        except Exception:
            pass
        return info

    @staticmethod
    def get_project_version(root: Path) -> str:
        for fname in ["skill.json", "package.json"]:
            fpath = root / fname
            if fpath.is_file():
                try:
                    data = json.loads(fpath.read_text(encoding="utf-8"))
                    if "version" in data and data["version"]:
                        return str(data["version"])
                except Exception:
                    pass
        return "2.5.4"

    @staticmethod
    def scan_tasks(root: Path) -> List[Dict[str, Any]]:
        """Parse tasks from tasks.md, openspec/, or standard task files."""
        tasks: List[Dict[str, Any]] = []
        candidate_paths = [
            root / "tasks.md",
            root / "openspec" / "tasks.md",
            root / "docs" / "tasks.md",
        ]

        found_file = None
        for p in candidate_paths:
            if p.exists():
                found_file = p
                break

        if not found_file:
            # Check q-tasks or odd/tasks directories (ODD Bitácora)
            for tasks_dir in [root / "q-tasks", root / "odd" / "tasks", root / "openspec"]:
                if tasks_dir.exists():
                    for md in sorted(tasks_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
                        found_file = md
                        break
                    if found_file:
                        break

        if found_file:
            content = found_file.read_text(encoding="utf-8")

            # 1. Parse Terminal Evidence Table if present
            # | Wave | Tarea ID | Comando Ejecutado en Terminal | Código de Salida (Exit Code) | Resultado Observado / Evidencia | Estado |
            evidence_map = {}
            for line in content.splitlines():
                if "|" in line:
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 6:
                        t_id = parts[2].replace("`", "").strip().upper()
                        if t_id and (t_id.startswith("TASK-") or t_id.startswith("T-")):
                            evidence_map[t_id] = {
                                "cmd": parts[3].replace("`", "").strip(),
                                "exit_code": parts[4].replace("`", "").strip(),
                                "output": parts[5].strip(),
                                "status": parts[6].strip() if len(parts) > 6 else ""
                            }

            for line in content.splitlines():
                line_s = line.strip()
                match = re.match(r"^-\s*\[([ xX~])\]\s*(.+)$", line_s)
                if match:
                    mark = match.group(1).lower()
                    text = match.group(2)
                    status = "done" if mark == "x" else ("in_progress" if mark == "~" else "todo")

                    # Extract wave metadata if present (e.g. [Wave 1], [W1], Wave 1)
                    wave = None
                    wave_match = re.search(r"\[(Wave\s*\d+|W\d+)\]|\b(Wave\s*\d+)\b", text, re.IGNORECASE)
                    if wave_match:
                        raw_wave = wave_match.group(1) or wave_match.group(2)
                        wave = raw_wave.strip().replace("W", "Wave ").replace("Wave  ", "Wave ").title()

                    # Extract task ID (e.g. TASK-01)
                    task_id = None
                    id_match = re.search(r"\b(TASK-\d+|T-\d+)\b", text, re.IGNORECASE)
                    if id_match:
                        task_id = id_match.group(1).upper()

                    # Extract commit hash if present
                    commit = None
                    commit_match = re.search(r"\(Commit:\s*([a-f0-9]+)\)", text, re.IGNORECASE)
                    if commit_match:
                        commit = commit_match.group(1)

                    task_entry = {"text": text, "status": status, "source": found_file.name}
                    if wave:
                        task_entry["wave"] = wave
                    if task_id:
                        task_entry["task_id"] = task_id
                        if task_id in evidence_map:
                            task_entry["evidence"] = evidence_map[task_id]
                    if commit:
                        task_entry["commit"] = commit

                    tasks.append(task_entry)

        return tasks

    @staticmethod
    def scan_artifacts(root: Path) -> List[Dict[str, Any]]:
        artifacts: List[Dict[str, Any]] = []
        seen = set()

        def add_item(file_path: Path, category: str):
            if not file_path.is_file():
                return
            try:
                rel = file_path.relative_to(root).as_posix()
            except ValueError:
                return
            if rel in seen:
                return
            seen.add(rel)
            st = file_path.stat()
            artifacts.append({
                "name": rel,
                "path": rel,
                "category": category,
                "size_bytes": st.st_size,
                "last_modified": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
                "is_dir": False,
            })

        # Core governance and project manifests
        add_item(root / "CONSTITUTION.md", "Core Governance")
        add_item(root / "README.md", "Documentation")
        add_item(root / "SKILL.md", "Agent Definition")
        add_item(root / "CHANGELOG.md", "Changelog")
        add_item(root / "CLAUDE.md", "Agent Instructions")
        add_item(root / "references" / "audit-manifest.yml", "Audit Manifest")

        # ODD task lists (odd/tasks/*.md)
        odd_tasks_dir = root / "odd" / "tasks"
        if odd_tasks_dir.is_dir():
            for md in sorted(odd_tasks_dir.glob("*.md")):
                add_item(md, "ODD Task List")

        # Audit deliverables (audit/*.md)
        audit_dir = root / "audit"
        if audit_dir.is_dir():
            for md in sorted(audit_dir.glob("*.md")):
                add_item(md, "Audit Deliverable")

        # Documentation (docs/**/*.md)
        docs_dir = root / "docs"
        if docs_dir.is_dir():
            for md in sorted(docs_dir.glob("**/*.md")):
                add_item(md, "Documentation")

        # OpenSpec contract
        openspec_dir = root / "openspec"
        if openspec_dir.is_dir():
            for md in sorted(openspec_dir.glob("**/*.md")):
                add_item(md, "OpenSpec Contract")

        artifacts.sort(key=lambda a: (a["category"], a["path"]))
        return artifacts

    @staticmethod
    def parse_frontmatter(text: str) -> Dict[str, Any]:
        """Extract key-value metadata from markdown YAML frontmatter."""
        metadata: Dict[str, Any] = {}
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                fm_text = parts[1]
                for line in fm_text.splitlines():
                    line_str = line.strip()
                    if not line_str or line_str.startswith("#"):
                        continue
                    if line.startswith("  ") and ":" in line:
                        sub_parts = line.strip().split(":", 1)
                        k = sub_parts[0].strip()
                        v = sub_parts[1].strip().strip('"\'')
                        if "metadata" in metadata and isinstance(metadata["metadata"], dict):
                            metadata["metadata"][k] = v
                    elif ":" in line_str:
                        main_parts = line_str.split(":", 1)
                        k = main_parts[0].strip()
                        v = main_parts[1].strip().strip('"\'')
                        if k == "metadata":
                            metadata["metadata"] = {}
                        else:
                            metadata[k] = v
        return metadata

    @staticmethod
    def scan_skillvault(root: Path) -> Dict[str, Any]:
        """
        Scan skills from the configured SkillVault directory if enabled.
        Checks .q-agent.json or templates/q-agent.json.
        """
        cfg: Dict[str, Any] = {}
        config_candidates = [
            root / ".q-agent.json",
            root / "templates" / "q-agent.json",
        ]
        for c in config_candidates:
            if c.is_file():
                try:
                    cfg = json.loads(c.read_text(encoding="utf-8"))
                    break
                except Exception:
                    continue

        # Skills explorer: prefer context_retrieval.skill_explorer (the local
        # skills directory). Legacy fallback: providers.skillvault.enabled/path
        # from .q-agent.json files written before the split (template 1.2),
        # where the explorer directory shared the memory-backend slot.
        # Neither key enables the SkillVault memory backend; the explorer only
        # scans local SKILL.md files and never reads the vault.
        explorer_cfg = cfg.get("context_retrieval", {}).get("skill_explorer", {})
        sv_cfg = cfg.get("context_retrieval", {}).get("providers", {}).get("skillvault", {})
        if "enabled" in explorer_cfg:
            is_enabled = bool(explorer_cfg.get("enabled"))
        elif sv_cfg.get("enabled") is not None:
            is_enabled = bool(sv_cfg.get("enabled"))
        elif explorer_cfg.get("path") or sv_cfg.get("path"):
            is_enabled = True
        else:
            is_enabled = False

        status = "active" if is_enabled else "disabled"
        skills: List[Dict[str, Any]] = []

        if is_enabled:
            configured_path = explorer_cfg.get("path") or sv_cfg.get("path")
            rel_dir = configured_path if configured_path else "skills"
            skills_dir = (root / rel_dir).resolve()
            if skills_dir.exists() and skills_dir.is_dir():
                for item in sorted(skills_dir.iterdir()):
                    if item.is_dir():
                        md_file = item / "SKILL.md"
                        json_file = item / "skill.json"
                        if md_file.exists():
                            text = md_file.read_text(encoding="utf-8", errors="replace")
                            fm = ProjectScanner.parse_frontmatter(text)
                            name = fm.get("name") or item.name
                            desc = fm.get("description") or ""
                            ver = fm.get("version") or (fm.get("metadata", {}).get("version") if isinstance(fm.get("metadata"), dict) else None) or "1.0.0"
                            try:
                                rel_p = md_file.relative_to(root).as_posix()
                            except ValueError:
                                rel_p = str(md_file)
                            skills.append({
                                "name": name,
                                "description": desc,
                                "version": str(ver),
                                "path": rel_p,
                                "content": text,
                                "markdown": text,
                            })
                        elif json_file.exists():
                            try:
                                jdata = json.loads(json_file.read_text(encoding="utf-8"))
                            except Exception:
                                jdata = {}
                            name = jdata.get("name") or item.name
                            desc = jdata.get("description") or ""
                            ver = str(jdata.get("version") or "1.0.0")
                            try:
                                rel_p = json_file.relative_to(root).as_posix()
                            except ValueError:
                                rel_p = str(json_file)
                            content = f"# {name}\n\n{desc}\n\n**Version**: {ver}\n"
                            skills.append({
                                "name": name,
                                "description": desc,
                                "version": ver,
                                "path": rel_p,
                                "content": content,
                                "markdown": content,
                            })
                    elif item.is_file() and item.name == "SKILL.md":
                        text = item.read_text(encoding="utf-8", errors="replace")
                        fm = ProjectScanner.parse_frontmatter(text)
                        name = fm.get("name") or item.parent.name
                        desc = fm.get("description") or ""
                        ver = fm.get("version") or (fm.get("metadata", {}).get("version") if isinstance(fm.get("metadata"), dict) else None) or "1.0.0"
                        try:
                            rel_p = item.relative_to(root).as_posix()
                        except ValueError:
                            rel_p = str(item)
                        skills.append({
                            "name": name,
                            "description": desc,
                            "version": str(ver),
                            "path": rel_p,
                            "content": text,
                            "markdown": text,
                        })

        return {
            "enabled": is_enabled,
            "status": status,
            "skills": skills,
        }
