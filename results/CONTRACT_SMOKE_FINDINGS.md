# Contract-v2 smoke: completed, feasibility threshold not met

22 September 2026; real Qwen2.5-1.5B-Instruct on free Kaggle Tesla T4, float32.
This is an exploratory engineering pilot, not the main comparison or efficacy evidence.

## Immutable evidence

- Archive `roho-contract-smoke-results.zip`, 139,571 bytes.
- SHA-256 `6b5b45b09735ea57b39b5351350ff25807ba533ad6c302adb2bb73f7fa433a3b`.
- Source SHA-256 `ba32136cc39d63ac98cd98d451d07324af55ee79ab0240c158c0d63244f0eae4`.
- Frozen config: dataset seed 92217; run seed 20260922; 5/5/10 train/dev/test;
  A/B/C/D/E; one iteration, three slots per learned arm. All 12 slots recorded.
- `python3 scripts/audit_contract_smoke.py results/roho-contract-smoke-results.zip
  --out results/contract-smoke-audit.json` passes independent reconciliation.

## Observations

Baseline train success was 2/5, development 3/5. All five final arms retained H0 and
solved 6/10 test tasks using 599.6 mean task tokens. Zero final losses reflect an
unchanged harness, not demonstrated mutation safety. Final test is now opened;
do not use its outcomes for subsequent tuning.

| Slots | Outcome | Interpretation |
|---|---|---|
| B:0:0 | Valid; cost cap failed | 4/5 train successes, but mean train+dev tokens 821.2 exceeded the 659.78 cap. |
| B:0:1 | Valid; cost cap failed | 4/5 train successes, mean tokens 678.2 also exceeded the unchanged cap. |
| B:0:2 | Valid; development gate failed | Train success stayed 2/5 and tokens fell; development success fell to 1/5, losing 2 of 3 parent successes. |
| All nine C/D/E slots | Invalid classifier label | Every raw response was `{"failure_class":"tool_error"}`; that label is outside the frozen taxonomy. No proposer was invoked. |

Three distinct candidates were evaluated, none promoted; zero directed candidates
reached the development gate. The prespecified threshold (at least 6/12 distinct
valid candidates and one directed gate entry, with a solved baseline dev case) fails.
The run shows that classifier serialization/label compliance still blocks the
intended C–D comparison. It does not show that task-level gating is ineffective.

All classifier calls use the same training evidence, parent and greedy decoder;
the repeated label is not nine independent observations of classifier reliability.
No invalid slot was replaced or repaired. The two successful training edits were
not promoted by relaxing the resource bound. Their outcomes are retained.

## Cost and scope

90 episodes, 240 completed calls, 62,672 input-plus-output tokens and 239.2123
generation seconds. Separate generation preflight: one call, 41 tokens, 1.4020
seconds. Setup, model loading and idle GPU allocation are not included in model-call
time. Optimization costs: baseline 5,998 tokens, B 20,997, C/D/E 1,899 each;
final testing 5,996 tokens per arm. Ledger totals reconcile with saved episodes,
diagnoses and proposals. No interrupted call is reported for this run.

Comparison with the 20 September pilot is not a causal prompt ablation: prompts,
handling, data, slot count and arms changed. Shared templates prohibit an
out-of-template generalization claim.

## Next design decision

Do not launch the main study yet. The raw error is a closed-set classification
contract violation, not evidence requiring a larger task model. Evaluate a separately
frozen finite-label decoder, including the `unknown` abstention option, on fresh
pilot fixtures. This is a controller/decoding change, not a hand repair or novelty
claim. Keep unconstrained proposal generation, task model, evaluator, gates and
resource limits unchanged. A legal label is not a correct causal diagnosis; inspect
training-only evidence and report that distinction explicitly.
