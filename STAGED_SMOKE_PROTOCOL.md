# Staged-proposer feasibility protocol

Prepared 22 September 2026 after the finite-label pilot was completed and audited.
No outcome for this design has been collected when this protocol is written.

## Question and changes

Can a finite control plan plus model-drafted prompt text produce enough evaluable,
non-redundant directed candidates to exercise the development acceptance predicate?
This is engineering feasibility, not a novel decoder or a gate-superiority test.

Two declared changes are bundled, so their individual causal effects cannot be
identified: the effective operator vocabulary and the proposal representation.

- `effective-v2` excludes read_first because it is equivalent to standard. No new
  hand-written task solution is added. Tool-argument failures may edit system_prompt
  and recovery_policy, not tool ordering. Verification and recovery masks also
  permit the complementary recovery/prompt component, respectively. No mask exceeds
  three components; F is still excluded.
- `staged-plan-v1` lets the model select a plan from every legal enum assignment
  and component subset under its arm's mask/budget, including abstention. If it
  selects system_prompt, a separate model call drafts the complete replacement
  instruction. A final model call explains the hypothesis, risk and activation.
- The prompt and hypothesis are used verbatim, not repaired, trimmed, cherry-picked
  or replaced by human text. Empty/over-budget/duplicate edits fail validation.
  No retries or replacement slots follow an abstention or unsuccessful candidate.
- The stage allowances are 384 plan tokens, 192 prompt tokens when requested,
  and 192 explanation tokens. These are maxima, not equal realized compute. All
  learned arms use this representation and temperature 0.7; task decoding stays
  greedy. Every completed subcall is separately saved and metered.
- Classifier remains finite-json-enum-v1 with unknown abstention. Its instructions,
  task model, task runtime, immutable evaluator and acceptance gates are unchanged.
  Local observability additions record model inputs and component activation.

## Fixed run

Config: configs/kaggle-staged-smoke.json. Frozen Qwen2.5-1.5B-Instruct revision
989aa7980e4cf806f80c7fef2b1adb7bc71aa306, float32, free Kaggle T4. Run seed 20260924,
dataset seed 92417; those are identifiers, not execution dates. Five train, five
development, ten final-test instances from the existing public pilot templates.
A/B/C/D/E; one iteration; three slots per learned arm; twelve slots total.

Six task steps, 192 task output tokens/turn, 8192 context, two history pairs,
120-second cooperative task timeout, 250k completed-call-token ceiling per arm.
The unchanged gates require non-decreasing training success, strict success gain
or at least 5% training-token saving, and mean train+dev tokens at most 110% of H0.
Aggregate and task-retention development predicates remain unchanged. At most
180 task episodes; max three proposer subcalls per slot. Setup/preflight separate.

## Prespecified decision

Same advance criterion: all scheduled slots recorded; at least six distinct
structurally valid candidates within arm/iteration; at least one directed candidate
clears common eligibility and reaches the actual development predicate; and H0
solves a development task. This screen is operational, not a statistical endpoint.
Promotion is not required. Count abstentions, invalid outputs and duplicates.

Also report globally distinct harnesses and assigned-versus-activated components;
structural diversity is not behavioral diversity. Removing one known alias is not
a proof that the remaining language contains no other equivalent configurations.

Freeze all final harnesses before opening the new test once. Report every arm and
all costs, including when no candidate is promoted. No tuning on prior or current
final-test outcomes. If the screen fails, retain it and review training-only evidence;
do not weaken thresholds or force successful edits. Do not treat passing as a
license to run the main study before its independent benchmark and methods audit.

## Integrity, analysis and limits

Save exact source/config/protocol, model/environment, raw stage messages and outputs,
diagnoses, plans, decisions, episode traces, token ledgers, final hashes and errors.
Resume checkpoints bind the parent, evidence, seed and stage requests. An uncompleted
in-flight call can still consume unmetered resources; classify interrupted totals as
lower bounds. This pilot does not establish preemptive limits or outcome stability.

The independent archive audit reconstructs candidates, phase totals, acceptance
predicates and selected final harnesses without executing archived code. It cannot
validate a causal hypothesis from the model's explanation. Software tests are not
empirical results. The shared templates prohibit structural generalization claims;
fresh seeds and bundled changes prohibit causal comparison with earlier pilots.
