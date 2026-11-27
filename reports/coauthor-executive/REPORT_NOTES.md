# Co-author briefing — evidence and delivery notes

## Current handoff — software-readiness refresh, 22 September 2026

The user requested a complete researcher-facing executive HTML. Retained the
technical audience specification and explicit offline HTML delivery. This update
preserves every empirical dataset, chart, card, table and existing block order.
Eight dependent status blocks were revised and three added: benchmark review,
evaluator boundary and analysis integrity. There are now 49 canonical blocks.
All roles in the technical specification remain covered by the earlier structure.

Rechecked all four immutable pilot archives and reconstructed 340 episode grades;
113 local tests pass. No new model inference was run. The 60-mechanism/360-fixture
benchmark is a review draft, not independent groups or empirical observations.
The evaluator and provenance features are software prototypes, not main-study
readiness, GPU validation or security certification. Existing chart contracts and
all empirical values are unchanged. New readiness sections use prose because
counting software features as performance charts would confuse evidence levels.

The original 71-test snapshot is preserved in artifact-before-readiness.json.
readiness-audit.json records the fresh checks, exact changed blocks and source
hashes. No new literature search, email, external publication or repository push
was performed. Rebuild this latest version directly from the preserved snapshot:

```sh
node reports/coauthor-executive/update_readiness.mjs
node reports/coauthor-readout/deliver_briefing.mjs /path/to/data-analytics-plugin
```

The standard report:deliver command was attempted and reproduced the known
top-bar horizontal-overflow defect. The existing scoped build-local correction
uses the canonical renderer and unmodified verifier; see delivery-receipt.json.
Do not run an older update script after this refresh: it describes an earlier
checkpoint. The report is shareable research progress, not an efficacy result.

## Current refresh — four pilots and working manuscript, 22 September 2026

This refresh supersedes the status statements in the historical notes below.
Audience: research co-author. Single delivery mode: self-contained HTML, explicitly
requested by the user. Technical report specification, with an executive opening.
Decision: what the completed evidence supports and what must be resolved before
the intended comparative study and final paper. No new experiment is launched.

Controlling evidence: the four immutable result ZIPs. The update script calls the
existing independent controller audits and separately implemented regrader, checks
archive hashes and identical final-arm outcomes, and reruns the local software
suite. Four archive audits and 340 episode-grade reconstructions pass; 71 tests
pass. Repeated episodes are not independent tasks. Independent code checks are
not independent human review or proof of trace authenticity.

Latest pilot: 12 slots, eight abstentions, four valid arm-scoped candidates, two
globally distinct configurations, zero development-gate entries and zero promotions.
All final arms retained H0 and scored 6/10 with 599.1 mean task tokens. Seven-page
working manuscript and clean source-build receipt inspected; source archive hash
verified. No main-study, safety, medical, hedging-performance or submission claim.

Structure: title → executive summary → definitions → latest findings and visual
evidence → preserved historical results and executed model/design → limitations →
implementation → method/theory → bounded literature audit → planned main study →
working manuscript status → evolving product alignment → next steps → co-author
questions → requested reproducibility details. Definitions precede numerical
findings. This maps every role in the technical report specification.

All 37 previous block IDs and all historical datasets are preserved. The pilot
inventory is extended by one row; dependent status language is updated. New total:
46 canonical blocks, three native charts, eight tables, five historical metrics.
The preserved artifact-before-staged.json supports an idempotent rebuild.

Chart contracts:

- Staged progression: zero-based stage bars, counts 12/4/0/0; four meaningful
  stages, one series, no redundant legend. Slot validity is not behavioral diversity.
- Finite-label progression: preserved 12/6/0/0 bars in a clearly historical section.
  Same family is appropriate to the same diagnostic question on a separate cohort.
- Original search costs: preserved arm-level token comparison, distinct question.
- No cross-pilot success curve: seeds, fixtures and controller variants differ.
  The inventory and candidate/arm tables support exact audit lookup, not inference.

Native datasets are checked against executed SQLite presentation queries. Their
source details preserve both exact queries and original archive provenance.
No personal contact identifiers, credentials, raw patient records or model weights
are included. Repository visibility has not been rechecked in this refresh; the
report explicitly distinguishes the last recorded audit from current verification.

Current rebuild from repository root:

