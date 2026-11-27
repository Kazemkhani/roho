# Source-package verification

22 September 2026. Software review package, not a frozen main-study release.

- Archive: dist/roho-benchmark-review-source.zip
- Size: 127,243 bytes; 56 files.
- SHA-256: ab29675112c4c140259a59e54a2ec9ddc8e1811d8dacb7b43f4365d18f59d1e0
- Archive paths validated beneath roho/ without parent traversal.
- Extracted into a newly created temporary directory.
- `python3 -m unittest discover -s tests -q`: all 91 tests passed there.
- Temporary extraction removed after the successful check.

This checks a clean directory under the existing Python environment, not a new
virtual environment, Kaggle GPU, external reproducibility review or model run.
No earlier source/result archive was overwritten. No repository push or public
upload was performed. Public review fixtures and manifests are separate local
files in output/benchmark-review/; the source package can regenerate them.
