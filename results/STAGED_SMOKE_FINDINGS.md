# Staged-proposer pilot: independently audited findings

22 September 2026. Exploratory, one iteration, Qwen2.5-1.5B-Instruct float32/T4.
This is not the main study or evidence of regression-safe improvement.

The prespecified feasibility screen **failed**. All twelve slots were recorded;
eight abstained and four yielded valid candidates (two globally unique hashes).
Every evaluated candidate reduced training success. None reached the actual
development acceptance predicate or was promoted. H0 solved 3/5 training and
3/5 development tasks, so the screen did have nonzero baseline successes.

| Arm | Slot 2 change | Train | Dev | Lost dev successes | Decision |
|---|---|---:|---:|---:|---|
| B | calculate_first + artifact_exists | 1/5 | 1/5 | 2/3 | training_regression |
| C | generated replacement prompt | 2/5 | 2/5 | 1/3 | training_regression |
| D | same generated prompt | 2/5 | 2/5 | 1/3 | training_regression |
| E | same generated prompt | 2/5 | 2/5 | 1/3 | training_regression |

Slots 0 and 1 in every learned arm abstained. Nine classifications selected
tool_argument. Final A/B/C/D/E retained H0 and solved 6/10 at 599.1 mean task
tokens. Zero losses among six H0 successes do not demonstrate safe mutation.
Fresh seeds and bundled changes prohibit causal comparisons with earlier pilots.

## Observed mechanisms

The directed replacement was exactly: “Write the sum of values from numbers.json
into total.txt.” This task-specific directive is not a general tool-argument
repair. It was used verbatim in all three directed arms. Their model-generated
hypothesis mentioned a particular output integer; that hypothesis is not injected
into task execution and is not evidence of a correct mechanism. B's explanation
incorrectly described creating a tool; its edit changed ordering and checking.

B's tool-order edit changed order in all ten candidate train/dev episodes; its
artifact check executed once. Each directed prompt appeared in the initial model
input of all ten corresponding episodes. These are observed activations, unlike
the earlier read_first alias. B's two joint changes are not separate causal tests.

Interpretation: the representation permits effective changes, but observed edits
still fail common eligibility. Do not weaken gates, remove abstention, hand-repair
prompts or reinterpret this as successful optimization. Review training evidence
and proposer capability before another prospectively frozen design.

## Accounting and integrity

- Archive: 266,055 bytes; SHA-256
  `7180e605f1fa75101a2aa126964f90eb9e50705ea06cd164aba984c084b197ab`.
- Source SHA-256:
  `4fa65c7194c7ef65987ea6cca87c095b3d3a351b099f5be02c71026669cd3c87`.
- Freeze hash:
  `3687434ef59b1a75c99915e596a739bb39130891836fc2f31ce7fa2830067316`.
- 100 task episodes, 271 completed calls, 69,185 tokens, 261.262 recorded generation
  seconds. Separate preflight: one call, 41 tokens, 1.240 seconds.
- Shared baseline: 6,017 tokens; final testing: 5,991 per arm.
- Search: B 5,256; C/D/E 9,319 each. Abstentions and rejected work count.
- Proposal phases: 12 plan, 3 prompt and 4 hypothesis calls; no replacement slots.
- Stage/decision/ledger audit: PASS, `staged-smoke-audit.json`.
- Independent fixture/output grade reconstruction: all 100 episodes pass, including
  per-episode token sums. It shares the public task specification; it is not
  independent benchmark design or full tool replay. All four pilot archives pass
  the regrading check, totaling 340 episodes.
- Frozen source: 64 tests. Newer local regrading additions: 71 tests, not part of
  the already frozen GPU source.
- Private Quick Save Version #4 successful, without rerun. GPU session verified
  off after local archive verification (Session stopped).

```sh
python3 scripts/audit_contract_smoke.py results/roho-staged-smoke-results.zip \
  --profile staged \
  --expected-source-sha 4fa65c7194c7ef65987ea6cca87c095b3d3a351b099f5be02c71026669cd3c87
python3 scripts/regrade_pilot.py results/roho-staged-smoke-results.zip
```