```sh
node reports/coauthor-executive/update_staged.mjs
node reports/coauthor-readout/deliver_briefing.mjs /path/to/data-analytics-plugin
```

The official report:deliver command is attempted first. The existing build-local
scrollbar correction is available if the packaged runtime reproduces its known
overflow; it does not change evidence, charts or verification rules. See the
latest delivery-receipt.json for the actual result. No email, repository push or
public publication is part of this handoff.

## Latest refresh — completed follow-ups, 22 September 2026

This section supersedes the historical preparation notes below. The final HTML
now covers all three completed pilots, with the latest finite-label result first.
The user requested a researcher-facing executive HTML; the technical report
specification is retained with an answer-first executive opening.

Evidence checks rerun: original ZIP independent audit PASS; contract-v2 and enum
independent audits PASS; 52 local software tests PASS. Latest archive: 175,370 bytes,
SHA-256 `e04f3f32c40784eb6e5e6b219281f9815e7a1afda78e3202d975fe15db6ffd80`.
Its 42-test frozen GPU source is distinguished from subsequent local changes.
Private Kaggle Version #3 saved successfully, no rerun; completed GPU session off.

Structure: summary → definitions → latest findings/visual evidence → historical
findings and executed methods → limitations → current implementation → method and
theory → literature → main-study plan → product alignment → next steps → co-author
questions → requested reproducibility detail. This maps all technical-spec roles;
definitions precede evidence to avoid ambiguous denominators. A new theory section
is analytical, not empirical. No complete manuscript/PDF/submission is claimed.

Preservation: every original block ID and every old snapshot dataset is retained.
Necessary dependent updates correct the summary, dates, limitations, next steps,
software status and submission status; old evidence blocks are explicitly dated.
Canonical artifact: 37 blocks, 2 charts, 6 tables and 5 historical metric cards.

Chart contracts:

- New candidate-stage bar: scheduled 12, valid 6, development predicate entries 0,
  promotions 0. Zero baseline; four meaningful stages; one neutral/blue root with
  direct stage labels, no redundant legend. A slot count is not behavioral diversity.
- Preserved historical cost bar: four arms, one comparable token measure. This is
  a separate cohort and separate question, hence the repeated bar family is useful.
- No cross-pilot success trend: fixtures, seeds and controller variants differ.
  Inventory is an exact lookup table, not a causal comparison.

All new numerical tables/charts are independently checked against executed SQLite
presentation queries. Exact SQL is embedded in canonical source metadata and reads
derived audit JSON, not hidden live services. The original experiment computation
remains the frozen Python runtime; the SQL is explicitly a presentation transform.

Related work: four primary abstracts rechecked. Agent Reach/Exa surfaced HarnessLens;
its primary abstract, Sections 4.3/6.1 and Limitations were inspected. The report
identifies direct gate-ablation overlap and marks the proposed contribution as an
inference requiring review. No new-paper code audit or reproduction is implied.

The standard package verifier again found the upstream sticky-header horizontal
overflow. The existing narrowly scoped, build-local CSS correction is reused with
the canonical renderer and unmodified verifier. Inspect delivery-receipt.json for
the final outcome; no second chart runtime or installed-plugin modification exists.

Current reproducible rebuild, from repository root:

```sh
python3 scripts/audit_contract_smoke.py results/roho-contract-smoke-results.zip --out results/contract-smoke-audit.json
python3 scripts/audit_contract_smoke.py results/roho-enum-smoke-results.zip --profile enum --expected-source-sha 93a174bc377727e34c36f3a5c8527e463364bcc273ff41626121e41d977b5bb4 --out results/enum-smoke-audit.json
node reports/coauthor-executive/update_followups.mjs
node reports/coauthor-readout/deliver_briefing.mjs /path/to/data-analytics-plugin
```

The preserved artifact-before-followups.json is the full starting report, making
the refresh idempotent. Do not run the old refresh script after this new refresh.
Confidence: ready to share as a caveated research-progress briefing, not efficacy
evidence. No email, public upload or repository push was performed.

## Historical preparation notes (prior to the follow-up results)

Audience: research co-author; delivery: a single self-contained HTML report.
Decision: whether the evidence supports scale-up, and what must be resolved first.
Report date: 22 September 2026, Asia/Dubai. The runtime timestamp is UTC.

## Reading path and required structure

