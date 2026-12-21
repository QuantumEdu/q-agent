"""Declarative workflow blueprint YAML loader and validator (stdlib zero-dep)."""

from __future__ import annotations

from collections import deque
import json
from pathlib import Path
from typing import Any

VALID_WORKER_MODES = {"inline", "inline_or_worktree", "isolated_subagent"}
VALID_GATE_KINDS = {"human", "mechanical", "isolated_review"}
VALID_OVERRIDE_VALUES = {"enabled", "disabled"}
RESERVED_STAGE_NAMES = {"start", "end"}
PATH_LIST_FIELDS = ("skills", "tools", "references", "templates")


def _strip_comment(line: str) -> str:
    """Remove trailing # comments that appear outside single/double quotes."""
    in_single = False
    in_double = False
    escape = False
    for idx, ch in enumerate(line):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_double:
            escape = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx].rstrip()
    return line.rstrip()


def _split_inline_list(inner: str) -> list[str]:
    """Split a comma-separated inline YAML list respecting quotes."""
    items: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escape = False
    for ch in inner:
        if escape:
            buf.append(ch)
            escape = False
            continue
        if ch == "\\" and in_double:
            buf.append(ch)
            escape = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
        elif ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
        elif ch == "," and not in_single and not in_double:
            token = "".join(buf).strip()
            if token:
                items.append(token)
            buf = []
        else:
            buf.append(ch)
    if in_single or in_double:
        raise ValueError(f"Unterminated quote in inline list: [{inner}]")
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def _parse_scalar(raw: str) -> Any:
    """Parse a YAML scalar, inline list, or empty inline mapping."""
    val = raw.strip()
    if val == "":
        return ""
    if val == "{}":
        return {}
    if val == "[]":
        return []
    if val.startswith("[") and val.endswith("]"):
        return [_parse_scalar(item) for item in _split_inline_list(val[1:-1])]
    if val.startswith('"'):
        parsed, end = json.JSONDecoder().raw_decode(val)
        if val[end:].strip():
            raise ValueError(f"Unexpected trailing characters in scalar: {val!r}")
        return parsed
    if val.startswith("'"):
        if not val.endswith("'") or len(val) < 2:
            raise ValueError(f"Unterminated single-quoted scalar: {val!r}")
        return val[1:-1].replace("''", "'")
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if val.lstrip("-").isdigit() and val != "-":
        return int(val)
    return val


def _tokenize_lines(text: str) -> list[tuple[int, str]]:
    """Return non-empty, comment-stripped (indent, content) lines."""
    tokens: list[tuple[int, str]] = []
    for raw in text.splitlines():
        cleaned = _strip_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        if "\t" in cleaned[:indent]:
            raise ValueError("Tabs are not supported for YAML indentation")
        tokens.append((indent, cleaned.lstrip(" ")))
    return tokens


def _split_mapping_entry(text: str) -> tuple[str, str] | None:
    """Split 'key: value' outside quotes; return None if not a mapping entry."""
    in_single = False
    in_double = False
    escape = False
    for idx, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_double:
            escape = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ":" and not in_single and not in_double:
            if idx + 1 == len(text) or text[idx + 1] == " ":
                key = text[:idx].strip()
                if not key:
                    return None
                return str(_parse_scalar(key)), text[idx + 1 :].strip()
    return None


def _parse_block(tokens: list[tuple[int, str]], index: int, indent: int) -> tuple[Any, int]:
    """Recursively parse an indented YAML mapping or sequence block."""
    if index >= len(tokens):
        return {}, index
    if tokens[index][1].startswith("- "):
        return _parse_sequence(tokens, index, indent)
    return _parse_mapping(tokens, index, indent)


