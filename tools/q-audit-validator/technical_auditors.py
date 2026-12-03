"""Domain-specific technical contract auditors (CI, DR, Observability, API)."""

import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from technical_helpers import (  # noqa: E402
    BASE_IGNORED_DIRS,
    DOC_IGNORED_DIRS,
    code_lines,
    find_files,
    line_evidence,
    safe_read,
    strip_install_commands,
    workflow_run_lines,
)

def _audit_ci_integrity(report: dict, target_dir: Path, workflow_files: list[Path]) -> None:
    # ── CONTRACT A03: GitHub & CI Integrity ──────────────────────────────────
    a03 = report["contracts"]["A03_github_ci_integrity"]

    # 1. .gitignore
    gitignore_path = target_dir / ".gitignore"
    if gitignore_path.exists():
        a03["checks"].append({
            "id": "A03-GITIGNORE",
            "name": "VCS Ignore (.gitignore)",
            "status": "PASS",
            "severity": "PASS",
            "message": ".gitignore exists at project root",
        })
    else:
        a03["checks"].append({
            "id": "A03-GITIGNORE",
            "name": "VCS Ignore (.gitignore)",
            "status": "FAIL",
            "severity": "CRITICAL",
            "message": ".gitignore is missing at project root",
        })

    # 2. CI workflows (.github/workflows/*.yml | *.yaml)

    if workflow_files:
        rel_names = ", ".join(str(f.relative_to(target_dir)) for f in workflow_files)
        a03["checks"].append({
            "id": "A03-WORKFLOWS",
            "name": "CI Workflow Definitions",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Found {len(workflow_files)} CI workflow file(s): {rel_names}",
        })
    else:
        a03["checks"].append({
            "id": "A03-WORKFLOWS",
            "name": "CI Workflow Definitions",
            "status": "FAIL",
            "severity": "CRITICAL",
            "message": "No CI workflow definitions (.yml/.yaml) found in .github/workflows/",
        })

    # 3. Workflow triggers (push, pull_request)
    if workflow_files:
        triggers_found = set()
        trigger_pr_pat = re.compile(
            r"(?:^|\n)\s*(?:pull_request|pull_request_target)\s*:|on:\s*\[?[^\]\n]*pull_request[^\]\n]*\]?",
            re.M,
        )
        trigger_push_pat = re.compile(
            r"(?:^|\n)\s*push\s*:|on:\s*\[?[^\]\n]*push[^\]\n]*\]?",
            re.M,
        )

        for wf in workflow_files:
            content = safe_read(wf)
            if trigger_pr_pat.search(content):
                triggers_found.add("pull_request")
            if trigger_push_pat.search(content):
                triggers_found.add("push")

        if triggers_found:
            a03["checks"].append({
                "id": "A03-TRIGGERS",
                "name": "Workflow Triggers",
                "status": "PASS",
                "severity": "PASS",
                "message": f"CI triggers verified ({', '.join(sorted(triggers_found))})",
            })
        else:
            a03["checks"].append({
                "id": "A03-TRIGGERS",
                "name": "Workflow Triggers",
                "status": "WARN",
                "severity": "WARNING",
                "message": "No push or pull_request triggers found in workflow definitions",
            })

        # 4. Test / Lint commands executed by workflow run steps (not job names or comments)
        test_lint_pat = re.compile(
            r"\b(test|lint|py_compile|compileall|unittest|pytest|eslint|jest|vitest|npm\s+(?:run\s+)?test|cargo\s+test|go\s+test|mvn\s+test|flake8|mypy|ruff)\b",
            re.I,
        )
        test_lint_evidence = line_evidence(
            workflow_files,
            target_dir,
            test_lint_pat,
            lines_fn=lambda content: (
                (n, c) for n, c in ((n, strip_install_commands(c)) for n, c in workflow_run_lines(content)) if c
            ),
        )
        if test_lint_evidence:
            a03["checks"].append({
                "id": "A03-TEST-LINT",
                "name": "Automated Test/Lint Gates",
                "status": "PASS",
                "severity": "PASS",
                "message": "Test/lint commands executed by CI run steps",
                "evidence": test_lint_evidence,
                "evidence_level": "VERIFIED",
            })
        else:
            a03["checks"].append({
                "id": "A03-TEST-LINT",
                "name": "Automated Test/Lint Gates",
                "status": "WARN",
                "severity": "WARNING",
                "message": "No CI run step executes a test or lint command (job names and comments do not count)",
            })
    else:
        a03["checks"].append({
            "id": "A03-TRIGGERS",
            "name": "Workflow Triggers",
            "status": "WARN",
            "severity": "WARNING",
            "message": "Cannot evaluate triggers: no workflow files found",
        })
        a03["checks"].append({
            "id": "A03-TEST-LINT",
            "name": "Automated Test/Lint Gates",
            "status": "WARN",
            "severity": "WARNING",
            "message": "Cannot evaluate test/lint steps: no workflow files found",
        })

    # 5. Dependabot / Renovate
    dependabot_yml = target_dir / ".github" / "dependabot.yml"
    dependabot_yaml = target_dir / ".github" / "dependabot.yaml"
    renovate_candidates = [
        target_dir / "renovate.json",
        target_dir / ".renovaterc",
        target_dir / ".renovaterc.json",
        target_dir / ".github" / "renovate.json",
    ]

    dep_path = None
    if dependabot_yml.exists():
        dep_path = ".github/dependabot.yml"
    elif dependabot_yaml.exists():
        dep_path = ".github/dependabot.yaml"
    else:
        for r_cand in renovate_candidates:
            if r_cand.exists():
                dep_path = str(r_cand.relative_to(target_dir))
                break

    if dep_path:
        a03["checks"].append({
            "id": "A03-DEPENDABOT",
            "name": "Dependency Automation",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Dependency automation configured ({dep_path})",
        })
    else:
        a03["checks"].append({
            "id": "A03-DEPENDABOT",
            "name": "Dependency Automation",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No Dependabot (.github/dependabot.yml) or Renovate configuration found",
        })


