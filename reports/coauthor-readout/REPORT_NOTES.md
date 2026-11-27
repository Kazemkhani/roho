# ROHO co-author readout — build notes

## Audience and reading path

- Primary audience: research co-author with methods expertise.
- Primary decision: whether the corrected smoke result supports scaling the ROHO experiment.
- Reading path: technical verdict → research question → cost and arm outcomes → failure diagnosis → task evidence → executed design → limitations → next experiment → reproducibility.

## Source inventory

- `results/roho-smoke-results.zip`: canonical numerical evidence and traces.
- `results/README.md`: audited interpretation and integrity summary.
- `PROTOCOL.md`: prospective research question, contrasts and metric definitions.
- `ARCHITECTURE.md`: system boundary and candidate contract.
- `RESEARCH_LOG.md`: execution chronology and excluded fp16 incident.

No external or web source is used in this report. The report does not treat the smoke results as main-study evidence.

## Chart contract

### Optimization search tokens by experimental arm

- Analytical question: how much diagnosis-and-proposal computation did each arm consume before final testing?
- Intended takeaway: C, D and E each incurred 918 completed-call tokens while A incurred zero; no learned arm produced an admissible edit.
- Required fields: arm code, arm label, search tokens, accepted mutations, test success.
- Chart type: vertical bar; four categorical arms and one quantitative measure.
- Sorting: experimental-arm order A, C, D, E as stored in the reviewed snapshot.
- Palette policy: single-series default blue; no category color encoding or legend.
- Label policy: explicit axis titles and exact values in the accessible data view/tooltips.
- Source: `results/roho-smoke-results.zip` (`state.json`, `test_summary.json`, `model_calls.jsonl`).

## Validation stance

- Every displayed number is reconciled to the corrected ZIP.
- The 0/3 lost-success result is explicitly marked as non-evidence for mutation safety because the harness did not change.
- Model-call seconds are labeled as model-call time, not end-to-end notebook latency.
- The prior fp16 run is excluded and described only as a diagnostic incident.
- The next-run thresholds in the report are recommendations to preregister, not retrospective scientific endpoints.
- Canonical artifact validation and structural HTML verification passed: 25 blocks, one native chart, five metric cards and four native tables.
- Full browser verification was not certified because the packaged reader's sticky top bar produced an 8-pixel horizontal offset in macOS headless Chromium. The interactive content and chart rendered without console, page or network errors during diagnosis; the limitation concerns the verifier's viewport criterion.