def _parse_sequence(tokens: list[tuple[int, str]], index: int, indent: int) -> tuple[list[Any], int]:
    items: list[Any] = []
    while index < len(tokens):
        cur_indent, content = tokens[index]
        if cur_indent < indent:
            break
        if cur_indent > indent:
            raise ValueError(f"Unexpected indentation in sequence: {content!r}")
        if not content.startswith("- "):
            break
        rest = content[2:].strip()
        index += 1
        entry = _split_mapping_entry(rest)
        if entry is not None:
            key, raw_val = entry
            obj: dict[str, Any] = {}
            if raw_val == "":
                if index < len(tokens) and tokens[index][0] > cur_indent:
                    obj[key], index = _parse_block(tokens, index, tokens[index][0])
                else:
                    obj[key] = None
            else:
                obj[key] = _parse_scalar(raw_val)
            if index < len(tokens) and tokens[index][0] > cur_indent:
                child_indent = tokens[index][0]
                extra, index = _parse_mapping(tokens, index, child_indent)
                obj.update(extra)
            items.append(obj)
        else:
            items.append(_parse_scalar(rest))
    return items, index


def _parse_mapping(tokens: list[tuple[int, str]], index: int, indent: int) -> tuple[dict[str, Any], int]:
    mapping: dict[str, Any] = {}
    while index < len(tokens):
        cur_indent, content = tokens[index]
        if cur_indent < indent:
            break
        if cur_indent > indent:
            raise ValueError(f"Unexpected indentation in mapping: {content!r}")
        if content.startswith("- "):
            break
        entry = _split_mapping_entry(content)
        if entry is None:
            raise ValueError(f"Invalid mapping line: {content!r}")
        key, raw_val = entry
        index += 1
        if raw_val == "":
            if index < len(tokens) and tokens[index][0] > cur_indent:
                mapping[key], index = _parse_block(tokens, index, tokens[index][0])
            else:
                mapping[key] = None
        else:
            mapping[key] = _parse_scalar(raw_val)
    return mapping, index


def parse_simple_yaml(text: str) -> Any:
    """Parse the clean YAML subset used by workflows/blueprint.yaml (zero-dep)."""
    tokens = _tokenize_lines(text)
    if not tokens:
        return {}
    result, next_index = _parse_block(tokens, 0, tokens[0][0])
    if next_index < len(tokens):
        raise ValueError(f"Unexpected trailing YAML token: {tokens[next_index][1]!r}")
    return result


def load_blueprint_yaml(path: Path, *, force_stdlib: bool = False) -> Any:
    """Load YAML using PyYAML if available, otherwise fall back to parse_simple_yaml."""
    text = path.read_text(encoding="utf-8")
    if not force_stdlib:
        try:
            import yaml  # type: ignore[import-untyped]
        except ImportError:
            yaml = None
        if yaml is not None:
            return yaml.safe_load(text)
    return parse_simple_yaml(text)


def _finding(doc: Path, reference: str, kind: str, detail: str) -> dict[str, str]:
    return {
        "doc": str(doc),
        "reference": reference,
        "kind": kind,
        "detail": detail,
    }


def _check_repo_path(root: Path, doc: Path, rel_path: str) -> list[dict[str, str]]:
    if not isinstance(rel_path, str) or not rel_path.strip():
        return [_finding(doc, str(rel_path), "missing-blueprint-ref", "empty path reference in blueprint")]
    cleaned = rel_path.strip()
    if cleaned.startswith("/") or ".." in Path(cleaned).parts:
        return [_finding(doc, cleaned, "missing-blueprint-ref", f"unsafe path reference '{cleaned}' in blueprint")]
    target = root / cleaned
    if not target.exists():
        return [_finding(doc, cleaned, "missing-blueprint-ref", f"referenced in {doc.name} but not on disk")]
    if target.is_file() and target.stat().st_size == 0:
        return [_finding(doc, cleaned, "empty-blueprint-ref", f"referenced file '{cleaned}' is empty")]
    return []