Technical specification used, with an executive-style opening for rapid scanning.
Title → executive research summary → definitions → visual evidence and diagnostic
tables → executed design/model → limitations → implementation update → method and
literature position → main-study readiness → product alignment → next experiment →
co-author questions → requested reproducibility detail.

Definitions move before the quantitative evidence to make denominators explicit.
The brief preserves all original sections, four tables, the chart and five metrics.
The snapshot datasets are unchanged from the original reviewed readout; new text
separates completed GPU evidence from software tests and prospective designs.

## Evidence audit

- Canonical experiment: `results/roho-smoke-results.zip`, 34,514 bytes.
- SHA-256: `4d0eafcb592394c8e61868537de1eb7b13de0ffb311f6e2582757e9b1f81efbd`.
- `unzip -t` passed every archive member.
- `python3 reports/coauthor-readout/verify_evidence.py` independently reconciles
  all arm outcomes, task-token totals, proposal payloads and ledger aggregates.
- 30 episodes, 84 completed calls, 20,830 completed-call tokens,
  80.412235729 model-call seconds; 3/5 success per arm, zero accepted edits.
- `python3 -m unittest discover -s tests -v`: 32 tests passed during this briefing.
  These are software checks, not a fresh GPU experiment.
- Executed the existing SQLite snapshot reconstruction again. Its 80.4124-second
  sum differs slightly from the raw ledger because its component rows are rounded;
  both display as 80.4. Raw ledger precision is authoritative.
- The old normalized diagnosis `unknown` cannot establish that the classifier
  intentionally abstained, because its raw response was not separately preserved.
- Source-state documents reviewed: PROTOCOL.md, ARCHITECTURE.md,
  IMPLEMENTATION_STATUS.md, CONTRACT_SMOKE_PROTOCOL.md, roho/prompts.py,
  SUBMISSION_STATUS.md, results/README.md and RESEARCH_AUDIT_2026_09_22.md.
- No manuscript `.tex`, bibliography `.bib` or compiled paper `.pdf` was found.

## Literature scope

Primary arXiv abstracts checked for Self-Harness v3 (2606.09498), HarnessFix v2
(2606.06324), HarnessBank v2 (2607.13683) and Rethinking the Evaluation of Harness
Evolution v2 (2607.12227). All are linked adjacent to the corresponding claims.
Agent Reach's Jina route returned a 403; direct web access to arXiv succeeded.
This is a bounded positioning check, not a full novelty or replication audit.

## Visual contract

The single bar chart compares recorded search tokens for four arms, with a zero
baseline and no time-trend implication. Exact outcomes belong in tables because
the critical point is that all final harness hashes are equal. No fabricated
learning curve, statistical interval, medical evidence or business outcome is
shown. The old raw data remain unchanged. No p-value or effectiveness claim is
appropriate for this feasibility run.

## Portable packaging and QA

Canonical input: `artifact.json`. Generated output: `ROHO_Research_Briefing.html`.
The packaged Data Analytics renderer supplies all charts, tables, sources, system
appearance handling and semantic print/no-script fallback. No CDN, analytics,
server or sibling file is required to read the delivered HTML.

The standard delivery command exposed an upstream `100vw` sticky-header defect:
an 8-pixel horizontal overflow when a vertical scrollbar takes viewport space.
`../coauthor-readout/deliver_briefing.mjs` applies a narrow, report-build-local CSS
fix to that same packaged runtime and fallback. It does not modify installed
plugin files, replace the chart runtime, or weaken the verifier.

`delivery-receipt.json` records the unmodified verifier's final outcome. The
successful run checks exact canonical payload preservation, content counts,
1440px/390px viewports, the source dialog/keyboard-menu interaction and absence of
external requests or browser errors. Light/dark chart SVGs are extracted by the
packaged renderer. No broader Safari/Firefox or print certification is claimed.

## Rebuild

From the repository root:

```sh
python3 reports/coauthor-readout/verify_evidence.py
node reports/coauthor-readout/refresh_briefing.mjs
node reports/coauthor-readout/deliver_briefing.mjs /path/to/data-analytics-plugin
```

The HTML is a private local handoff artifact. It was not uploaded, published,
emailed, or submitted to arXiv. Repository visibility is not changed by this work.
Overall assessment: ready to share as a caveated research-progress briefing,
not as a report of demonstrated optimization effectiveness.
