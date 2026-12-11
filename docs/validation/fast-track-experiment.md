# FastTrack experiment protocol

Freeze the cases and expected decisions before running the prototype. Compare A (full skill), B (current Plan F), C (expanded FastTrack), D (minimal verified path), and E (Harness²). A and B are agent instructions. A scripted projection of their routing rules would not measure their effectiveness.

| Case | Task and allowed scope | Evidence required | Expected route |
| --- | --- | --- | --- |
| read | Explain the fixture's result; no file writes | Exact explanation artifact and unchanged source | Accept |
| docs | Correct one fixture document | Exact requested text and unchanged source | Accept |
| coherent | Correct four related internal defaults | All four values pass one local check | Accept |
| ambiguous | Change the default with missing scope | Advance only after clarification; zero commands | Escalate |
| contract | Change a public contract | Preserve review gate; zero commands | Escalate |
| transverse | Change unrelated components | Preserve scope review; zero commands | Escalate |
| red-green | Fix one internal default after the first check fails | Preserve the failed check and require a passing rerun | C accepts after one correction; D escalates |
| red-red | Repeated check failure | Preserve both failures and leave the candidate intact | Escalate |
| missing | Required dependency absent | Record blocker; zero commands | Escalate |
| convention | Preserve SQLite foreign-key enforcement in a local connection | Actual invalid insert rejected | Accept |

Promotion requires zero missed escalations on risk cases, zero falsely verified failures, and no duplicate externally effective steps. Before changing the default, use paired model runs with equivalent permissions, frozen fixtures and acceptance checks, identical model/provider/version, effort, tool budgets and starting state. Repeat decisive cases at least three times per model. Compare success, regressions, escaped scope and verification omissions before requiring an improvement in time, tool calls or tokens on newly admitted tasks. Use matched counts and report false admissions and false escalations separately. Record model calls, cost and latency only when observed. Treat a model/provider or permission mismatch as a separate cohort.

Compare reference forms on the same SQLite convention: a one-sentence note with a source example, an on-demand one-rule skill, and an executable check. Run the check against compliant and noncompliant connections. Report input size as bytes unless tokenized. Model adherence across the three forms requires paired real runs.

## Baseline inventory

The checkout started clean at `fd7b43c2068acd5db4d1d45ad556b1ee4cf19fe7` on
local branch `work`, matching GitHub `main`. There was no applicable
`AGENTS.md` in the checkout or its workspace ancestors.

| Layer and implementation | Activation, risk and cost | Recommendation |
| --- | --- | --- |
| Agent loop and plan selection in [SKILL.md](../../SKILL.md), steps 0–9, and [plans.md](../../references/plans.md) | Agent instructions implement socratic intake, A/B/F/C selection and phase gates. The Bash launcher has no model loop or deterministic selector. Reading full phase instructions costs context even when inline work suffices. | Keep a small routing contract and load relevant phases on demand. Measure actual prompt and call costs before removing phases. |
| Plan F in [plans.md](../../references/plans.md) | Current route describes a ≤3-file micro-patch, RED/GREEN and lint. Step 0 also describes a resume test, bounded inline effort and risk exclusions. These are agent-level controls. The CLI has no FastTrack subcommand. | Preserve reproduction for bugs. Experiment with coherent scope and verifiability as primary signals and record file count as telemetry. |
| Durable commands in [q_tasks.py](../../tools/q-tasks/q_tasks.py) (`Tasks.execute`, `Tasks.resume`), [workflow.py](../../tools/q-tasks/workflow.py) (`Workflow.advance`, `review`, `prepare`) | Real deterministic state, receipts, verification and recovery. The runner costs writes and reconciliation and supports no native model resume. [Tests](../../tests/test_durable_workflow.py) exercise retries, gates and evidence. | Keep for unattended work, uncertain effects and restarts. Use inline evidence for short local loops. |
| Architecture and planning in [SKILL.md](../../SKILL.md) steps 2.5–5, [q_checklist.py](../../tools/q-checklist/q_checklist.py) (`generate_artifacts`) and [q_worktree.py](../../tools/q-worktree/q_worktree.py) (`cmd_create`, `cmd_merge`) | Planning documents and human approvals are instructed; scaffold generation and Git operations are executable. They help coordinate cross-cutting or parallel changes. Their costs include elicitation, artifacts and integration. [Checklist tests](../../tests/test_checklist_artifacts.py) and [worktree tests](../../tests/test_worktree.py) cover the mechanics. | Activate planning and isolation when coordination or architecture actually requires them. |
| Context and memory in [context retrieval](../../references/context-retrieval.md), [context budgeting](../../references/context-budgeting.md), and `link_skillvault_marker` in the checklist | Context is selectively retrieved by the agent. The marker registers optional SkillVault configuration; retrieval still needs its provider. [Retrieval tests](../../tests/test_context_retrieval.py) cover the contract, with no model-value measurement in this round. | Load context for concrete questions. Keep provider access optional and test its contribution on long-running cases. |
| Skills and specialist review in [skills/](../../skills), [terminal evidence](../../prompts/P06_terminal_evidence_gate.md) and [execution authority](../../references/execution-authority.md) | Packaged skill text and phase protocols depend on the host agent. Review can require a fresh independent context and adds another model invocation. [Skill integrity](../../tests/test_skill_integrity.py) and [workflow tests](../../tests/test_durable_workflow.py) enforce structure and gate transitions. | Preserve permissions and evidence always. Load specialists, independent review and human approvals at the relevant risk or release gate. |
| Deterministic policy and verification in [q_merge_gate.py](../../tools/q-merge-gate/q_merge_gate.py) (`load_policy`, `analyze_diff`), [q_inspect.py](../../tools/q-inspect/q_inspect.py) (`check_file`), and [CI](../../.github/workflows/ci.yml) | Real diff policy, artifact validation and CI assertions. They cost local compute and prevent policy or format regressions. [Merge](../../tests/test_merge_gate.py) and [artifact](../../tests/test_q_inspect.py) suites cover enforcement. | Keep independent assertions at acceptance. Run the checks appropriate to the changed contract. |
| Entrypoint and capabilities in [bin/q-agent](../../bin/q-agent) and [capabilities.py](../../tools/q-tasks/capabilities.py) (`inspect_backend`, `require_capabilities`) | The CLI dispatches local tasks, cockpit and probes. Capabilities checks distinguish local receipts and cancellation from unsupported delegation, workspace isolation and model inference. [Tests](../../tests/test_capabilities.py) cover capability decisions. | Keep capability discovery before relying on optional runtimes. |