def _validate_transitions(
    doc: Path,
    owner: str,
    raw_to: Any,
    stages: dict[str, Any],
    *,
    allow_end: bool,
) -> tuple[list[str], list[dict[str, str]]]:
    findings: list[dict[str, str]] = []
    targets: list[str] = []
    if not isinstance(raw_to, list) or not raw_to:
        findings.append(_finding(doc, f"{owner}.to", "invalid-transition", f"'{owner}.to' must be a non-empty list"))
        return targets, findings
    for idx, edge in enumerate(raw_to):
        if not isinstance(edge, dict):
            findings.append(_finding(doc, f"{owner}.to[{idx}]", "invalid-transition", "transition entry must be a mapping"))
            continue
        stage_target = edge.get("stage")
        when = edge.get("when")
        if not isinstance(stage_target, str) or not stage_target.strip():
            findings.append(_finding(doc, f"{owner}.to[{idx}].stage", "invalid-transition", "transition 'stage' must be a non-empty string"))
            continue
        if not isinstance(when, str) or not when.strip():
            findings.append(_finding(doc, f"{owner}.to[{idx}].when", "invalid-transition", f"transition from '{owner}' to '{stage_target}' requires 'when' prose"))
        if stage_target == "end":
            if not allow_end:
                findings.append(_finding(doc, f"{owner}.to->{stage_target}", "unknown-stage-target", f"'{owner}.to' cannot target reserved 'end'"))
            else:
                targets.append(stage_target)
        elif stage_target not in stages:
            findings.append(_finding(doc, f"{owner}.to->{stage_target}", "unknown-stage-target", f"'{owner}.to' targets unknown stage '{stage_target}'"))
        else:
            targets.append(stage_target)
    return targets, findings


