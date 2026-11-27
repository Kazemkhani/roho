# Evaluator/provenance source checkpoint

22 September 2026. Software development checkpoint; not a main-study release.

- Archive: dist/roho-evaluator-review-source.zip
- Size: 147,257 bytes; 62 files.
- SHA-256: 05ecab49d4f6be14a2acea8c7dc800d1e758e56787532661ae10505d87bf9de8
- Archive member paths checked beneath roho/ without parent traversal.
- Clean temporary extraction: all 113 software tests passed.
- The spawned-process suite also passed three fresh executions, nine tests each,
  checking the process lifecycle rather than treating one launch as stability proof.
- This uses the existing local Python environment, not an independent environment
  or a Kaggle GPU. Scripted fixture backends are not language models.

The four completed empirical pilot archives were rechecked: all pass the existing
audits and 340 recorded episodes regrade consistently; zero harnesses were promoted.
Those archives and earlier source packages were not overwritten. No new model
experiment, main-test collection, publication, email or repository push occurred.

See EVALUATOR_BOUNDARY.md for the tested interface and remaining limitations, and
ANALYSIS_READINESS.md for the frozen-manifest/collection-seal contract. No claim of
main-run readiness, benchmark independence, full cost accounting, experiment
authenticity or arXiv submission follows from this checkpoint.
