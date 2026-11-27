# Candidate grouped benchmark — review contract

22 September 2026. Draft implementation, not independently reviewed, frozen,
clinically validated or used in a main experiment. The completed pilot evidence
and its five-template generator are unchanged.

## What now exists

There are 60 candidate mechanisms, 12 per family, each with fixture recipes,
explicit instructions and a separately implemented reference algorithm. Every
mechanism has a manually calculated known-answer test. The evaluator requires
finished execution, exact typed JSON, correct output paths, unchanged input bytes
and no unrequested files. It rejects duplicate JSON keys, nonfinite/floating
values, boolean/integer substitution, malformed output and oversized artifacts.

The filesystem family requires JSON artifacts; retrieval, calculation and table
tasks return JSON through finish. Multi-tool tasks write one or two artifacts.
Calculation tasks use integers or reduced exact fractions, avoiding unspecified
rounding tolerance. The invoice recipe specifies its integer-cent rounding rule.
These are generic synthetic workflows, not medical or investment advice.

The fixture generator never imports the reference solver and emits no expected
answers. The reference solver is separately written but by the same assistant;
this is not independent authorship, validation or peer review. Host-side oracles
must not be presented as model-generated improvements.

## Local checks and review packet

From the repository root:

```sh
python3 -m unittest discover -s tests -q
python3 scripts/audit_grouped_benchmark.py
```

The second command produces output/benchmark-review/manifest.json, CATALOGUE.md
and review_tasks.jsonl. They contain public review fixtures and expected answers.
They must never be relabeled as a protected main test. The current review uses
six variants per mechanism; a future main design may use four or six as specified
by its reviewed split. The generator refuses the test namespace.

The virtual-runtime adapter is exercised with scripted reference tool calls to
test plumbing only. The internal artifact-existence policy now checks every
required artifact, with single-artifact pilot behavior preserved. Final grading
remains independent of whether that internal policy is enabled.

## Adversarial findings already addressed

An initial draft had 11 groups with identical answers across six nominally varied
fixtures: eight table groups, budget selection, partition and schedule conflicts.
Input differences were sometimes irrelevant distractors. Before any model run,
the recipes were changed to vary relevant identifiers, quantities, ordering and
boundary membership. A three-seed test now rejects any group with only one answer
across its six review variants. This eliminates one shortcut, not all shortcuts.

The evaluator also distinguishes a broken evaluator-owned solution (an exception)
from a wrong agent output (a failure). A malformed oracle must not silently become
an agent failure. Multi-output verification tests catch a false completion that
writes only one of the required artifacts.

## Required independent structural review

An identifier is not proof of a distinct solution structure. Review at least:

- owner_join versus left_join: scalar and relation-valued lookups share a join core;
- parent_chain, alias_chain, inherited_property and route_cost: traversal is shared;
- key_overlay, version_state and nested_overlay: update/precedence operations overlap;
- prefix_filter, reverse_tags, filter_sort and field_projection: selection operations overlap;
- group_totals, pivot, conditional_stats and bundle_summary: aggregation cores overlap;
- argmax_ties, asof_event, latest_record and threshold_alerts: ordering/selection overlap;
- tier_charge, budget_pick and lot_allocation: sequential allocation may overlap.

For each pair, record whether differences constitute distinct intended solution
structures or only surface/complexity variants. Merge groups or impose shared
split constraints where warranted. If the resulting count is below 60, change
the prospective design honestly before a main freeze; do not manufacture labels
or claim independence to preserve a target number. The simple split_plan function
is only an allocation prototype and does not implement these unresolved overlap
constraints. It must not be treated as an approved main split.

Audit that fixtures do not plant only failures favorable to ROHO's operators.
Review malformed-reference cases, missing lookup semantics, ties, empty outputs,
source provenance requirements and whether current tools can solve each task
within realistic model/context/step limits. Software reference success does not
establish that a small LLM has an informative difficulty range.

## Keep the benchmark connected to the product

This candidate benchmark tests bounded tool-agent reliability. It is not a proxy
for business success by itself. Before a domain claim, choose one actual workflow
and record user intent, existing promises, unacceptable failures and a domain
acceptance set. Generic correctness checks can support that set but cannot replace
it. Keep discovery examples separate from protected release checks. If research
changes the product goal, obtain a versioned scope decision and freeze new
untouched acceptance cases; preserve results under the old scope.

For example, source-preserving extraction may motivate retrieval and projection
checks, and exact calculation/artifact contracts may motivate bookkeeping checks.
Neither establishes clinical safety, medical diagnosis quality, trading outcomes
or hedging performance. No real patient, customer or business repository data is
included in the current fixtures.

## Main-run blockers this work does not resolve

- Independent reviewer approval of mechanisms, grouping and task contracts.
- Evaluator-owned process isolation and protected final-test materialization.
- Integration with frozen main-run manifests, analysis and seed/repeat design.
- A proposal setup that produces eligible candidates for the intended gate contrast.
- Baseline stability, prospective precision and realistic end-to-end compute budget.
- In-flight accounting/watchdog limits, final manuscript approval and submission access.

Neither package creation nor a passing suite authorizes main-study or efficacy
claims. Review decisions should be recorded with reviewer identity and source
hashes before replacing this draft status.