def _audit_disaster_recovery(report: dict, target_dir: Path, self_path: Path, workflow_files: list[Path]) -> None:
    # ── CONTRACT A17: Disaster Recovery Contract ─────────────────────────────
    a17 = report["contracts"]["A17_disaster_recovery"]

    # 1. Backup strategy & runbooks
    backup_regex = re.compile(r"backup|snapshot|pg_dump|mysqldump|\bdr\b|disaster-recovery|mongodump", re.I)
    backup_files = find_files(
        target_dir,
        lambda name, path: (
            path.resolve() != self_path
            and (
                bool(backup_regex.search(name))
                or (
                    any(part.lower() in ("docs", "runbooks", "scripts") for part in path.parts)
                    and bool(backup_regex.search(str(path.relative_to(target_dir)).lower()))
                )
            )
        ),
        max_depth=4,
        ignored_dirs=BASE_IGNORED_DIRS,
    )

    backup_files = [f for f in backup_files if safe_read(f).strip()]
    backup_workflow_evidence = line_evidence(workflow_files, target_dir, backup_regex, lines_fn=workflow_run_lines)

    if backup_files or backup_workflow_evidence:
        evidence = [str(f.relative_to(target_dir)) for f in backup_files[:3]] + backup_workflow_evidence
        a17["checks"].append({
            "id": "A17-BACKUP",
            "name": "Backup Strategy & Runbooks",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Disaster recovery / backup artifacts detected: {', '.join(evidence)}",
            "evidence": evidence,
        })
    else:
        a17["checks"].append({
            "id": "A17-BACKUP",
            "name": "Backup Strategy & Runbooks",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No backup scripts, snapshot configs, or DR runbooks found",
        })

    # 2. Rollback capabilities in deploy workflows/scripts
    rollback_regex = re.compile(r"\b(rollback|canary|revert|blue-green|helm\s+rollback)\b", re.I)
    deploy_candidates = find_files(
        target_dir,
        lambda name, path: (
            path.resolve() != self_path
            and (
                "deploy" in name.lower()
                or any(k in str(path.relative_to(target_dir)).lower() for k in ("k8s", "helm", "terraform"))
                or name.lower().endswith((".sh", ".ps1"))
            )
            and not str(path.relative_to(target_dir)).lower().startswith(("prompts", "references"))
        ),
        max_depth=4,
        ignored_dirs=DOC_IGNORED_DIRS,
    )

    rollback_evidence = line_evidence(workflow_files, target_dir, rollback_regex, lines_fn=workflow_run_lines)
    rollback_evidence += line_evidence(deploy_candidates, target_dir, rollback_regex)

    if rollback_evidence:
        a17["checks"].append({
            "id": "A17-ROLLBACK",
            "name": "Rollback & Resilience Capabilities",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Rollback or canary deployment mechanisms identified ({', '.join(rollback_evidence[:3])})",
            "evidence": rollback_evidence[:3],
        })
    else:
        a17["checks"].append({
            "id": "A17-ROLLBACK",
            "name": "Rollback & Resilience Capabilities",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No rollback, canary, or revert mechanisms identified in deploy workflows/scripts",
        })

    # 3. Healthcheck definition
    # Declarative probes (Docker HEALTHCHECK, compose healthcheck, k8s probes) are VERIFIED;
    # a route string in source code is only DETECTED.
    health_patterns = [
        (re.compile(r"^\s*HEALTHCHECK\s+(?:--\S+\s+)*(?:CMD\b|\\\s*$)", re.I), "VERIFIED"),
        (re.compile(r"^\s*healthcheck\s*:"), "VERIFIED"),
        (re.compile(r"\b(readinessProbe|livenessProbe)\s*:"), "VERIFIED"),
        (re.compile(r"['\"]/(?:health|healthz|ping|livez|readyz)['\"]", re.I), "DETECTED"),
        (re.compile(r"path\s*==\s*['\"]/(?:health|healthz|ping)['\"]", re.I), "DETECTED"),
    ]

    server_candidates = find_files(
        target_dir,
        lambda name, path: (
            path.resolve() != self_path
            and ("docker" in name.lower() or bool(re.search(r"\.(py|js|ts|go|ya?ml)$", name, re.I)))
        ),
        max_depth=4,
        ignored_dirs=DOC_IGNORED_DIRS,
    )

    health_hits: dict[str, list[str]] = {"VERIFIED": [], "DETECTED": []}
    for f in server_candidates:
        found: dict[str, str] = {}
        for number, line in code_lines(safe_read(f)):
            level = next((lvl for pat, lvl in health_patterns if pat.search(line)), None)
            if level and level not in found:
                found[level] = f"{f.relative_to(target_dir)}:{number}"
            if "VERIFIED" in found:
                break
        for level, ref in found.items():
            health_hits[level].append(ref)
    health_level = "VERIFIED" if health_hits["VERIFIED"] else "DETECTED"
    health_evidence = health_hits[health_level][:3]

    if health_evidence:
        a17["checks"].append({
            "id": "A17-HEALTHCHECK",
            "name": "Healthcheck Endpoint",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Healthcheck definition detected ({', '.join(health_evidence)})",
            "evidence": health_evidence,
            "evidence_level": health_level,
        })
    else:
        a17["checks"].append({
            "id": "A17-HEALTHCHECK",
            "name": "Healthcheck Endpoint",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No healthcheck definition (/health, /healthz, /ping, or Docker HEALTHCHECK) found",
        })


