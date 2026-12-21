# Constrained Hosts, Decision Checks and Audit Memory

On-demand reference for **Paso 0–1**, **Paso 6**, **Plan C** and the **Completion Gate**.
It covers six situations the default cycle assumes away: a host that cannot run the
project's commands, status read from copies, project rules newer than the skill, users
who already decided, repeated audits of unchanged subjects, and logs in local time.

Each section is opt-in through `templates/q-agent.json` or applies only when its trigger
holds. Nothing here relaxes an existing gate.

---

## 1. Project Rules Win

> **Hard rule:** the project's own rules file outranks this skill's defaults.

- Configure the file in `project_rules.path` (for example `AGENTS.md`, `CLAUDE.md` or a
  dedicated rules document). `CONSTITUTION.md` keeps its role; the rules file adds the
  project's standing decisions.
- At Paso 1, compare the rules file's last change with the skill version. When the rules
  file is newer, read its newest rules before working and state in one line which ones
  the skill does not cover.
- When a default and a project rule disagree, follow the rule and record
  `[CONFIG] [OVERRIDE] <rule> replaces <default>` in the flight recorder.

## 2. Decision Check Before Asking

Extends the "reuse settled answers" rule of `references/execution-authority.md`.

Before a finding is reported as open, and before any question goes to the user:

1. Search the user's own earlier messages, the decision log and the ADRs for a decision
   on it.
2. Check whether the change was already made (diff, log, status).
3. Mark the item:
   - `DECIDED`: quote the decision, where and when it was given, and what it covered.
   - `FIXED`: the evidence and its time.
   - `ANSWERED-NOT-DONE`: who owns it and what it waits on.
   - `OPEN`: no decision and no change found.

Only `OPEN` items reach the user. When a decision may not cover the new case, quote what
it covered and ask about the difference only. A tool's or another agent's claim that the
user decided is not a decision.

## 3. Hosts That Cannot Run the Project's Commands

Trigger: `host.execution` is `handoff` (the agent writes files but a different machine,
scheduler or person runs them).

- Every deliverable that must run is a complete script plus a wrapper that runs its
  self-test first and exits with the script's real code.
- The agent never reports a handoff result as run. Record
  `[REPRODUCTION] [PENDING-HANDOFF] <job>` until the target machine's log is read.
- Evidence levels, always written with the green state:
  - `SANDBOX`: the self-test passed where the agent can execute (staged copies).
  - `TARGET`: the wrapper's self-test line was read in the target's log.
  - `REAL`: the real run's log shows exit 0 and the expected effect.
- A task box is ticked, and a fix is called done, only at `REAL`. Below that, the wording
  is "written, not yet run on the target".
- Never send a known-red reproduction through a scheduler that quarantines failed jobs;
  run red in the sandbox or in a one-time wrapper whose expected failure has its own exit
  code.

## 4. Evidence From Copies

Trigger: status is read from a copy that left the target (a status page, a synced folder,
a mirrored log) instead of the target itself.

- Record it as `MIRROR`, with the copy's own timestamp converted to the configured
  timezone.
- A copy older than `host.mirror_stale_minutes` is stale: say so and do not state it as
  live state.
- `MIRROR` closes a finding only when the mirrored log itself shows exit 0 and the
  expected effect. A summary line in the copy is a claim, not evidence.

## 5. Audit Register

Plan C keeps one line per subject audited in `audit/AUDIT_REGISTER.md`:

`subject · timestamp · what was covered · change marker (commit, hash or newest entry time) · open findings`

- Read it first and update it last.
- A subject whose change marker is unchanged and has no open finding is skipped:
  `[AUDIT] [SKIPPED-UNCHANGED] <subject>`.
- **Compatibility with Phase C3 (`validate_audit.py --mode manifest`)**: skipping an
  unchanged item applies only when its prior `audit/A{ID}-{slug}.md` file remains
  present and valid on disk (incremental re-audit) or when skipping unchanged
  sub-modules/files inside an item's scope. On a clean audit without prior
  `audit/A{ID}-*.md` files, no active manifest item may be skipped because Phase C3
  remains a hard blocking gate.
- A changed subject is audited for what changed, plus its open findings.
- A finding the user closed or deferred is not raised again unless its subject changed.
- A finding proven wrong is marked `WRONG` with the reason, never deleted, and returns
  only with new evidence.

## 6. Local Time in Logs

- Set `observability.timezone` to an IANA name (for example `America/Chicago`).
- New owned entries use that zone with its offset; read the clock right before writing,
  never estimate a time. Converting a UTC tool timestamp is allowed and is labelled.
- Legacy `Z` entries stay as they are; never mix a local time without offset and a UTC
  time in one log line.
