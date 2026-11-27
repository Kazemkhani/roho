# Prospective analysis readiness

22 September 2026. This describes tested analysis code, not a completed main study.

`scripts/analyze_paired.py` consumes final-test task-attempt JSONL and computes the
prespecified D–C contrasts conditional on each selected harness. It preserves
task/attempt pairing, resamples complete structural groups within families, reports
seed-specific percentile intervals, and does not pool three optimizer seeds into a
precise population claim. Default: 10,000 draws; seed 2026092201.

## Implemented numerical checks

- Exact paired ID coverage across all arms/seeds; duplicate and missing rows rejected.
- Integer nonnegative token counts; boolean success; consistent task/group/family.
- At least two groups per family to produce a cluster-bootstrap interval.
- Baseline-solved denominator is shared by the compared arms on each resample.
- Undefined denominators remain null; undefined bootstrap draws are counted and
  suppress the affected interval rather than being silently removed.
- Joint criteria require all draft margins simultaneously. An unchanged harness
  cannot meet the strict regression-superiority criterion.
- Synthetic arithmetic/adversarial tests pass. Synthetic fixtures are software
  tests only and must never appear as observed experimental results.

## Implemented frozen-identity boundary

The v2 CLI now requires a pre-test manifest, an independently retained freeze
digest and a post-collection batch seal. roho/provenance.py checks exact task × arm
× search-seed × repetition coverage, including tasks omitted from every arm (which
ordinary pairing checks alone cannot detect). It rejects model, evaluator,
runtime, harness, task/group and freeze mismatches. The retained batch seal detects
changed successes or costs. Duplicate JSON keys and extra record fields fail.

The analysis code plus its provenance validator share a source-bundle hash.
Bootstrap settings and practical margins come from the frozen manifest; the CLI
does not accept a post-hoc --replicates override. Direct function calls are labeled
unbound numerical calculations. Software-fixture manifests remain visibly labeled
as non-empirical in their output.

```sh
python3 scripts/analyze_paired.py final_records.jsonl \
  --manifest frozen_manifest.json \
  --batch-seal collection_seal.json \
  --expected-freeze-sha DIGEST_RETAINED_BEFORE_TEST_OPENING \
  --out final_analysis.json
```

These illustrative files do not yet exist for a main study. Do not obtain the
expected freeze digest from an untrusted replacement manifest and call that
independent verification. Hashes establish content consistency, not authenticity,
actual review, or chronological custody; a party able to replace every record
and trust anchor can fabricate an internally consistent bundle.

The current tests include missing whole tasks/arms/seeds/attempts, duplicated or
unplanned rows, changed identities, changed analysis, altered outcomes/costs,
malformed manifests, exact repeat coverage and a bound synthetic CLI round-trip.

## Remaining requirements before analysis freeze

1. Build/review actual structural groups and their sampling rationale. A group ID
   does not prove independence or population coverage. The existing five-template
   smoke data are deliberately unsuitable for this cluster analysis.
   A 60-mechanism draft and reference/negative tests now exist in benchmark/;
   independent review and possible cross-group merges remain outstanding. Its
   360 public review instances are software fixtures, not analysis observations.
2. Freeze final design, seeds, attempt counts, practical margins and prospective
   precision simulations. Small group counts can make percentile intervals unreliable.
3. Integrate the implemented manifest/seal verification with the actual main-run
   collection writer and protected test opener. Independently retain a pre-test
   trust anchor and audit raw collection artifacts; self-consistent supplied
   hashes are not independent experimental integrity.
4. Add seed-specific descriptive tables for every arm, exploratory contrasts,
   activation/cost summaries and any prespecified multiplicity handling.
5. Bind the analysis-script hash to the main-run freeze before opening the final test.

No main-study JSONL exists yet. No interval, p-value or primary-hypothesis result has
been computed from empirical pilot outcomes using this script.