def _validate_workflow_config(
    root: Path,
    config_path: Path,
    policies: dict[str, Any],
    gates: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    try:
        config_data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [_finding(config_path, config_path.name, "invalid-workflow-config", str(exc))]
    if not isinstance(config_data, dict):
        return [_finding(config_path, config_path.name, "invalid-workflow-config", "config root must be a JSON object")]
    workflow = config_data.get("workflow")
    if workflow is None:
        return findings
    if not isinstance(workflow, dict):
        return [_finding(config_path, "workflow", "invalid-workflow-config", "'workflow' must be a JSON object")]

    bp_ref = workflow.get("blueprint")
    if bp_ref is not None:
        findings.extend(_check_repo_path(root, config_path, str(bp_ref)))

    for policy_name, policy_def in policies.items():
        if policy_name not in workflow or workflow[policy_name] is None:
            continue
        choices = policy_def.get("choices") if isinstance(policy_def, dict) else None
        if isinstance(choices, list) and workflow[policy_name] not in choices:
            findings.append(_finding(
                config_path,
                f"workflow.{policy_name}",
                "invalid-workflow-policy",
                f"value {workflow[policy_name]!r} not in allowed choices {choices}",
            ))

    overrides = workflow.get("gate_overrides")
    if overrides is not None:
        if not isinstance(overrides, dict):
            findings.append(_finding(
                config_path,
                "workflow.gate_overrides",
                "invalid-gate-override-value",
                "'workflow.gate_overrides' must be a JSON object",
            ))
        else:
            for gate_id, action in overrides.items():
                if gate_id not in gates:
                    findings.append(_finding(
                        config_path,
                        f"workflow.gate_overrides.{gate_id}",
                        "unknown-gate-override",
                        f"gate '{gate_id}' is not declared in the blueprint",
                    ))
                    continue
                if action not in VALID_OVERRIDE_VALUES:
                    findings.append(_finding(
                        config_path,
                        f"workflow.gate_overrides.{gate_id}",
                        "invalid-gate-override-value",
                        f"override value {action!r} must be one of {sorted(VALID_OVERRIDE_VALUES)}",
                    ))
                    continue
                if action == "disabled" and gates[gate_id].get("overridable") is False:
                    findings.append(_finding(
                        config_path,
                        f"workflow.gate_overrides.{gate_id}",
                        "non-overridable-gate-disabled",
                        f"gate '{gate_id}' has overridable: false and cannot be disabled",
                    ))
    return findings


def check_blueprint(
    root: Path,
    blueprint_path: Path | None = None,
    config_path: Path | None = None,
) -> list[dict[str, str]]:
    """Validate declarative workflows/blueprint.yaml graph, refs, and workflow config."""
    target = blueprint_path if blueprint_path is not None else (root / "workflows" / "blueprint.yaml")
    if not target.is_file():
        return [_finding(target, str(target.name), "missing-blueprint", f"blueprint file not found: {target}")]

    try:
        data = load_blueprint_yaml(target)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return [_finding(target, target.name, "invalid-blueprint-yaml", str(exc))]

    if not isinstance(data, dict):
        return [_finding(target, target.name, "invalid-blueprint-yaml", "blueprint root must be a YAML mapping")]

    findings: list[dict[str, str]] = []
    for req_key in ("schemaVersion", "name"):
        val = data.get(req_key)
        if not isinstance(val, str) or not val.strip():
            findings.append(_finding(target, req_key, "missing-blueprint-field", f"missing required field '{req_key}'"))

    raw_policies = data.get("policies")
    policies: dict[str, Any] = raw_policies if isinstance(raw_policies, dict) else {}
    if raw_policies is not None and not isinstance(raw_policies, dict):
        findings.append(_finding(target, "policies", "invalid-workflow-policy", "'policies' must be a mapping"))
    else:
        for p_name, p_def in policies.items():
            if not isinstance(p_def, dict):
                findings.append(_finding(target, f"policies.{p_name}", "invalid-workflow-policy", "policy must be a mapping"))
                continue
            choices = p_def.get("choices")
            default = p_def.get("default")
            if not isinstance(choices, list) or not choices:
                findings.append(_finding(target, f"policies.{p_name}.choices", "invalid-workflow-policy", "policy 'choices' must be a non-empty list"))
            elif default not in choices:
                findings.append(_finding(target, f"policies.{p_name}.default", "invalid-workflow-policy", f"default {default!r} must be listed in choices {choices}"))

    raw_stages = data.get("stages")
    if not isinstance(raw_stages, dict) or not raw_stages:
        findings.append(_finding(target, "stages", "missing-blueprint-field", "'stages' must be a non-empty mapping"))
        return findings

    stages: dict[str, Any] = {}
    for stage_name, stage_def in raw_stages.items():
        if stage_name in RESERVED_STAGE_NAMES:
            findings.append(_finding(target, stage_name, "reserved-stage-name", f"stage name '{stage_name}' is reserved"))
            continue
        stages[stage_name] = stage_def

    raw_start = data.get("start")
    start_targets: list[str] = []
    if not isinstance(raw_start, dict):
        findings.append(_finding(target, "start", "missing-blueprint-field", "missing required 'start' mapping"))
    else:
        start_targets, start_findings = _validate_transitions(
            target, "start", raw_start.get("to"), stages, allow_end=False
        )
        findings.extend(start_findings)

    adjacency: dict[str, list[str]] = {}
    reverse_adj: dict[str, set[str]] = {"end": set()}
    gates: dict[str, dict[str, Any]] = {}

    for stage_name, stage_def in stages.items():
        if not isinstance(stage_def, dict):
            findings.append(_finding(target, f"stages.{stage_name}", "invalid-stage", "stage definition must be a mapping"))
            adjacency[stage_name] = []
            continue

        worker_mode = stage_def.get("worker_mode")
        if worker_mode not in VALID_WORKER_MODES:
            findings.append(_finding(
                target,
                f"stages.{stage_name}.worker_mode",
                "invalid-worker-mode",
                f"worker_mode {worker_mode!r} must be one of {sorted(VALID_WORKER_MODES)}",
            ))

        prompt_ref = stage_def.get("prompt")
        if prompt_ref is not None:
            findings.extend(_check_repo_path(root, target, prompt_ref))

        for field in PATH_LIST_FIELDS:
            entries = stage_def.get(field)
            if entries is None:
                continue
            if not isinstance(entries, list):
                findings.append(_finding(target, f"stages.{stage_name}.{field}", "missing-blueprint-ref", f"'{field}' must be a list of paths"))
                continue
            for entry in entries:
                findings.extend(_check_repo_path(root, target, entry))

        stage_gates = stage_def.get("gates")
        if stage_gates is not None:
            if not isinstance(stage_gates, dict):
                findings.append(_finding(target, f"stages.{stage_name}.gates", "invalid-gate", "'gates' must be a mapping"))
            else:
                for gate_id, gate_def in stage_gates.items():
                    if gate_id in gates:
                        findings.append(_finding(
                            target,
                            f"stages.{stage_name}.gates.{gate_id}",
                            "duplicate-gate-id",
                            f"gate id '{gate_id}' is declared more than once",
                        ))
                        continue
                    if not isinstance(gate_def, dict):
                        findings.append(_finding(target, f"stages.{stage_name}.gates.{gate_id}", "invalid-gate", "gate definition must be a mapping"))
                        continue
                    kind = gate_def.get("kind")
                    if kind not in VALID_GATE_KINDS:
                        findings.append(_finding(
                            target,
                            f"stages.{stage_name}.gates.{gate_id}.kind",
                            "invalid-gate-kind",
                            f"gate kind {kind!r} must be one of {sorted(VALID_GATE_KINDS)}",
                        ))
                    overridable = gate_def.get("overridable")
                    if not isinstance(overridable, bool):
                        findings.append(_finding(
                            target,
                            f"stages.{stage_name}.gates.{gate_id}.overridable",
                            "invalid-gate-overridable",
                            "'overridable' must be a boolean",
                        ))
                    gates[gate_id] = gate_def

        targets, edge_findings = _validate_transitions(
            target, f"stages.{stage_name}", stage_def.get("to"), stages, allow_end=True
        )
        findings.extend(edge_findings)
        adjacency[stage_name] = targets
        for dst in targets:
            reverse_adj.setdefault(dst, set()).add(stage_name)

    # Forward reachability from start
    reachable: set[str] = set()
    queue: deque[str] = deque(start_targets)
    while queue:
        cur = queue.popleft()
        if cur in reachable or cur not in stages:
            continue
        reachable.add(cur)
        for nxt in adjacency.get(cur, []):
            if nxt in stages and nxt not in reachable:
                queue.append(nxt)

    for stage_name in stages:
        if stage_name not in reachable:
            findings.append(_finding(
                target,
                f"stages.{stage_name}",
                "unreachable-stage",
                f"stage '{stage_name}' is not reachable from 'start'",
            ))

    # Backward reachability to 'end'
    can_reach_end: set[str] = {"end"}
    rqueue: deque[str] = deque(["end"])
    while rqueue:
        cur = rqueue.popleft()
        for prev in reverse_adj.get(cur, set()):
            if prev not in can_reach_end:
                can_reach_end.add(prev)
                rqueue.append(prev)

    for stage_name in sorted(reachable):
        if stage_name not in can_reach_end:
            findings.append(_finding(
                target,
                f"stages.{stage_name}",
                "no-path-to-end",
                f"stage '{stage_name}' has no path to 'end'",
            ))

    if start_targets and not any(t in can_reach_end for t in start_targets):
        findings.append(_finding(
            target,
            "start.to",
            "no-path-to-end",
            "'end' is not reachable from 'start'",
        ))

    resolved_config: Path | None = None
    if config_path is not None:
        resolved_config = config_path
    elif (root / ".q-agent.json").is_file():
        resolved_config = root / ".q-agent.json"
    elif (root / "templates" / "q-agent.json").is_file():
        resolved_config = root / "templates" / "q-agent.json"

    if resolved_config is not None:
        findings.extend(_validate_workflow_config(root, resolved_config, policies, gates))

    return findings
