# Paired proposer-configuration screen — prospective protocol

22 September 2026. Freeze before execution. Training-only feasibility, not the main
ROHO study, a development-gate comparison, a model-size causal effect or efficacy.

## Decision and design

The four preserved pilots yielded no eligible directed candidate. This screen
asks whether a different frozen proposer configuration can produce admissible,
training-useful edits while leaving the executing model and existing ROHO gates
unchanged. No development or final-test batch is generated or opened. No harness
is promoted. These training outcomes cannot establish generalization or safety.

Compare two configurations on identical H0 training traces and three scheduled
directed proposal slots each:

- Qwen/Qwen2.5-1.5B-Instruct, revision
  989aa7980e4cf806f80c7fef2b1adb7bc71aa306, float32.
- Qwen/Qwen2.5-7B-Instruct, revision
  a09a35458c702b33eeacc393d103063234e8bc28, bitsandbytes NF4, double quantization,
  float32 computation and non-quantized modules.

This changes size and quantization together. Report a proposer-configuration
comparison, not the isolated effect of parameter count or superiority of 7B.
The task executor remains the pinned 1.5B float32 model on CUDA device 0.
Load roles in separate sequential subprocesses, so their weights do not coexist.
No training, paid API, credentials, patient data or business repository is used.

## Fixed material and search

Ten training tasks from the original pilot generator, dataset seed 92517, two per
family. This is still a shared-template synthetic diagnostic. Seed 20260925;
task seed hash of [seed, task_id]; greedy task generation. Six steps, 192 output
tokens, context ceiling 8192, two history pairs, 120-second cooperative task
limit. A separate parent watchdog limits each phase to 1200 seconds.

Run H0 twice initially and once after reloading the task model. Compare task
success, termination, answer, token counts and generated text exactly, excluding
timings. If any differs, stop without judging candidates. This tests these
particular repeated runs, not general reproducibility. Stop if all baseline tasks
succeed or none succeed: that training set is not informative for this screen.

Both proposers receive the same first three H0 failures, with existing bounded
training_evidence serialization. Never show expected answers or evaluator code.
Use unchanged contract-v2 finite diagnosis, effective-v2 masks, staged-plan-v1
generation, three-component budget and per-component token-diff limits. Token
diffs are measured with the frozen task-model tokenizer for both configurations.
Classifier allowance 96, plan 384, optional prompt 192, explanation 192 tokens;
greedy diagnosis and temperature 0.7/top-p 0.9 proposal stages. Slot seeds are
20260925, 20260926 and 20260927 for both configurations. Unknown, abstention,
invalid outputs and duplicates consume their slot. No replacement or human repair.
All candidates start from H0; this is not an iterative optimizer.

Evaluate every distinct valid candidate within each configuration on the same ten
training tasks. Reevaluate matching candidates across configurations (no cached
outcomes). Retain all outcomes and activation traces, not only the best candidate.

## Prespecified interpretation

Report slot dispositions, raw diagnoses/plans/prompts/hypotheses, admissibility,
training success, H0 losses, tokens, wall time, activation and completed-call costs.
The descriptive training-usefulness predicate is: no lower training success,
mean training tokens <= 1.10 of H0, and either higher training success or >= 5%
training-token saving. This is **not** the existing ROHO common eligibility rule,
which also includes development costs, and not a gate or promotion decision.

The feasibility signal is at least one admissible, training-useful directed
candidate with an observed activation of a changed component. Report the signal
separately for both configurations. No confidence interval or significance claim
is appropriate for three adaptive proposal slots on ten training tasks. A signal
would justify designing a new disjoint development rehearsal, not scaling the
main study or reusing this set as protected evidence. A failure remains in the
record; do not loosen the predicate or resample the set to force success.

## Resources, interruption and integrity

One sequential global reservation ledger covers all model roles, preflights,
H0 repeats, diagnosis, proposals and candidate episodes: ceiling 250,000 tokens.
Before generation, fsync a reservation of known input tokens + maximum output.
After completion, fsync actual tokens and text/request identity. Failed or killed
in-flight calls keep the full reservation as a conservative budget charge; actual
usage is unknown. No automatic retry or resume is allowed. Completed-call time is
not total job latency, energy or money; record phase wall time separately.

Each phase performs a finite-logit forward check and a metered simple JSON
generation preflight. Preflight failure aborts, without changing precision or
sampling parameters. Record installed packages, GPU, model revisions, quantization,
memory footprint, source/config/protocol hashes and the six fixed slot identities.
No claim that hash consistency proves external authenticity or independent review.

Keep the existing Kaggle notebook private. Save prior versions. Use a new uniquely
named output directory and archive, retaining partial outputs on any error. Never
overwrite a completed pilot. Publish neither notebook nor result while auditing.

## Primary-source basis for the configuration

- Qwen model card: https://huggingface.co/Qwen/Qwen2.5-7B-Instruct
  (7.61B parameters; Apache-2.0; public revision resolved above).
- Transformers quantization documentation:
  https://huggingface.co/docs/transformers/en/quantization/bitsandbytes
  (NF4 and nested quantization, float32 compute default, supported GPU families).
- Existing runtime pins: transformers 4.57.6, huggingface-hub 0.36.0,
  safetensors 0.6.2; add accelerate 1.11.0 and bitsandbytes 0.48.2.
  Retain Kaggle's installed CUDA PyTorch and record its exact version.

Documentation motivates feasibility, not a measured memory guarantee or a
prediction that this configuration will generate better repairs. Compatibility,
memory and numerical checks must pass in the actual Kaggle environment.
