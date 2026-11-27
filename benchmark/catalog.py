"""Candidate mechanisms, not a claim of independent authorship or OOD validity."""
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class Group:
    family: str
    name: str
    mechanism: str

    @property
    def group_id(self):
        return f"{self.family}.{self.name}"


CATALOG = {
    "filesystem": [
        ("prefix_filter", "Select text lines by a literal prefix; preserve order."),
        ("stable_unique", "Deduplicate complete lines while retaining first occurrence."),
        ("token_substitution", "Replace whitespace-delimited tokens through a lookup map."),
        ("section_extract", "Extract lines between exact delimiters, excluding markers."),
        ("key_overlay", "Merge key/value files using explicit later-file precedence."),
        ("quoted_csv", "Parse quoted CSV fields including embedded commas and quotes."),
        ("relative_paths", "Normalize relative path segments while rejecting root escape."),
        ("template_fill", "Substitute named placeholders without recursive expansion."),
        ("line_patch", "Apply simultaneous zero-based line replacements."),
        ("token_histogram", "Count whitespace-delimited tokens with case sensitivity."),
        ("interleave", "Interleave unequal line streams with remaining tail retention."),
        ("run_length", "Encode maximal runs of equal adjacent lines."),
    ],
    "retrieval": [
        ("owner_join", "Follow item owner identifiers across two relations."),
        ("asof_event", "Retrieve the last eligible timestamp, breaking ties by event id."),
        ("parent_chain", "Return a node-to-root ancestry path in order."),
        ("alias_chain", "Follow alias indirection to a terminal value."),
        ("reverse_tags", "Select records containing all requested tags."),
        ("interval_lookup", "Resolve half-open interval membership, including no match."),
        ("fallback", "Apply priority fallback while distinguishing null, empty and zero."),
        ("dependency_closure", "Compute transitive dependencies with shared descendants."),
        ("intersection", "Intersect identifiers across sources, ignoring duplicates."),
        ("version_state", "Apply ordered set/delete events to one record."),
        ("permission", "Resolve explicit deny over any grant across group memberships."),
        ("inherited_property", "Retrieve the nearest non-null ancestor property."),
    ],
    "calculation": [
        ("weighted_mean", "Compute an exact weighted rational mean."),
        ("tier_charge", "Apply progressive marginal quantity tiers."),
        ("apportion", "Allocate integer units by largest remainder with identifier ties."),
        ("affine_chain", "Compose ordered integer scale-and-offset transforms."),
        ("compound", "Compute repeated rational multiplicative growth."),
        ("relative_change", "Compute signed relative change as a reduced fraction."),
        ("linear_solve", "Solve one-variable linear equations with signed coefficients."),
        ("clock_elapsed", "Measure forward elapsed minutes across midnight."),
        ("squared_distance", "Compute integer squared Euclidean distance."),
        ("break_even", "Find the smallest nonnegative integer satisfying a margin target."),
        ("modular_time", "Find the first time satisfying two modular schedules."),
        ("bounded_balance", "Apply updates with clamping after each step, not once at end."),
    ],
    "table": [
        ("group_totals", "Aggregate all groups with stable sorted output keys."),
        ("filter_sort", "Filter by two predicates, then sort with a tie breaker."),
        ("left_join", "Preserve unmatched left rows and fill a null field."),
        ("anti_join", "Find left identifiers with no matching right identifier."),
        ("distinct_counts", "Count distinct values per group despite duplicate rows."),
        ("argmax_ties", "Return every tied maximal row within each group."),
        ("running_sum", "Compute prefix totals after timestamp/id sorting."),
        ("pivot", "Aggregate a two-way grid and emit missing cells as zero."),
        ("latest_record", "Deduplicate keys by timestamp and explicit tie rule."),
        ("conditional_stats", "Compute group count and sum only for eligible rows."),
        ("endpoint_delta", "Compute last-minus-first values within each group."),
        ("pooled_rate", "Sum counts before dividing; avoid averaging individual rates."),
    ],
    "multitool": [
        ("invoice", "Join quantities/prices, apply tax, and write exact totals."),
        ("stock_ledger", "Reconcile stock with signed movements and emit every SKU."),
        ("budget_pick", "Greedily select ranked requests, skipping unaffordable items."),
        ("route_cost", "Follow a linked route and join per-node costs."),
        ("field_projection", "Apply a field allowlist and preserve missing fields as null."),
        ("partition", "Split records into two output artifacts using a threshold."),
        ("lot_allocation", "Allocate demand by expiry/id order with partial final lot."),
        ("nested_overlay", "Apply dotted-key changes while preserving unrelated nested state."),
        ("schedule_conflicts", "Join bookings/rooms and detect half-open interval overlaps."),
        ("threshold_alerts", "Compare per-device last observations with device thresholds."),
        ("bundle_summary", "Read files named by a manifest and aggregate by declared bucket."),
        ("transfers", "Execute ordered transfers with insufficient-funds rejection."),
    ],
}
GROUPS = tuple(Group(family, name, mechanism) for family, entries in CATALOG.items()
               for name, mechanism in entries)
BY_ID = {g.group_id: g for g in GROUPS}


def split_plan(seed):
    """Assign whole groups only. Does not instantiate any final-test fixture."""
    rng = random.Random(f"roho-group-plan-draft-v1:{seed}")
    plan = {"train": [], "dev": [], "test": []}
    for family in CATALOG:
        groups = [g.group_id for g in GROUPS if g.family == family]
        rng.shuffle(groups)
        plan["train"].extend(groups[:4])
        plan["dev"].extend(groups[4:6])
        plan["test"].extend(groups[6:])
    return plan
