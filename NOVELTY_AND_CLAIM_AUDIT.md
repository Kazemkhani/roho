# Contribution and closest-mechanism audit

22 September 2026. This is a bounded research audit, not a proof of novelty or a
claim that the compared systems were reproduced. Local results are exploratory.

## Claims we must not make

- First self-improving harness, first failure-directed edits, first regression
  testing, first edit budget, or first budget-aware gate comparison.
- Regression-free deployment, medical safety, or company performance established
  by a synthetic pilot in which every final harness stayed at H0.
- Compute superiority over test-time scaling based only on a fixed H0 baseline.
- “Independent templates” established merely by different numeric seeds or IDs.

## Closest overlap

| Work | Mechanism already present | Consequence for ROHO |
|---|---|---|
| [Self-Harness v3](https://arxiv.org/abs/2606.09498v3) | Failure mining, minimal proposals, regression validation | These cannot be the standalone novelty claim |
| [HarnessFix v2](https://arxiv.org/abs/2606.06324v2) | Trace-grounded diagnosis, scoped repair, regression-aware validation | Diagnosis-to-component mapping alone is insufficient |
| [HarnessBank v2](https://arxiv.org/abs/2607.13683v2) | Candidate bank and gated screening | Multi-objective search rhetoric is not differentiation |
| [Rethinking Evaluation v2](https://arxiv.org/abs/2607.12227v2) | Matched-feedback/search comparisons and held-out evaluation | Account for optimization compute and untouched structures |
| [HarnessLens v1](https://arxiv.org/html/2608.27311) | Behavior-aware verification and metric-only gate ablation | Direct overlap with broad gate-comparison framing |

The abstracts were checked in the prior briefing refresh. Rethinking's methods and
one pinned configuration were inspected earlier; no full reproduction is claimed.

## HarnessLens implementation check

Using Agent Reach's GitHub CLI route, inspected the public tree and relevant source
at commit `369a5c8c7856902bed25024c293db61779b2c9f0`. Its
[review validator](https://github.com/jhxu5214/HarnessLens/blob/369a5c8c7856902bed25024c293db61779b2c9f0/harnesslens/evolution/main_agent.py)
requires evidence to agree with analyzer-provided recovery/preservation sets,
rejects acceptance when attributed regressions exist, and requires attributed
positive evidence. A configured promotion metric additionally requires paired
infrastructure-valid improvement. The
[controller](https://github.com/jhxu5214/HarnessLens/blob/369a5c8c7856902bed25024c293db61779b2c9f0/harnesslens/evolution/controller.py)
contains a separate confirmation path. This is a bounded source reading, not
validation of all executions or an audit of model-based attribution accuracy.

The concrete comparison worth investigating is therefore **raw task-outcome
retention versus aggregate acceptance under a deliberately small local-model
budget**, not invention of regression-aware harness evolution. Unlike analyzer
attribution, ROHO's task gate uses the immutable evaluator's paired binary losses.
That difference is inspectable, but it is not automatically a sufficient research
contribution. An eventual paper can be a controlled empirical replication/extension
with clear limits rather than an invented-method priority claim.

## Requirements for a defensible empirical paper

1. The proposal pipeline must produce candidates that actually reach both gate
   mechanisms. Otherwise the intended comparison has not been exercised.
2. Verify effective operator activation; assigned configuration changes alone are
   not treatment implementation. Retain no-change outcomes and compute costs.
3. Separate reusable-harness effects from additional search; either add a fair
   task-time scaling comparison or explicitly withhold overall efficiency superiority.
4. Evaluate untouched, independently reviewed solution structures; quantify paired
   uncertainty at the group level and preserve all prespecified search seeds.
5. Define the claim before main-test outcomes and distinguish outcome retention
   from semantic safety. The elementary retention lemmas are explanatory, not novel.
6. Have the co-authors review novelty, benchmark validity and scope before final
   manuscript approval. A small model or a lower budget alone does not prove novelty.