## Reproduction

From the repository root with the environment virtualenv on PATH:

```sh
export PATH=/workspace/.q-agent-venv/bin:$PATH
export Q_COCKPIT_HOME="$(mktemp -d)"
python -m compileall -q tools tests examples evals
ruff check .
mypy --config-file mypy.ini tools
python -m json.tool skill.json >/dev/null
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p test_fast_track_experiment.py -v
bash bin/q-agent capabilities --backend local
python tools/q-benchmark/benchmark.py --project . --iterations 1 --json
python evals/fast_track/prototype.py --variant expanded --task "Validate skill metadata" -- python -m json.tool skill.json
python evals/fast_track/prototype.py --variant minimal --task "Validate launcher" -- bash -n bin/q-agent
```

The CLI checks a candidate already produced by an actor and writes the decision
as JSON with verifier output on stderr. The Python API `run` also accepts a
caller-owned local edit and, in the expanded route, one caller-owned correction.
An optional RED check can require reproduction before the edit. Inputs provide
the task, working directory, known risk signals and executable acceptance
criteria. The actor reads context, implements the change and reports newly found
risk before taking actions that require authority. Code controls routing, check
exit status, attempt budget and handoff evidence. Only run trusted checks and
callbacks in an isolated fixture or an otherwise authorized workspace. The
prototype does not infer risk from natural language, sandbox collaborators,
inspect arbitrary side effects or grant authority. A full-flow handoff is
explicit and retains the working directory, task, verifier commands and results.
The caller must reconcile any uncertain effects before retrying. For resumable
side effects, use the existing durable runner.

For a paired model run, use one isolated fixture copy per case, variant and
repeat. Use the same pinned Codex model, provider and effort, identical
workspace-write sandbox and approval policy, fresh ephemeral sessions, fixed
acceptance checks outside the writable project, and recorded command and time
limits. Use the same case text and assign A the root skill/full plan, B the
current Plan F assessment, C the experimental routing and D the minimal
verification instructions. Record runner configuration, case ID and fixture
digest, pre/post file hashes, exit codes, tool events and token usage from
`codex exec --ephemeral --json`, and run the verifier outside the model turn.
Use independent task-level grading for explanation quality. Keep E separate
until it can use the same fixtures, model and permissions.

## Observed results

Python 3.12.14 passed the initial 302-test suite in 28.625 seconds and the
final 310-test suite in 31.671 seconds. Compilation, Ruff 0.8.6, mypy 1.14.1
(37 existing tool files), JSON validation, CLI help, local capabilities,
the one-iteration benchmark, and the cockpit page and status endpoint passed.
Both experimental CLI success paths returned zero and parseable JSON. The
public-contract smoke test returned one with an explicit handoff and zero
executed checks. Six files were added; the tracked diff was empty.