def _audit_observability(report: dict, target_dir: Path, code_files: list[Path]) -> None:
    # ── CONTRACT A14: Observability & Telemetry ──────────────────────────────
    a14 = report["contracts"]["A14_observability_telemetry"]

    logging_keywords = [
        "winston", "pino", "loguru", "logging", "sentry", "opentelemetry",
        "prometheus", "datadog", "bunyan", "morgan", "serilog", "structlog",
        "newrelic", "dynatrace", "statsd",
    ]
    logging_regex = re.compile(rf"\b({'|'.join(logging_keywords)})\b", re.I)

    manifest_names = ["package.json", "requirements.txt", "pyproject.toml", "Pipfile", "go.mod", "Cargo.toml", "composer.json"]
    manifest_files = [target_dir / m for m in manifest_names if (target_dir / m).exists()]

    logging_found = False
    detected_logger = ""

    for mf in manifest_files:
        content = safe_read(mf)
        m = logging_regex.search(content)
        if m:
            logging_found = True
            detected_logger = f"{m.group(1)} in {mf.relative_to(target_dir)}"
            break

    if not logging_found:
        code_log_pat = re.compile(
            r"(?:import\s+logging\b|from\s+logging\s+import|require\((\"|')pino(\"|')\)|require\((\"|')winston(\"|')\)|from\s+loguru\s+import|import\s+loguru|@opentelemetry|datadog|prometheus_client)",
            re.I,
        )
        for f in code_files:
            content = safe_read(f)
            if code_log_pat.search(content):
                logging_found = True
                detected_logger = str(f.relative_to(target_dir))
                break

    if logging_found:
        a14["checks"].append({
            "id": "A14-LOGGING",
            "name": "Structured Logging / APM",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Structured logging / APM / metrics configured ({detected_logger})",
        })
    else:
        a14["checks"].append({
            "id": "A14-LOGGING",
            "name": "Structured Logging / APM",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No structured logging (pino/winston/loguru), APM, or metrics libraries detected",
        })

    # 2. Request correlation / tracing middleware
    correlation_regex = re.compile(
        r"\b(correlationId|correlation_id|requestId|request_id|x-request-id|traceparent|tracing|tracer|trace_id|distributed-tracing|X-Correlation-ID)\b",
        re.I,
    )
    correlation_found = False
    correlation_location = ""
    for f in code_files:
        content = safe_read(f)
        if correlation_regex.search(content):
            correlation_found = True
            correlation_location = str(f.relative_to(target_dir))
            break

    if correlation_found:
        a14["checks"].append({
            "id": "A14-TRACING",
            "name": "Request Correlation & Tracing",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Request correlation or tracing detected ({correlation_location})",
        })
    else:
        a14["checks"].append({
            "id": "A14-TRACING",
            "name": "Request Correlation & Tracing",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No request correlation (x-request-id / correlation_id) or tracing middleware detected",
        })


