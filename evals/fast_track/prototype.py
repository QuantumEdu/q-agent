"""Experimental local routing and verification. Run trusted commands only."""

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import Callable


@dataclass(frozen=True)
class Signals:
    ambiguous: bool = False
    unbounded: bool = False
    irreversible: bool = False
    permission_needed: bool = False
    dependency_missing: bool = False
    public_contract: bool = False
    sensitive_state: bool = False


def blockers(signals: Signals) -> list[str]:
    return [name for name, present in vars(signals).items() if present]


@dataclass(frozen=True)
class Check:
    argv: tuple[str, ...]
    expected: int = 0


def verify(check: Check, root: Path, timeout: float) -> dict:
    started = monotonic()
    try:
        result = subprocess.run(
            check.argv, cwd=root, timeout=timeout, check=False,
            stdout=sys.stderr, stderr=sys.stderr,
        )
        status = result.returncode
        error = None if status >= 0 else "signal"
    except (OSError, subprocess.TimeoutExpired) as exc:
        status = None
        error = type(exc).__name__
    return {
        "argv": check.argv, "expected": check.expected, "exit_code": status,
        "error": error, "passed": error is None and status == check.expected,
        "seconds": monotonic() - started,
    }


def run(
    task: str,
    root: Path,
    checks: tuple[Check, ...],
    signals: Signals,
    *,
    variant: str,
    diagnose: Callable[[], Signals] | None = None,
    red: Check | None = None,
    apply: Callable[[], Signals] | None = None,
    timeout: float = 15,
) -> dict:
    """Inspect the current candidate and optionally allow one local correction.

    Actor callbacks are caller-owned. They may edit only the local fixture and
    must return new risk signals before taking any action that needs approval.
    The handoff keeps the same workspace and never launches the full flow.
    """
    if variant not in {"expanded", "minimal"}:
        raise ValueError("unknown experimental variant")
    evidence: list[dict] = []
    reasons = blockers(signals)
    if not task.strip():
        reasons.append("missing_task")
    if not checks or any(check.expected != 0 or not check.argv for check in checks):
        reasons.append("missing_positive_verification")
    if red is not None and (not red.argv or red.expected != 1 or apply is None):
        reasons.append("invalid_reproduction_protocol")

    if not reasons and red is not None:
        evidence.append(verify(red, root, timeout))
        if not evidence[-1]["passed"]:
            reasons.append("reproduction_not_observed")
    if not reasons and apply is not None:
        reasons.extend(blockers(apply()))

    if not reasons:
        for attempt in range(2 if variant == "expanded" and diagnose is not None else 1):
            batch = [verify(check, root, timeout) for check in checks]
            evidence.extend(batch)
            if all(item["passed"] for item in batch):
                break
            failures = [item for item in batch if not item["passed"]]
            if any(item["error"] is not None for item in failures):
                reasons.append("verification_unavailable")
                break
            if attempt or variant == "minimal" or diagnose is None:
                reasons.append("verification_budget_exhausted")
                break
            reasons.extend(blockers(diagnose()))
            if reasons:
                break

    return {
        "task": task, "workspace": str(root.resolve()), "variant": variant,
        "route": "full" if reasons else variant, "verified": not reasons,
        "reasons": reasons, "checks": evidence,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=("expanded", "minimal"), required=True)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--task", required=True)
    parser.add_argument("--signal", choices=tuple(vars(Signals())), action="append", default=[])
    parser.add_argument("verify", nargs=argparse.REMAINDER, help="One trusted check, after --")
    args = parser.parse_args()
    argv = args.verify[1:] if args.verify[:1] == ["--"] else args.verify
    checks = (Check(tuple(argv)),) if argv else ()
    signals = Signals(**dict.fromkeys(args.signal, True))
    result = run(args.task, args.project, checks, signals, variant=args.variant)
    print(json.dumps(result))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