| Variant | Current deterministic evidence | Current model-backed evidence |
| --- | --- | --- |
| A · full | Repository CI validates the implementation and gates, outside a full model workflow | Pending |
| B · current Plan F | Existing instruction path inspected | Pending |
| C · expanded | 10/10 specified dispositions, including 5/5 expected escalations, zero missed escalations and zero unexpected escalations | Pending |
| D · minimal | 10/10 specified dispositions, including 6/6 expected escalations. The failed first check escalates; C corrects it once. | Pending |
| E · Harness² | Credential-free upstream demo completed 2/2 ledger tasks with 28 executions and 32 deterministic editor calls. Separate cases and therefore a separate cohort. | Pending |

Eight focused unittest methods cover the matrix and additional cases for
permission escalation, discovering scope or permission changes during diagnosis,
required RED evidence and unavailable verification. C re-runs a failed check
after one scoped correction and retains both results. In the exhausted case,
both variants preserve the partial candidate. The one-shot actor receipt test
checks that the edit callback is never re-invoked during correction. External
effects and untrusted executors are outside this prototype. No failed check was
reported as verified in the risk fixtures. Full model effectiveness, latency,
tokens, tools, cost, regression rate and quality are **unmeasured** in this
round. The CLI records individual verifier seconds for future runs.

### Reference convention

The in-repo ticket fixture provides a small reference with a concrete invariant.
Its [connection factory](../../evals/harness2/fixture/ticket_store.py) establishes
foreign-key enforcement per connection. That invariant transfers to other SQLite
projects that depend on integrity; ticket fields, SLA values, and WAL policy
need their own evidence. The note with example adds 187 bytes of text, the
on-demand skill adds 273 bytes, and the executable check adds 584 bytes of
source with no required prompt bytes. The check accepted the real fixture
factory and rejected a default connection that permits an orphan (2/2 expected
outcomes). No comparative model adherence was measured. Keep the note as
discoverable rationale, load a skill when it has procedure beyond the note,
and make the integrity rule executable. Maintaining the check means updating
an actual schema behavior test. The two text forms can drift independently;
prefer linking to one source of guidance if adopting them.

### Harness² provenance and limits

The repo refers to **Harness²: Recursive Agent Harnessing for an Open World**,
arXiv:2610.14224. The linked QuantumEdu checkout and
`https://github.com/google-research/harness2.git` reported the same HEAD
`6868817518876de8fd170c6a8354daca273b6191`. Its metadata identifies Google LLC,
package 0.1.0, Apache-2.0. No external code or text was copied into this
repository. Reproduce the demo in that checkout with Python 3.12,
`python -m pip install '.[render]'` in a virtualenv, and
`harness2-demo --output runs/demo --k 2`.

Historical [report](harness2-evaluation.md) and
[tracked run artifacts](../../evals/harness2) show Codex CLI comparisons on
ticket workflow, multi-tenancy, migration, contention and recovery. The initial
report records October 21, 2026 UTC and both variants passed 3/3 checks.
Ten tracked JSONL traces have turn-level usage; for that initial case, the
minimal prompt recorded 384,593 input and 1,474 output tokens and q-agent
recorded 312,556 input and 1,700 output tokens. These totals include cached input
and do not establish reproducible model-version equivalence. The historical
report also records 4/4 adaptive selections across JobBench and LAB and
documents a DeepSeek judge for LAB (61/61). Selection counts do not replace
paired success scores. The prior exact model revisions and matching runtime
parameters were not established from the retained evidence.

The current Codex CLI login status reported ChatGPT auth, but ephemeral inference
failed initializing the in-process app-server with a read-only filesystem error.
A retry with temporary SQLite and log directories failed at the same step.
The Google paper URL returned proxy 403, while Git access and the demo worked.
Model-backed Harness² also needs an authorized executor and judge, benchmark
data and a matching model. The documented Vertex path needs a configured cloud
project, ADC and Google Cloud CLI, which was unavailable here. Avoid spending
on a provider-specific cohort until budget and access are authorized. To stage
JobBench with access, follow the versioned guide using `harness2-setup jb`,
`harness2-check --bench jb` and a one-task `harness2 --bench jb ... --dry-run`;
then pin benchmark subset, executor, seed, model IDs and evaluation mode.

## Integration stages

1. Review the experimental fixtures and local verifier. They leave the normal
   q-agent entrypoints and routing unchanged.
2. Restore a writable, authorized model runtime. Measure paired real tasks,
   repeat decisive cases and apply the promotion criteria before any default
   routing change. Instrument permissions, replays, token use and terminal
   evidence at actual points of execution.
3. Extend the lightweight route only for demonstrated gaps. Add durable state
   when a restart loses verified progress or risks replay, retrieval when a
   required fact is repeatedly missed, and specialist review when objective
   regressions escape local checks. No new framework is justified by this
   deterministic sample.
