# Effective operator and proposer audit

22 September 2026. Uses code and training-side evidence from completed pilots;
final-test outcomes were not used to design the next edit language.

## Observed defects and bounded changes

1. `standard` and `read_first` expose the same ordered tool documentation because
   read_file already comes first. The finite-label pilot's C/D/E valid edits all
   selected that alias. Effective-v2 excludes it; legacy-v1 and frozen archives retain it.
2. Tool-argument diagnoses previously allowed tool ordering and recovery only.
   Ordering does not change action schemas. Effective-v2 permits model-generated
   system instructions and bounded recovery. This is a coverage hypothesis, not
   evidence that an instruction edit will correct the model's error.
3. The artifact-existence verifier can stop premature completion, but continuing
   to correct it requires recovery. The new verification mask admits that pairing.
4. Finite classifier decoding did not guarantee proposal compliance. The new
   staged proposer constrains the control plan before generation while retaining
   model-authored prompt text. It is not a hand-written candidate bank or a novel
   decoding algorithm. No example solution is automatically installed.

## Assigned versus activated policy

| Component | Observable activation | Limitation |
|---|---|---|
| Prompt | Initial model input changes | Different words need not change behavior |
| Tool order | Ordered documentation changes | Not a semantic tool-selection guarantee |
| Context | History length exceeds retained window | Inactive on short trajectories |
| Memory | Prior tool results injected | Can duplicate context and increase tokens |
| Verification | finish with required artifact | Checks presence, not correctness; external grader unchanged |
| Recovery | Tool/action error followed by continuation | Extra attempts may cost more or repeat failure |

Local activation events and raw model-message records cover these triggers in
scripted software tests. They are not a causal component-attribution experiment.
No claim is made that all remaining policies are pairwise behaviorally distinct
under every task or model. The intended main study still needs activation coverage.

## Search and evidence boundaries

- Every nonempty component subset under the declared mask/budget is available.
  All non-parent enum values are included; null in a plan requests a separate
  free-text prompt draft. Unknown diagnosis and explicit proposal abstention remain.
- The common evaluator, cost cap and promotion criteria are unchanged.
- Every completed stage is preserved verbatim with its request fingerprint,
  messages, tokens, seed and latency. Resume does not resample a completed stage.
- The independent auditor reconstructs the finite language, training evidence,
  assembled text and call attribution without executing archived runtime code.
- This is another small feasibility experiment; the main benchmark, repeated
  outcomes, statistical precision and complete interrupted-call accounting remain open.
