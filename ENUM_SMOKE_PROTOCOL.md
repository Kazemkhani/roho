# Finite-label decoder smoke — prospective protocol

Prepared 22 September 2026, after contract-v2 feasibility failed. New run, not a
relabeling or repair of its invalid records. See results/CONTRACT_SMOKE_FINDINGS.md.

## Question and bounded change

Can the same frozen 1.5B model generate enough evaluable directed edits when its
classifier uses a finite output language? This is engineering feasibility, not a
novel decoding algorithm or an experiment establishing gate superiority.

All classifier completions must be one canonical JSON object whose failure_class
is one of the same seven declared labels, including unknown. A token-prefix trie
restricts the decoder before generation; labels are selected by the model. There
is no synonym mapping, output repair, hand-selected label or retry on abstention.
Prompt text remains contract-v2. Proposer and task decoding remain unconstrained.

Implementation uses Transformers 4.57.6's documented prefix-token callback, checked
against its version-pinned source:
https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/generation/logits_process.py
This enforces finite-string membership; it cannot establish diagnosis accuracy.

## Fixed setup

- Config configs/kaggle-enum-smoke.json; Qwen2.5-1.5B-Instruct revision
  989aa7980e4cf806f80c7fef2b1adb7bc71aa306; float32; free Kaggle T4.
- New run seed 20260923 and dataset seed 92317 are identifiers, not execution dates.
- Five train, five development, ten test instances; same public pilot templates.
- A/B/C/D/E; one iteration; three slots per learned arm; 12 total.
- Six task steps, 192 task output tokens per turn, 8192 context, 120-second
  cooperative task timeout; classifier 96, proposer 768 max new tokens.
- Unchanged component masks/budgets, 10% cost cap, 5% train-saving criterion,
  aggregate/task gates, selection ordering and 250k per-arm token ceiling.
- At most 180 task episodes. Do not replace invalid, duplicate or abstained slots.

## Outcomes and stopping decision

Count every planned slot; report raw labels, abstentions, semantic diagnosis
limitations, invalid proposals, duplicates, distinct evaluable candidates,
development-gate entries, promotions, all task outcomes and all completed-call costs.
The same operational threshold applies: at least 6/12 distinct structurally valid
candidates within arm/iteration, at least one directed candidate reaches the actual
development predicate, and at least one H0 development success. Passing means only
that a larger feasibility pilot may proceed. Promotion is not required or forced.

Retain errors and no-improvement outcomes. Inspect training-only traces for further
design changes; never use this run's final test for tuning. Freeze all arms before
opening its test batch once. No causal before/after claim is permitted because fresh
fixtures and seeds differ. A matched decoder ablation is a separate future study.

## Preservation and validation

Archive exact source/config/protocol, environment/model revision, every diagnosis
and proposal, slot decisions, task records, metered calls, final hashes, and errors.
Completed decoder invariant failures are charged and logged, not silently repaired.
Interrupted in-flight computation remains a documented lower-bound limitation.
Unit tests exhaust the finite token language and verify that unknown remains a
real abstention. A passing software suite is not an empirical model result.
