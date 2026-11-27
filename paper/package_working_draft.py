#!/usr/bin/env python3
"""Package and clean-rebuild the WORKING manuscript; never upload or submit it."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"


def main():
    selected = [PAPER / "main.tex", PAPER / "references.bib"]
    selected += sorted((PAPER / "sections").glob("*.tex"))
    selected += [PAPER / "generated/pilot_table.tex"]
    payload = {str(path.relative_to(PAPER)): path.read_bytes() for path in selected}
    payload["README.txt"] = (
        "ROHO WORKING DRAFT -- NOT FOR SUBMISSION\n"
        "Main study and final author approval are outstanding.\n"
        "Contains four exploratory pilots, not a gate-efficacy result.\n"
        "Build: tectonic main.tex\n"
        "Alternative: pdflatex main.tex; bibtex main; pdflatex main.tex; pdflatex main.tex\n"
        "No network sources, credentials, model weights or experiment ZIPs included.\n"
    ).encode()
    with tempfile.TemporaryDirectory(prefix="roho-manuscript-clean-") as name:
        clean = Path(name)
        for relative, content in payload.items():
            target = clean / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        process = subprocess.run(["tectonic", "-X", "compile", "main.tex", "--keep-logs", "--keep-intermediates"],
                                 cwd=clean, capture_output=True, text=True, timeout=180)
        if process.returncode:
            raise RuntimeError(process.stdout + process.stderr)
        log = (clean / "main.log").read_text(errors="replace")
        if any(flag in log for flag in ("Overfull ", "There were undefined references", "Undefined control sequence")):
            raise ValueError("Clean rebuild has an unresolved document error")
        bibliography_log = (clean / "main.blg").read_text(errors="replace")
        if "Warning--" in bibliography_log:
            raise ValueError("Clean bibliography warnings need review")
        payload["main.bbl"] = (clean / "main.bbl").read_bytes()
        pdf_info = subprocess.check_output(["pdfinfo", str(clean / "main.pdf")], text=True)
        pages = next(int(line.split(":")[1]) for line in pdf_info.splitlines() if line.startswith("Pages:"))
    manifest = {"status": "working draft; not submission-ready", "clean_rebuild": "passed",
        "compiler": subprocess.check_output(["tectonic", "--version"], text=True).strip(), "pages": pages,
        "files": {path: hashlib.sha256(content).hexdigest() for path, content in sorted(payload.items())}}
    payload["MANIFEST.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    destination = ROOT / "dist/roho-manuscript-working-source.zip"
    destination.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path, content in sorted(payload.items()):
            entry = zipfile.ZipInfo(path, date_time=(2026, 9, 22, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, content)
    receipt = {**manifest, "archive": str(destination.relative_to(ROOT)),
        "archive_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
        "archive_bytes": destination.stat().st_size,
        "limits": "Tectonic build verified; not an arXiv-server compile or submission. PDF byte identity is not expected across timestamps."}
    (PAPER / "generated/build_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({key: receipt[key] for key in ("status", "clean_rebuild", "pages", "archive", "archive_sha256")}))


if __name__ == "__main__":
    main()
