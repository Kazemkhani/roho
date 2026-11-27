# Development evaluator boundary and provenance audit

22 September 2026. Implemented and software-tested; not a main-study execution,
security certification or proof of empirical improvement.

## Problem addressed

The pilot controller evaluates everything in one Python process. Its proposer
messages deliberately use training failures only, but private development traces
still live beside controller state. Separately, the analysis prototype checked
pairing only among supplied rows: a task removed from every arm could escape that
check. Both are inadequate foundations for the intended main study.

## Implemented process interface

roho/evaluator_process.py starts an owned child through multiprocessing spawn.
The child loads and hash-checks an evaluator-owned bundle, constructs task/oracle
pairs privately, executes the virtual tool loop, grades outputs and writes full
task/model traces to a new owner-only directory (mode 0700).

The IPC format is JSON bytes, not untrusted pickle objects. Four commands exist:

| Command | Evaluator behavior | Optimizer-facing result |
|---|---|---|
| baseline | Evaluate H0 once on train/dev and fixed matched attempts | Training summary/failures, completed task tokens, development attempt count, audit hashes |
| evaluate | Evaluate a bounded harness on the same tasks and attempts | Same restricted shape; no development prompts, answers, grades or traces |
| judge | Apply the aggregate or task-retention predicate to stored paired batches | Eligibility, generic reason and private audit hash |
| close | Shut down the owned worker | Closed acknowledgement |

There is no dump, arbitrary-path, arbitrary-code, or final-test endpoint. Unknown
commands and extra fields are rejected. Public training evidence is whitelisted
and bounded. Raw exception messages are not forwarded, because they can contain
private text. Infrastructure failures abort rather than becoming valid outcomes.
Private traces are created exclusively and flushed before their hashes are returned.

Every batch is bound to the private input bundle, configuration, backend kind,
evaluator source dependencies and harness identity. Attempt seeds are fixed at
worker creation. The gate adapter pairs task id plus attempt id, preserving losses
on one attempt even if another attempt of the same task succeeds. The baseline
cannot be silently reselected by a repeated baseline request.

The interface accepts only software_fixture or development_rehearsal bundles.
The main scope is explicitly rejected. The existing experiment CLI still supports
only exploratory_pilot; the new process is not silently substituted into completed
experiments. The HF path requires a pinned model revision but has not been GPU-tested.

## Deadline and accounting behavior

The parent owns the exact worker handle. An RPC deadline terminates that worker,
waits for exit and escalates to killing that same owned process if necessary. It
records an interruption and never automatically restarts or converts a timed-out
request into a completed score. The fault tests exercise this on a delayed CPU
test double, not a hung CUDA kernel.

The completed-call ledger remains a lower bound after an interrupted in-flight
call. The service has a global evaluator token ceiling and batch ceiling, but
proposer computation is outside this component. It does not yet implement a full
search-budget reservation ledger or exact interrupted-GPU accounting. A completed
service request is not evidence of end-to-end latency/energy accounting.

## Threat model and limitations

- This prevents accidental development-data flow through the optimizer-facing
  interface. It is not a sandbox against a malicious same-user Python process,
  debugger, filesystem reader or host administrator. Owner-only permissions do
  not exclude other processes of that same user.
- Gate decisions, aggregate resource use and response timing reveal information.
  Development remains adaptively reused data, not unbiased final evidence.
- The controller must still enforce proposal masks, per-component diffs, proposal
  slots, arm assignment and promotion ordering. Evaluating a bounded harness is
  not equivalent to validating its origin or the whole search protocol.
- The immutable private oracle may be wrong. Its schema checks do not replace
  independent task/reference review or adversarial evaluator validation.
- Baseline reuse inside a rehearsal is not authorization for main-study caching.
  Outcome stability and prespecified repeat rules must be established first.
- Startup/model loading, full search accounting, protected main-test custody and
  GPU recovery behavior remain to be integrated and measured.

## Adversarial checks actually run

The spawned-process tests use explicit software fixtures, not a trained model:

1. Parent and evaluator process ids differ; output directory permissions are checked.
2. Development-task and oracle canaries are absent from every public reply while
   the private trace retains the development-task canary for audit.
3. Permitted public training evidence remains available.
4. Dump/test endpoints and extra request fields are rejected.
5. Duplicate baseline selection aborts instead of changing the reference batch.
6. Private exception text is neither returned nor stored verbatim in error receipts.
7. Deadline kills the exact worker, records unknown in-flight cost, and disables reuse.
8. Bundle hash mismatch aborts before output creation; existing directories are not overwritten.
9. Main scope is refused, and paired repeat losses remain distinguishable.

The separate provenance tests verify exact frozen coverage, identities, margins,
analysis-source binding, collection seals and synthetic CLI output labeling. All
113 local tests pass at this checkpoint. This is software evidence only; no new
model, main-test batch or empirical confidence interval was produced.

Reproduce:

```sh
python3 -m unittest discover -s tests -p test_evaluator_process.py -v
python3 -m unittest discover -s tests -p test_provenance.py -v
python3 -m unittest discover -s tests -q
```

Next integration work: a frozen development-rehearsal driver, proposer/evaluator
budget coordination, outcome-stability measurements, reviewed group structure,
protected test materialization and a collection writer that emits the provenance
contract. The paper is not ready to submit while those substantive requirements
and author/account prerequisites remain unresolved.
