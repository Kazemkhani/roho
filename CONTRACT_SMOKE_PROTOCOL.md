# Contract repair smoke — frozen before GPU execution

Prepared 22 September 2026. This is a prospective feasibility check, not the main study.

## Why this run exists

The 20 September run had three invalid proposals and no changed harness. An unknown
diagnosis had an empty edit mask but still invoked the proposer. The updated controller
abstains on that condition and preserves raw classifier output. Contract-v2 prompts
define labels and direct-key edits explicitly. These are engineering hypotheses;
their effects on the real model have not yet been measured.

## Fixed setup

- Config: `configs/kaggle-contract-smoke.json`.
- Model: Qwen2.5-1.5B-Instruct at revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, float32, one free Kaggle GPU.
- Seed 20260922; new dataset seed 92217; five train, five development, ten test tasks.
- Arms A/B/C/D/E; one iteration; three candidate slots per learned arm (12 total).
- Task limits unchanged: six steps, 192 new tokens, 8192-token context, 120 seconds
  cooperatively checked; search ceiling 250,000 tokens per arm.
- At most 180 task episodes: 10 shared baseline + 12 × 10 candidate + 5 × 10 test.
- No mutation is hand repaired, no invalid slot is replaced, and no gate is relaxed.
- Classifier output and invalid/abstention status are stored before proposal generation.
- Same-template pilot: fresh fixture values do not establish template generalization.

## Outcomes and operational decisions

Report all 12 scheduled slots: valid diagnoses, abstentions, invalid diagnoses,
schema/mask-valid distinct candidates, gate decisions, promotions, and consumed tokens.
Report final-test outcomes once, after all arms are frozen, whether or not any edit passes.

Proceed to a larger feasibility pilot only if at least six of twelve slots yield
distinct structurally valid candidates within their iteration and at least one directed
candidate reaches the development gate; baseline development must have at least one
success. These are provisional engineering screening targets, not statistical endpoints.
Promotion is not required and must never be forced. If the threshold fails, diagnose
training-only records and freeze a revised smoke with a fresh dataset seed.

The previous opened test cases are excluded from this run. Do not interpret the change
in success between the two smoke studies as a causal prompt comparison: data, slot count,
arm set, classifier handling and prompts all differ. A causal prompt ablation requires
a separately frozen matched design.

## Evidence preservation

Preserve complete outputs, model-call ledger, source archive SHA-256, runtime metadata,
freeze hashes, every proposal and all diagnoses. Archive the complete run even when no
edit passes. Interrupted costs remain lower bounds when in-flight calls are unmetered.
