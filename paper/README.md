# ROHO working manuscript

**Not an approved or submission-ready paper.** This is the real LaTeX manuscript
under development, not a replacement for the required main study. It currently
reports four completed feasibility pilots, the implemented mechanism, explanatory
theory and the prospective main-study requirements. No main study has run.

From the repository root:

```sh
python3 paper/build_evidence.py
mkdir -p output/pdf tmp/pdfs
tectonic -X compile paper/main.tex --outdir output/pdf --keep-logs --keep-intermediates
pdftoppm -r 110 -png output/pdf/main.pdf tmp/pdfs/roho-draft
python3 paper/package_working_draft.py
```

Ordinary LaTeX alternative, from this directory (requires the named TeX packages):

```sh
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

The evidence generator rejects altered historical ZIPs, runs independent numerical
audits and generates the pilot table from archived episodes/decisions. It will not
collapse nonidentical final arm outcomes into a per-pilot score. Generated inputs
are retained alongside a manifest so the paper can be built without a model or GPU.
The packaging helper performs a clean temporary-directory build and emits
`dist/roho-manuscript-working-source.zip`, explicitly marked not for submission.

Do not infer approval from author names in this working draft. Final author review,
independently grouped main data, source/claim audits, licensing checks, all-page
render inspection, clean source rebuild and arXiv submission evidence are still
required. PDF compile success is only a document-build check.
