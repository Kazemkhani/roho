# Research audit — 22 September 2026

## Closest-work and negative-evidence check

The narrow empirical contrast remains aggregate versus individual-task retention under
matched search ceilings. Do not claim invention of targeted edits, regression checking,
or multi-objective harness selection. Prior Self-Harness, HarnessFix and HarnessBank
already overlap with those components.

Newly surfaced relevant source:
[Wang et al., Rethinking the Evaluation of Harness Evolution for Agents, arXiv:2607.12227v2](https://arxiv.org/abs/2607.12227v2).
The primary abstract was checked; v1 methods were also opened. The authors compare
harness evolution with task-level search and test-time scaling under comparable budgets,
and find limited generalization in their evaluated setting. It strengthens two design
requirements: account for search compute and assess untouched tasks. It does not prove
that ROHO will fail or generalize. Full v2 methods and baseline code still need auditing.

Sources re-opened: [Self-Harness v3](https://arxiv.org/html/2606.09498v3),
[HarnessFix v2](https://arxiv.org/html/2606.06324v2),
[HarnessBank v2](https://arxiv.org/html/2607.13683v2).

Searches: Exa via Agent Reach/mcporter for harness regression optimization; web searches
for task-level regression, budget/safety overlap, and official arXiv requirements.
Search discovery is not proof of novelty. Social sources are not used for technical claims.

## Adversarial implementation audit

1. Confirmed unknown diagnoses previously produced an empty edit mask but still paid
   for a proposal call. Fixed by explicit abstention with raw output/status preservation.
2. Invalid labels could be conflated with genuine abstention. Fixed with separate
   invalid_json, invalid_keys, invalid_label, abstained and valid statuses.
3. Added tests for extra controller fields, forbidden nested schema, invalid types,
   enum escape attempts and candidate boundary violations.
4. Preserved the 20 September run: no post-hoc repairs or fabricated promotions.
5. Prompt-v2 is an explicit schema instruction, **not** constrained decoding. Do not
   describe its outputs as schema-guaranteed.
6. Full main-study blockers listed in IMPLEMENTATION_STATUS.md remain open. Passing
   these software tests does not establish model performance or empirical safety.

## Submission requirements check

Official [submission guidance](https://info.arxiv.org/help/submit/index.html) and
[endorsement guidance](https://info.arxiv.org/help/endorsement.html) were accessed.
The submission-agreement URL returned an access error through the web tool; verify the
actual linked agreement before accepting it. Do not infer endorsement from affiliation.
No account credentials, endorsement or completed submission are established in this audit.

## Rethinking evaluation — methods/code cross-check

Read v2 Sections 3–5 and Appendix A on 22 September. Its evolution baseline uses
AHE without external harness retrieval. Comparisons share an initial harness and
a five-round/rollout budget; this is not evidence of equal realized token consumption.
The generalization experiment separates 45 training, 10 validation and 34 test tasks.
Its reported weak transfer is setting-specific, not an impossibility result for ROHO.
The paper distinguishes oracle-selected pass@k from single-output performance.

Checked the public code at commit `62df2b9624ff32ca61b8accce7fb4a0fd8cbc8a8`:
[GPT-5.4 training configuration](https://github.com/rethinking-harness-evolution/code/blob/62df2b9624ff32ca61b8accce7fb4a0fd8cbc8a8/configs/experiments/exp-simple-code-gpt54-w-train.yaml)
lists the training tasks, one rollout per task, five iterations and disabled exploration.
This is a bounded configuration audit, not a reproduction or a full controller audit.

Implications for our design: retain paired gate contrasts, separately report input,
output and optimization costs, test reusable harnesses on untouched structural groups,
and distinguish optimization benefit from extra task-time attempts. If the paper makes
an overall compute-efficiency superiority claim, a prespecified task-time scaling
baseline with comparable feedback is needed; the fixed H0 arm alone cannot establish it.

## Activation and effective-search-space audit

`roho/tools.py` declares read_file first. `episode()` starts from that insertion
order, while read_first only stably sorts read_file to the front. Consequently,
standard and read_first expose identical tool documentation/order in this release.
They can have different harness hashes without a different effective agent policy.
This does not invalidate the recorded structural candidate count, but it prevents
interpreting that count as behavioral diversity or a tool-policy treatment effect.
The current live finite-label smoke is left unchanged.

Before main freeze: remove/canonicalize this equivalent option or specify a genuinely
different, documented policy; verify the resulting observable input/control flow;
record assigned versus activated components separately. Other conditional policies
also need activation events: preserve_first only matters after truncation, memory
after a tool result, recovery after an error, and artifact verification at completion.
Do not equate a component diff with causal contribution or deployment safety.

## Finite-label change and limited validation

Contract-v2's raw unsupported label is retained, not synonym-mapped. A new,
prospectively configured token-prefix decoder permits exactly the seven canonical
classifier JSON strings, including unknown. The model selects among those strings;
classification correctness remains unverified. Proposal generation and gates are
unchanged. Exhaustive software-language checks and abstention tests pass, and an
invariant failure after a completed call is metered before aborting.

Pinned implementation reference:
[Transformers 4.57.6 prefix-constrained processor](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/generation/logits_process.py).
This is use of an established decoding mechanism, not a new research contribution.

## Co-author briefing refresh: direct gate-ablation overlap

Agent Reach / Exa surfaced [HarnessLens, Xu et al., arXiv:2608.27311v1](https://arxiv.org/html/2608.27311).
Primary abstract, Section 4.3, Section 6.1 and Limitations were read. It already
uses behavior-relevant verification and includes a metric-only gate ablation.
Its budget units do not normalize tokens, latency or monetary cost. This is a
material novelty risk for a broad gate-comparison claim. Code was not audited or
reproduced in this refresh. The co-author briefing labels the proposed distinction
as an inference requiring further review, not established novelty.
