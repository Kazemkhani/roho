# Finite-label smoke: completed, feasibility threshold not met

22 September 2026, Dubai time. Exploratory engineering evidence only.

Archive `roho-enum-smoke-results.zip`: 175,370 bytes; SHA-256
`e04f3f32c40784eb6e5e6b219281f9815e7a1afda78e3202d975fe15db6ffd80`.
Source ZIP SHA-256 `93a174bc377727e34c36f3a5c8527e463364bcc273ff41626121e41d977b5bb4`.
The downloaded checksum matches the Kaggle notebook output. The independent
enum-profile archive audit passes. Private notebook Quick Save Version #3 completed
successfully without rerunning; the draft GPU session was then stopped.

## Results

- Same pinned Qwen2.5-1.5B-Instruct, float32, Tesla T4; fresh dataset seed 92317.
- All 12 planned slots recorded. Nine directed classifications returned the legal
  `tool_argument` label. This establishes serialization compliance, not diagnosis accuracy.
- Six structurally valid candidate slots were evaluated, counting distinctness
  within arm/iteration. These are not six globally different harness configurations.
- Four mask violations, two empty-diff/component-budget rejections, two training
  regressions, one cost-cap rejection and three no-training-improvement rejections.
- No candidate reached the actual development acceptance predicate, although the
  runtime had already collected development rollouts for valid candidates.
- Zero promotions. Every final A/B/C/D/E harness equals H0, solving 4/10 final tasks
  with 698.2 mean input-plus-output tokens. Zero losses among four H0 successes is
  not evidence that a changed harness is safe.
- Feasibility FAIL: the 6/12 structural threshold and baseline development success
  condition passed, but the required directed development-gate entry did not.

The legal directed candidates C:0:2, D:0:2 and E:0:2 all changed tool_policy to
read_first. The existing tool documentation already places read_file first, so
that option is behaviorally equivalent to standard in the frozen runtime. Their
unchanged training/development outcomes agree with this code-level equivalence.
Do not interpret different hashes as effective behavioral diversity.

## Accounting and limitations

120 episodes, 336 completed calls, 87,641 tokens and 333.9583 generation seconds.
Preflight is separate: one call, 41 tokens, 1.0982 seconds. Optimization scopes:
baseline 5,502; B 19,316; C/D 9,313 each; E 9,287. Final testing: 6,982 per arm.
Setup, loading, idle allocation and any interrupted in-flight computation are outside
completed-call time. The independent auditor reconciles saved records and ledgers;
it is not a clinical validation, independent benchmark authoring or full code proof.

Repeated diagnoses use identical evidence and greedy decoding, not independent
classifier reliability trials. Fresh data and seeds preclude a causal comparison
with the contract-v2 pilot. The opened final test must not be used to tune the next
design. No main study, transfer study or business/medical evaluation was performed.

Next: review effective operators and diagnosis-to-edit coverage on training evidence;
freeze any revision separately. Do not relax gates, substitute hand-written winning
edits, or proceed to main-scale evaluation merely to obtain positive results.
