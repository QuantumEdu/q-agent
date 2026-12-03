#!/usr/bin/env python3
"""
q-cockpit: Unified Visual Elicitation & Multi-Agent Observability Cockpit for q-agent.
Zero external dependencies (Pure Python 3 standard library).

Combines:
  1. The Socratic Grill (JasonKu09 grill-with-ui pattern):
     Interactive question cards, staged responses, visual diagrams/prototypes.
  2. The Mission Cockpit (Uncle Bob SwarmForge pattern):
     TDD Task Kanban, Gate approval semaphores (P03, P04, P08), and artifact inspection.
"""

from __future__ import annotations

import argparse
import http.server
import importlib.util
import json
import re
import socketserver
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

# Base directories
HERE = Path(__file__).resolve().parent
UI_DIR = HERE / "ui"
DEFAULT_PORT = 4242

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# Keep one module/ContextVar instance across direct-file and enhanced entrypoints.
_observability: Any = sys.modules.get("cockpit_observability")
if _observability is None:
    _spec = importlib.util.spec_from_file_location("cockpit_observability", HERE / "cockpit_observability.py")
    assert _spec is not None and _spec.loader is not None
    _observability = importlib.util.module_from_spec(_spec)
    sys.modules[_spec.name] = _observability
    _spec.loader.exec_module(_observability)

from cockpit_blueprint import render_blueprint_page  # noqa: E402
from cockpit_mermaid import render_mermaid_page  # noqa: E402
from cockpit_scanner import (  # noqa: E402, F401
    COCKPIT_HOME,
    ProjectScanner,
    SessionManager,
    get_git_root,
    project_key,
)


