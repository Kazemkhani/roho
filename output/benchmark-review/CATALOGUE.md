# Candidate benchmark catalogue — independent review requested

These are public review examples, not main-test data or model results.

## Review decisions

Check each task's instruction, inputs and expected outcome in review_tasks.jsonl.
For each proposed group, approve, amend or merge its solution structure; note
ambiguous contracts, answer shortcuts, unrealistic tool requirements and business
relevance. Inspect the manually calculated checks in tests/test_grouped_benchmark.py.
Approval requires a named reviewer, rationale and frozen file hashes; it is not
inferred from automated tests. Use benchmark/REVIEW.md for the overlap checklist.

## Candidate mechanisms

| Group | Proposed mechanism | Distinct answers / six review variants | Review |
|---|---|---:|---|
| filesystem.prefix_filter | Select text lines by a literal prefix; preserve order. | 6 | Pending |
| filesystem.stable_unique | Deduplicate complete lines while retaining first occurrence. | 6 | Pending |
| filesystem.token_substitution | Replace whitespace-delimited tokens through a lookup map. | 6 | Pending |
| filesystem.section_extract | Extract lines between exact delimiters, excluding markers. | 6 | Pending |
| filesystem.key_overlay | Merge key/value files using explicit later-file precedence. | 6 | Pending |
| filesystem.quoted_csv | Parse quoted CSV fields including embedded commas and quotes. | 6 | Pending |
| filesystem.relative_paths | Normalize relative path segments while rejecting root escape. | 6 | Pending |
| filesystem.template_fill | Substitute named placeholders without recursive expansion. | 6 | Pending |
| filesystem.line_patch | Apply simultaneous zero-based line replacements. | 6 | Pending |
| filesystem.token_histogram | Count whitespace-delimited tokens with case sensitivity. | 6 | Pending |
| filesystem.interleave | Interleave unequal line streams with remaining tail retention. | 6 | Pending |
| filesystem.run_length | Encode maximal runs of equal adjacent lines. | 6 | Pending |
| retrieval.owner_join | Follow item owner identifiers across two relations. | 6 | Pending |
| retrieval.asof_event | Retrieve the last eligible timestamp, breaking ties by event id. | 4 | Pending |
| retrieval.parent_chain | Return a node-to-root ancestry path in order. | 6 | Pending |
| retrieval.alias_chain | Follow alias indirection to a terminal value. | 6 | Pending |
| retrieval.reverse_tags | Select records containing all requested tags. | 4 | Pending |
| retrieval.interval_lookup | Resolve half-open interval membership, including no match. | 2 | Pending |
| retrieval.fallback | Apply priority fallback while distinguishing null, empty and zero. | 2 | Pending |
| retrieval.dependency_closure | Compute transitive dependencies with shared descendants. | 6 | Pending |
| retrieval.intersection | Intersect identifiers across sources, ignoring duplicates. | 6 | Pending |
| retrieval.version_state | Apply ordered set/delete events to one record. | 6 | Pending |
| retrieval.permission | Resolve explicit deny over any grant across group memberships. | 2 | Pending |
| retrieval.inherited_property | Retrieve the nearest non-null ancestor property. | 4 | Pending |
| calculation.weighted_mean | Compute an exact weighted rational mean. | 6 | Pending |
| calculation.tier_charge | Apply progressive marginal quantity tiers. | 6 | Pending |
| calculation.apportion | Allocate integer units by largest remainder with identifier ties. | 6 | Pending |
| calculation.affine_chain | Compose ordered integer scale-and-offset transforms. | 6 | Pending |
| calculation.compound | Compute repeated rational multiplicative growth. | 6 | Pending |
| calculation.relative_change | Compute signed relative change as a reduced fraction. | 6 | Pending |
| calculation.linear_solve | Solve one-variable linear equations with signed coefficients. | 6 | Pending |
| calculation.clock_elapsed | Measure forward elapsed minutes across midnight. | 6 | Pending |
| calculation.squared_distance | Compute integer squared Euclidean distance. | 6 | Pending |
| calculation.break_even | Find the smallest nonnegative integer satisfying a margin target. | 6 | Pending |
| calculation.modular_time | Find the first time satisfying two modular schedules. | 2 | Pending |
| calculation.bounded_balance | Apply updates with clamping after each step, not once at end. | 4 | Pending |
| table.group_totals | Aggregate all groups with stable sorted output keys. | 6 | Pending |
| table.filter_sort | Filter by two predicates, then sort with a tie breaker. | 6 | Pending |
| table.left_join | Preserve unmatched left rows and fill a null field. | 6 | Pending |
| table.anti_join | Find left identifiers with no matching right identifier. | 6 | Pending |
| table.distinct_counts | Count distinct values per group despite duplicate rows. | 2 | Pending |
| table.argmax_ties | Return every tied maximal row within each group. | 6 | Pending |
| table.running_sum | Compute prefix totals after timestamp/id sorting. | 6 | Pending |
| table.pivot | Aggregate a two-way grid and emit missing cells as zero. | 6 | Pending |
| table.latest_record | Deduplicate keys by timestamp and explicit tie rule. | 6 | Pending |
| table.conditional_stats | Compute group count and sum only for eligible rows. | 6 | Pending |
| table.endpoint_delta | Compute last-minus-first values within each group. | 6 | Pending |
| table.pooled_rate | Sum counts before dividing; avoid averaging individual rates. | 6 | Pending |
| multitool.invoice | Join quantities/prices, apply tax, and write exact totals. | 6 | Pending |
| multitool.stock_ledger | Reconcile stock with signed movements and emit every SKU. | 6 | Pending |
| multitool.budget_pick | Greedily select ranked requests, skipping unaffordable items. | 6 | Pending |
| multitool.route_cost | Follow a linked route and join per-node costs. | 6 | Pending |
| multitool.field_projection | Apply a field allowlist and preserve missing fields as null. | 6 | Pending |
| multitool.partition | Split records into two output artifacts using a threshold. | 6 | Pending |
| multitool.lot_allocation | Allocate demand by expiry/id order with partial final lot. | 6 | Pending |
| multitool.nested_overlay | Apply dotted-key changes while preserving unrelated nested state. | 6 | Pending |
| multitool.schedule_conflicts | Join bookings/rooms and detect half-open interval overlaps. | 6 | Pending |
| multitool.threshold_alerts | Compare per-device last observations with device thresholds. | 6 | Pending |
| multitool.bundle_summary | Read files named by a manifest and aggregate by declared bucket. | 6 | Pending |
| multitool.transfers | Execute ordered transfers with insufficient-funds rejection. | 6 | Pending |

## Verification scope

360 reference cases and 1080 negative-output checks passed.
91 local software tests passed. No model evaluation occurred.
Distinct output counts detect one narrow shortcut; they do not measure task difficulty,
semantic diversity, independence or generalization. The draft final-test generation
path is deliberately unavailable pending reviewed group definitions and a freeze.