def _audit_api_contracts(report: dict, target_dir: Path, self_path: Path, code_files: list[Path]) -> None:
    # ── CONTRACT A06: API Contracts Catalog ──────────────────────────────────
    a06 = report["contracts"]["A06_api_contracts"]

    # 1. OpenAPI / Swagger specs
    spec_files = find_files(
        target_dir,
        lambda name, path: (
            path.resolve() != self_path
            and (
                name.lower().startswith(("openapi.", "swagger."))
                or name.lower() in ("openapi.json", "openapi.yaml", "openapi.yml", "swagger.json", "swagger.yaml", "swagger.yml")
            )
        ),
        max_depth=4,
        ignored_dirs=BASE_IGNORED_DIRS,
    )

    if spec_files:
        rel_specs = ", ".join(str(f.relative_to(target_dir)) for f in spec_files)
        a06["checks"].append({
            "id": "A06-OPENAPI",
            "name": "OpenAPI / Swagger Specs",
            "status": "PASS",
            "severity": "PASS",
            "message": f"OpenAPI/Swagger specification found: {rel_specs}",
        })
    else:
        a06["checks"].append({
            "id": "A06-OPENAPI",
            "name": "OpenAPI / Swagger Specs",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No OpenAPI or Swagger specification files found (openapi.*, swagger.*)",
        })

    # 2. Route definitions / Controller catalog
    routes_found = False
    routes_location = ""

    route_dir_names = {"routes", "controllers", "api", "endpoints"}
    found_route_dirs = []
    try:
        for ent in target_dir.iterdir():
            if ent.is_dir() and ent.name.lower() in route_dir_names:
                found_route_dirs.append(ent.name)
    except (PermissionError, OSError):
        pass

    if found_route_dirs:
        routes_found = True
        routes_location = f"Directory {', '.join(found_route_dirs)}"
    else:
        route_file_names = {
            "routes.py", "router.py", "urls.py", "api.py",
            "routes.js", "routes.ts", "router.js", "router.ts",
        }
        route_files = find_files(
            target_dir,
            lambda name, path: name.lower() in route_file_names,
            max_depth=4,
            ignored_dirs=DOC_IGNORED_DIRS,
        )
        if route_files:
            routes_found = True
            routes_location = str(route_files[0].relative_to(target_dir))
        else:
            route_code_pat = re.compile(
                r"(?:@app\.(?:route|get|post|put|delete|patch)|@router\.(?:get|post|put|delete|patch)|app\.(?:get|post|put|delete|patch)\s*\(|router\.(?:get|post|put|delete|patch)\s*\(|path\s*==\s*['\"]/api/|['\"]/api/[a-zA-Z0-9_\-/]+['\"])"
            )
            for f in code_files:
                content = safe_read(f)
                if route_code_pat.search(content):
                    routes_found = True
                    routes_location = str(f.relative_to(target_dir))
                    break

    if routes_found:
        a06["checks"].append({
            "id": "A06-ROUTES",
            "name": "Route Definitions & Catalog",
            "status": "PASS",
            "severity": "PASS",
            "message": f"Route definitions or controller catalog detected ({routes_location})",
        })
    else:
        a06["checks"].append({
            "id": "A06-ROUTES",
            "name": "Route Definitions & Catalog",
            "status": "WARN",
            "severity": "WARNING",
            "message": "No route definitions, controller directories, or API endpoints detected",
        })