class CockpitHTTPHandler(http.server.BaseHTTPRequestHandler):
    project_root: Path = Path.cwd()
    session_manager: SessionManager
    active_session_dir: Optional[Path] = None

    def log_message(self, format: str, *args: Any) -> None:
        # Keep server console clean
        pass

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self.serve_ui()
        elif path == "/visual":
            self.serve_visual()
        elif path == "/api/status":
            self.serve_api_status()
        elif path == "/api/communication":
            self.send_json(_observability.communication_snapshot(self.active_session_dir))
        elif path == "/api/diff":
            self.serve_api_diff()
        elif path == "/api/file":
            self.serve_api_file(parse_qs(parsed.query))
        elif path == "/api/skillvault":
            self.serve_api_skillvault()
        else:
            self.send_error(404, "Not Found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", 0))
        raw_data = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            body = json.loads(raw_data)
        except json.JSONDecodeError:
            body = {}

        if path == "/api/grill/answer":
            self.handle_grill_answer(body)
        elif path == "/api/gate/action":
            self.handle_gate_action(body)
        elif path == "/api/grill/add_question":
            self.handle_add_question(body)
        elif path == "/api/session/new":
            self.handle_new_session(body)
        else:
            self.send_error(404, "Unknown API Action")

    def serve_ui(self) -> None:
        index_file = UI_DIR / "index.html"
        if not index_file.exists():
            self.send_error(500, "UI template not found")
            return
        content = index_file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_html(self, content: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _render_mermaid_page(self, diagrams: List[Dict[str, str]]) -> str:
        return render_mermaid_page(diagrams)

    def _render_blueprint_page(self) -> str:
        return render_blueprint_page(self.project_root.name)

    def serve_visual(self) -> None:
        if self.active_session_dir:
            vis_file = self.active_session_dir / "visual.html"
            if vis_file.is_file():
                content = vis_file.read_bytes()
                self._send_html(content)
                return

        root_vis = self.project_root / "visual.html"
        if root_vis.is_file():
            content = root_vis.read_bytes()
            self._send_html(content)
            return

        # Scan Markdown files for Mermaid diagrams
        diagrams: List[Dict[str, str]] = []
        md_candidates: List[Path] = []
        readme = self.project_root / "README.md"
        if readme.is_file():
            md_candidates.append(readme)

        odd_tasks = self.project_root / "odd" / "tasks"
        if odd_tasks.is_dir():
            md_candidates.extend(sorted(odd_tasks.glob("*.md")))

        docs_dir = self.project_root / "docs"
        if docs_dir.is_dir():
            md_candidates.extend(sorted(docs_dir.glob("**/*.md")))

        mermaid_pattern = re.compile(r"```mermaid\s*\n(.*?)\n```", re.DOTALL)
        for md_path in md_candidates:
            try:
                rel = md_path.relative_to(self.project_root).as_posix()
                text = md_path.read_text(encoding="utf-8", errors="replace")
                for match in mermaid_pattern.finditer(text):
                    code = match.group(1).strip()
                    if code:
                        diagrams.append({"source": rel, "code": code})
            except Exception:
                continue

        if diagrams:
            html_content = self._render_mermaid_page(diagrams)
            self._send_html(html_content.encode("utf-8"))
            return

        # Fallback architecture blueprint
        html_content = self._render_blueprint_page()
        self._send_html(html_content.encode("utf-8"))

    def serve_api_status(self) -> None:
        # Load or refresh active session state
        session_state = {}
        if not self.active_session_dir or not self.active_session_dir.exists():
            self.active_session_dir = self.session_manager.get_latest_session(self.project_root)

        if self.active_session_dir and (self.active_session_dir / "state.json").exists():
            session_state = self.session_manager.read_json(self.active_session_dir / "state.json")
        else:
            session_state = {
                "topic": "q-agent Workspace",
                "status": "idle",
                "questions": [],
                "gates": {},
            }

        git_info = ProjectScanner.scan_git_info(self.project_root)
        tasks = ProjectScanner.scan_tasks(self.project_root)
        artifacts = ProjectScanner.scan_artifacts(self.project_root)
        project_version = ProjectScanner.get_project_version(self.project_root)

        # Detect active vs idle:
        # If no active interview questions and no in-progress tasks, status = "idle"
        unanswered_questions = [
            q for q in session_state.get("questions", [])
            if q.get("status") not in ("answered", "resolved")
        ]
        in_progress_tasks = [
            t for t in tasks
            if t.get("status") == "in_progress"
        ]

        if not unanswered_questions and not in_progress_tasks:
            project_status = "idle"
            active_phase = None
        else:
            project_status = "active"
            if unanswered_questions:
                active_phase = session_state.get("phase") or "P04"
            else:
                active_phase = session_state.get("phase") or "P08"

        has_visual = bool(
            (self.active_session_dir and (self.active_session_dir / "visual.html").exists())
            or (self.project_root / "visual.html").exists()
        )

        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "project": {
                "name": self.project_root.name,
                "path": str(self.project_root),
                "version": project_version,
                "status": project_status,
                "active_phase": active_phase,
                "git": git_info,
            },
            "session": session_state,
            "tasks": tasks,
            "artifacts": artifacts,
            "has_visual": has_visual,
            "communication": _observability.communication_snapshot(self.active_session_dir),
        }

        self.send_json(payload)

    def serve_api_diff(self) -> None:
        diff_text = ""
        additions = 0
        deletions = 0
        files_list = []
        try:
            res = subprocess.run(["git", "diff", "HEAD"], cwd=self.project_root, capture_output=True, text=True)
            diff_text = res.stdout if res.returncode == 0 else ""
            if not diff_text.strip():
                # If working tree is clean, show diff of latest commit
                res2 = subprocess.run(["git", "diff", "HEAD~1..HEAD"], cwd=self.project_root, capture_output=True, text=True)
                if res2.returncode == 0 and res2.stdout.strip():
                    diff_text = res2.stdout

            # Parse numstat
            n_res = subprocess.run(["git", "diff", "--numstat", "HEAD"], cwd=self.project_root, capture_output=True, text=True)
            stat_out = n_res.stdout if (n_res.returncode == 0 and n_res.stdout.strip()) else ""
            if not stat_out.strip():
                n_res2 = subprocess.run(["git", "diff", "--numstat", "HEAD~1..HEAD"], cwd=self.project_root, capture_output=True, text=True)
                if n_res2.returncode == 0:
                    stat_out = n_res2.stdout

            for line in stat_out.splitlines():
                parts = line.strip().split("\t")
                if len(parts) >= 3:
                    a = int(parts[0]) if parts[0].isdigit() else 0
                    d = int(parts[1]) if parts[1].isdigit() else 0
                    additions += a
                    deletions += d
                    files_list.append({"file": parts[2], "add": a, "del": d})
        except Exception as e:
            diff_text = f"Error capturing diff: {e}"

        self.send_json({
            "diff": diff_text,
            "stats": {
                "files_changed": len(files_list),
                "additions": additions,
                "deletions": deletions,
                "total_loc": additions + deletions,
                "files": files_list,
            }
        })

    def serve_api_file(self, query: Dict[str, List[str]]) -> None:
        rel_path = query.get("path", [""])[0]
        if not rel_path:
            self.send_error(400, "Missing path parameter")
            return

        target = (self.project_root / rel_path).resolve()
        # Security check: must stay strictly within project root
        try:
            target.relative_to(self.project_root.resolve())
        except ValueError:
            self.send_error(403, "Access Denied")
            return

        private_tasks = (self.project_root / '.cache/q-agent-tasks').resolve()
        if target.is_relative_to(private_tasks):
            self.send_error(403, "Private task runtime data")
            return

        if not target.exists() or target.is_dir():
            self.send_error(404, "File not found")
            return

        try:
            content = target.read_text(encoding="utf-8", errors="replace")
            self.send_json({"path": rel_path, "content": content})
        except Exception as e:
            self.send_error(500, str(e))

    def serve_api_skillvault(self) -> None:
        data = ProjectScanner.scan_skillvault(self.project_root)
        self.send_json(data)

    def handle_grill_answer(self, body: Dict[str, Any]) -> None:
        if not self.active_session_dir:
            self.send_error(400, "No active session")
            return

        # Record event in events.jsonl
        self.session_manager.append_event(self.active_session_dir, {
            "type": "answer_submitted",
            "answers": body.get("answers", {}),
            "feedback": body.get("feedback", ""),
        })

        # Update state.json questions status
        state_file = self.active_session_dir / "state.json"
        if state_file.exists():
            state = self.session_manager.read_json(state_file)
            answers = body.get("answers", {})
            for q in state.get("questions", []):
                qid = q.get("id")
                if qid in answers:
                    q["status"] = "answered"
                    q["user_answer"] = answers[qid]
            self.session_manager.write_json(state_file, state)

        self.send_json({"status": "ok", "message": "Answers recorded"})

    def handle_gate_action(self, body: Dict[str, Any]) -> None:
        gate_name = body.get("gate")
        action = body.get("action")  # approve | reject
        notes = body.get("notes", "")

        if not gate_name or action not in ["approve", "reject"]:
            self.send_error(400, "Invalid gate action")
            return

        if self.active_session_dir:
            self.session_manager.append_event(self.active_session_dir, {
                "type": "gate_decision",
                "gate": gate_name,
                "action": action,
                "notes": notes,
            })
            state_file = self.active_session_dir / "state.json"
            if state_file.exists():
                state = self.session_manager.read_json(state_file)
                gates = state.setdefault("gates", {})
                gates[gate_name] = {
                    "status": "approved" if action == "approve" else "rejected",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "notes": notes,
                }
                self.session_manager.write_json(state_file, state)

        self.send_json({"status": "ok", "gate": gate_name, "decision": action})

    def handle_add_question(self, body: Dict[str, Any]) -> None:
        if not self.active_session_dir:
            self.send_error(400, "No active session")
            return

        state_file = self.active_session_dir / "state.json"
        if not state_file.exists():
            self.send_error(400, "state.json missing")
            return

        state = self.session_manager.read_json(state_file)
        questions = state.setdefault("questions", [])
        new_q = {
            "id": f"q{len(questions) + 1}",
            "title": body.get("title", f"Pregunta #{len(questions) + 1}"),
            "question": body.get("question", ""),
            "recommendation": body.get("recommendation", ""),
            "status": "unanswered",
        }
        questions.append(new_q)
        self.session_manager.write_json(state_file, state)
        self.send_json({"status": "ok", "question": new_q})

    def handle_new_session(self, body: Dict[str, Any]) -> None:
        topic = body.get("topic", "Architectural Review")
        doc = body.get("doc")
        new_session = self.session_manager.create_session(self.project_root, topic, doc)
        self.active_session_dir = new_session
        self.send_json({"status": "ok", "session_dir": str(new_session)})

    def _set_cors_headers(self) -> None:
        origin = self.headers.get("Origin", "")
        if origin:
            parsed = urlparse(origin)
            if parsed.hostname in ("localhost", "127.0.0.1", "::1"):
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Vary", "Origin")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._set_cors_headers()
        self.end_headers()

    def send_json(self, data: Any, code: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(raw)


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def run_server(port: int = DEFAULT_PORT, project_dir: Optional[Path] = None, session_dir: Optional[Path] = None, host: str = "127.0.0.1") -> None:
    root = get_git_root(project_dir or Path.cwd())
    manager = SessionManager()

    active_session = session_dir
    if not active_session:
        active_session = manager.get_latest_session(root)
        if not active_session:
            active_session = manager.create_session(root, topic=f"Auditoría y Plan {root.name}")

    CockpitHTTPHandler.project_root = root
    CockpitHTTPHandler.session_manager = manager
    CockpitHTTPHandler.active_session_dir = active_session

    print("\n🚀 [q-cockpit] Cockpit Web Server running at:")
    print(f"   ➜ http://{host}:{port}")
    print(f"   📁 Project: {root}")
    print(f"   🏷️  Session: {active_session.name if active_session else 'Default'}")
    print("   💡 Zero Node.js / Pure Python 3 runtime.\n")

    with ThreadedTCPServer((host, port), CockpitHTTPHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down q-cockpit...")
            httpd.shutdown()


def cli_main() -> None:
    parser = argparse.ArgumentParser(description="q-cockpit: Visual Elicitation & Mission Cockpit for q-agent")
    parser.add_argument("--tui", action="store_true", help="Launch interactive Terminal User Interface (q-cockpit TUI)")
    parser.add_argument("--project", type=str, default=None, help="Target project directory")
    subparsers = parser.add_subparsers(dest="command", required=False)

    # serve command
    serve_p = subparsers.add_parser("serve", help="Launch interactive web cockpit")
    serve_p.add_argument("--host", type=str, default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    serve_p.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to bind (default: 4242)")
    serve_p.add_argument("--project", type=str, default=None, help="Target project directory")
    serve_p.add_argument("--session", type=str, default=None, help="Specific session directory")
    serve_p.add_argument("--tui", action="store_true", help="Launch interactive Terminal User Interface (q-cockpit TUI)")

    # tui command
    tui_p = subparsers.add_parser("tui", help="Launch interactive Terminal User Interface (q-cockpit TUI)")
    tui_p.add_argument("--project", type=str, default=None, help="Target project directory")

    # new session
    new_p = subparsers.add_parser("new", help="Create a new interview session")
    new_p.add_argument("--topic", type=str, required=True, help="Topic of the interview/grill")
    new_p.add_argument("--doc", type=str, default=None, help="Target markdown design doc path")
    new_p.add_argument("--project", type=str, default=None, help="Target project directory")

    # wait command (for agent CLI integration)
    wait_p = subparsers.add_parser("wait", help="Wait for user input in events.jsonl")
    wait_p.add_argument("--session", type=str, required=True, help="Session directory to watch")
    wait_p.add_argument("--timeout", type=int, default=300, help="Max wait time in seconds")

    args = parser.parse_args()

    if getattr(args, "tui", False) or args.command == "tui":
        try:
            import q_cockpit_tui
        except ImportError:
            from tools.q_cockpit import q_cockpit_tui  # type: ignore[no-redef]
        sys.exit(q_cockpit_tui.main(project_dir=getattr(args, "project", None)))

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "serve":
        p_dir = Path(args.project).resolve() if args.project else None
        s_dir = Path(args.session).resolve() if args.session else None
        run_server(port=args.port, project_dir=p_dir, session_dir=s_dir, host=args.host)

    elif args.command == "new":
        root = get_git_root(Path(args.project).resolve() if args.project else Path.cwd())
        mgr = SessionManager()
        sess = mgr.create_session(root, args.topic, args.doc)
        print(json.dumps({
            "status": "created",
            "session_dir": str(sess),
            "topic": args.topic,
            "project": str(root),
        }, indent=2))

    elif args.command == "wait":
        sess_dir = Path(args.session).resolve()
        events_file = sess_dir / "events.jsonl"
        if not events_file.exists():
            print(f"Error: {events_file} does not exist", file=sys.stderr)
            sys.exit(1)

        start_size = events_file.stat().st_size
        start_time = time.time()
        print(f"Waiting for new events in {events_file}...")

        while time.time() - start_time < args.timeout:
            current_size = events_file.stat().st_size
            if current_size > start_size:
                with open(events_file, "r", encoding="utf-8") as f:
                    f.seek(start_size)
                    new_lines = f.readlines()
                print("".join(new_lines).strip())
                sys.exit(0)
            time.sleep(1)

        print("Timeout waiting for user input", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    cli_main()
