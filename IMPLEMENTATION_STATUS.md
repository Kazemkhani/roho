# What release 0.1 actually implements

This is an executable **exploratory pilot**, not a finished research study or faithful implementation of every proposed main-protocol feature.

Implemented: frozen Qwen Transformers adapter; mock software-test adapter; five virtual-tool task families; six configurable policies; diagnosis/proposal calls; enforced JSON diffs; component limits; aggregate/task-level gates; task-time token caps; metered proposal costs; per-arm token ceilings; episode checkpoints; source/config/model revision tracking; separate final-test opening; descriptive report; Kaggle walkthrough.

Important deviations from the prospective main protocol:

- The small public generator shares template structure across splits. Different fixture values/seeds do not constitute held-out template generalization. It is for feasibility only. A separate 60-mechanism candidate benchmark now exists under benchmark/, with separately implemented references and strict grading. It is not independently authored/reviewed, main-frozen, or an approved set of 60 independent solution structures; see benchmark/REVIEW.md.
- Default runs use one optimization seed and one greedy task attempt. Outcome stability and power are not established. No confidence intervals or statistical superiority claims are produced.
- The runtime has a virtual-tool boundary, not a separate OS sandbox. Models never receive host tools or evaluator objects, and their output is not executed as Python. A malicious Python contributor/host process remains outside this threat model.
- Candidate patches change bounded text/configuration, not arbitrary harness source. This is a smaller search space than full harness engineering.
- Diagnosis is a single label in v0.1. Its masks allow at most three components, so F's nominal six-component ceiling adds no search space beyond D in this pilot. Do **not** run/report D-versus-F as an edit-budget experiment until multi-diagnosis union masks are implemented and frozen. Default configs exclude F.
- The 120-second task timeout is checked between turns and after generation; it is not a preemptive GPU watchdog. A running model call can overshoot. Crashes abort the run; they are not silently reclassified as successes.
- Input/output tokens count completed calls. An interrupted in-flight GPU call may have consumed resources without a completed ledger row. Resuming that task charges its new calls; completed episode caches remain usable. Record session interruptions and do not use interrupted pilot costs as exact main-study measurements.
- Actual Qwen/CUDA execution was validated on a free Kaggle Tesla T4 runtime on 20 September 2026. The first float16 attempt produced non-finite sampling scores and corrupted output; it was excluded. The committed adapter uses float32 and the notebook performs a generation-integrity preflight. The corrected smoke run is recorded under `results/`.

The small model is a low-resource starting point, not an assertion that it can reliably optimize harnesses. In the corrected smoke run it solved 3/5 final tasks but all three learned-arm proposals were rejected because the model used a forbidden nested schema; no harness changed. This result is preserved. Do not replace those proposals with hand-written repairs and call them model-generated improvement.

Before a main paper: audit evaluator/task difficulty; implement independent template groups, paired repeats, activation logging, the full main trace contract, preemptive limits, complete interrupted-call accounting and frozen statistical analysis. Pin all environment packages after the first verified Kaggle run. The model revision is resolved to a commit automatically and reused on resume, but Kaggle's base image still needs to be recorded/pinned where supported.

No software/data license has been chosen for public reuse. GitHub reports the repository
PUBLIC as checked on 22 September 2026, contrary to the original private preference.
The experiment notebook and dataset remain private. Unpublished local changes have
not been pushed. Authors should resolve visibility and licensing before distribution;
model weights retain their upstream terms.

## Follow-up as of 22 September

The contract-v2 smoke completed and passed an independent archive/ledger/gate audit.
It yielded three valid unguided candidates and nine invalid directed diagnoses
(`tool_error`, outside the taxonomy). No edit was promoted; all arms scored 6/10 on
the fresh final test. The prospective feasibility threshold failed. Full evidence is
in results/roho-contract-smoke-results.zip and results/CONTRACT_SMOKE_FINDINGS.md.

A finite-label classifier decoder was GPU-tested under ENUM_SMOKE_PROTOCOL.md.
All nine diagnoses were legal, six candidate slots were structurally valid, but
none reached the development acceptance predicate. All final arms retained H0 and
solved 4/10; feasibility failed. The valid directed edits were the read_first alias.
See results/ENUM_SMOKE_FINDINGS.md. Syntax compliance is not diagnosis correctness.

The prospective STAGED_SMOKE_PROTOCOL.md now specifies effective-v2 operators and
staged-plan-v1: model-selected finite plans, optional verbatim model-drafted prompt
text, and model-written hypotheses. Abstention is preserved; no failed proposal
is repaired or replaced. All subcalls are checkpointed and charged. Original
source archives, raw outputs, gates and test batches remain unchanged. This new
design has now completed on Kaggle: eight abstentions and four valid candidate
slots, all rejected for training regression. Zero directed gate entries or
promotions; feasibility failed. All final arms retained H0 and solved 6/10.
See results/STAGED_SMOKE_FINDINGS.md. It bundles representation and operator
changes, so it is not a causal ablation of either one. Private Version #4 is saved
and the GPU is off. New independent regrading checks pass across all 340 pilot
episodes; the local suite now has 71 tests versus the frozen staged source's 64.

## Grouped benchmark development — subsequent local work

The candidate benchmark implements 12 mechanisms per family, 60 manual known-answer
examples, strict typed-JSON/state grading, a reference solver separate from fixture
generation and a virtual-runner adapter. The adapter exposes public task inputs,
not oracle objects, to model messages, but is not evaluator-owned process isolation.
Internal artifact verification now checks every required output file, retaining
the existing pilot's single-file behavior. Immutable archived pilot sources remain
unchanged. Main experiment configuration still accepts only exploratory_pilot.

The current local suite passes 91 tests. The review audit validates 360 public
review instances and 1,080 negative-output checks; no LLM ran and no main-test
instance was generated. Initial constant-answer shortcuts in 11 draft groups were
detected and repaired before model evaluation. Distinct answers and group IDs do
not establish semantic diversity, independence or appropriate model difficulty.

Review output: output/benchmark-review/. Before a main freeze, independently audit
cross-group mechanism overlap, possible group merges, evaluator correctness,
product relevance and protected evaluation. The 60-group target remains a proposed
design, not an empirical or independently reviewed accomplishment.

## Evaluator-process and provenance checkpoint

Subsequent local work adds an evaluator-owned child process for development
rehearsals. Its restricted JSON interface returns training evidence and opaque
gate receipts, not development traces or private answers. It binds task attempts,
source and harness identities, stores owner-only audit artifacts, refuses main
scope and stops its owned worker on an RPC deadline without automatic restart.
This is not a sandbox against the same-user host or verified GPU watchdog behavior.
Completed-call accounting remains incomplete after an in-flight interruption.

The analysis CLI now requires frozen-design coverage/identity checks and a retained
collection seal. Missing whole tasks, changed outcomes and post-freeze settings
are rejected. These are consistency checks, not experiment-authenticity proofs.
See EVALUATOR_BOUNDARY.md and ANALYSIS_READINESS.md. The current suite passes 113
tests, including real spawned-process software tests and synthetic provenance
attacks. No new empirical run or main-study final test occurred in this checkpoint.
# 22 September 2026 — paired proposer screen completed

The separate training-only screen is now executed and audited, not merely planned.
See results/PROPOSER_SCREEN_FINDINGS.md for the complete negative result. Pinned
1.5B float32 and 7B NF4/float32 proposers generated five valid prompt edits and one
abstention across six slots; all edits reduced training success relative to H0's
6/10. Neither met the prespecified screen. No development/test opening or promotion.

125 frozen software tests passed locally, in a clean source extraction and on
Kaggle. The archive audit reconstructs 80 episode grades and reconciles 198 completed
generation calls / 56,901 tokens. Six temporary artifact-corruption attacks are
rejected. Four additional forward-only checks remain outside the generation ledger
(144 input tokens), an explicitly reported accounting limitation. Source and prior
pilot results are preserved. Private Quick Save Version 5 succeeded; GPU stopped.

Next scientific question: whether an explicit reusable-agent intent/preservation
contract prevents the observed task-specific prompt replacement. This is a
hypothesis, not a proven cause or a reason to hand-repair candidates. Do not start
main-scale gate claims while eligible directed candidate generation, independent
benchmark review and the remaining main-run integration are unresolved.
