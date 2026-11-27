"""Build a private, self-contained Kaggle experiment log from a frozen source ZIP.

Uses the repository's v4 notebook scaffold; validates every code cell with ast.
The generated notebook stays in dist/ so it cannot recursively enter its own ZIP.
"""
import ast
import argparse
import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(mode="contract"):
    enum = mode == "enum"
    staged = mode == "staged"
    archive = ROOT / (f"dist/roho-{mode}-source.zip" if mode != "contract" else "dist/roho-source.zip")
    raw = archive.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    notebook = json.loads((ROOT / "notebooks/roho_kaggle.ipynb").read_text())
    cells = []

    def cell(kind, text):
        value = {"cell_type": kind, "id": "contract-" + str(len(cells)),
                 "metadata": {}, "source": text.splitlines(keepends=True)}
        if kind == "code":
            ast.parse(text)
            value.update(execution_count=None, outputs=[])
        cells.append(value)

    cell("markdown", f"""# ROHO AKSM — contract-v2 feasibility experiment
## Status
**Prospective experiment log. No outcome is presumed.** This notebook contains the
frozen credential-free source ZIP (SHA-256 `{sha}`), so the private notebook need
not clone or expose a repository. Keep the notebook private.

## Context & methods
Pinned Qwen2.5-1.5B-Instruct; float32; free Kaggle GPU. Five train, five development,
ten untouched test tasks; A/B/C/D/E; one iteration; three slots per learned arm.
See the embedded `CONTRACT_SMOKE_PROTOCOL.md` for the operational decision rule.
### Key assumptions
Shared-template pilot only; no template-generalization claim. Prompt instructions
are not constrained decoding. New fixture seed 92217; no tuning on the old test.
An unchanged final harness or failed feasibility threshold remains a valid outcome.
""")
    cell("markdown", "### 1. Verify and stage frozen source\nA separate content-addressed directory preserves the old smoke run. Existing source must match every archived file before resume.\n")
    cell("code", f'''from pathlib import Path
import ast, base64, hashlib, io, json, os, shutil, stat, subprocess, sys, tempfile, traceback, zipfile
SOURCE_SHA256 = {sha!r}
SOURCE_B64 = {base64.b64encode(raw).decode()!r}
source_bytes = base64.b64decode(SOURCE_B64, validate=True)
assert hashlib.sha256(source_bytes).hexdigest() == SOURCE_SHA256
workspace = Path('/kaggle/working')
source_root = workspace / ('roho-contract-source-' + SOURCE_SHA256[:12])
project = source_root / 'roho'
source_root.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(source_bytes)) as archive:
    assert archive.testzip() is None
    for member in archive.infolist():
        target = (source_root / member.filename).resolve()
        assert target.is_relative_to(project.resolve()), 'Unsafe archive path'
        assert not stat.S_ISLNK(member.external_attr >> 16), 'Symlink not allowed'
        if target.exists() and not member.is_dir():
            assert target.read_bytes() == archive.read(member), 'Existing source differs; do not overwrite'
    archive.extractall(source_root)
(source_root / 'source.zip').write_bytes(source_bytes)
os.chdir(project)
def command(*args):
    print('$', sys.executable, *args, flush=True)
    subprocess.run([sys.executable, *args], cwd=project, check=True)
config_path = project / 'configs/kaggle-contract-smoke.json'
config = json.loads(config_path.read_text())
assert config['dataset_seed'] == 92217 and config['arms'] == ['A','B','C','D','E']
print('SOURCE SHA-256:', SOURCE_SHA256, flush=True)
print('CONFIG:', json.dumps(config, sort_keys=True), flush=True)
print((project / 'CONTRACT_SMOKE_PROTOCOL.md').read_text())
''')
    cell("markdown", "### 2. Install pinned dependencies and validate software\nRetain Kaggle's CUDA PyTorch. All model work runs in subprocesses, preventing stale imported modules after installation. Software tests are not research outcomes.\n")
    cell("code", """command('-m', 'pip', 'install', '-r', 'requirements-kaggle.txt')
command('-m', 'unittest', 'discover', '-s', 'tests', '-v')
command('-m', 'roho', 'doctor')
command('-c', "import torch; assert torch.cuda.is_available(), 'Enable a free Kaggle GPU'; print(torch.cuda.get_device_name(0))")
""")
    cell("markdown", "### 3. Generation-integrity preflight\nA fresh diagnostic directory retains its output and cost separately from optimization. Non-sane generations block this experiment; no silent sanitizer or retry search is added.\n")
    probe = """from pathlib import Path
import json, sys
from roho.backend import HFBackend
from roho.common import parse_object, write_json
root = Path(sys.argv[1])
backend = HFBackend(root, sys.argv[2], sys.argv[3], 8192, budget=10000)
text, usage = backend.complete([
    {'role':'system','content':'Return a short JSON object with key ok and value true.'},
    {'role':'user','content':'Respond now.'}
], 48, 20260922, 0)
write_json(root / 'generation.json', {'text':text, 'usage':usage})
print('PREFLIGHT_OUTPUT:', repr(text), flush=True)
if parse_object(text).get('ok') is not True:
    raise RuntimeError('Generation-integrity preflight failed')
"""
    cell("code", f"""probe_directory = Path(tempfile.mkdtemp(prefix='roho-contract-preflight-', dir=workspace))
command('-c', {probe!r}, str(probe_directory), config['model_id'], config['revision'])
print('PREFLIGHT PASSED', flush=True)
""")
    cell("markdown", "### 4. Execute or resume the optimization phase\nNo test outcomes are opened here. Failed or abstained slots consume their allowance. Resume requires identical source, configuration and model revision.\n")
    cell("code", """run_directory = workspace / 'roho-contract-smoke-20260922'
run_args = ['-m','roho','run','--config',str(config_path),'--out',str(run_directory)]
if (run_directory / 'state.json').exists():
    run_args.append('--resume')
optimization_error = None
try:
    command(*run_args)
except Exception as error:
    optimization_error = repr(error)
    traceback.print_exc()
    print('OPTIMIZATION ERROR: preserve partial artifacts; no test opening.', flush=True)
""")
    cell("markdown", "### 5. Open the prespecified final test only after freeze\nThis ten-case pilot test may not be reused for tuning. A completed batch is not rerun. Outcomes are descriptive, not main-study evidence.\n")
    cell("code", """evaluation_error = None
if optimization_error is None:
    frozen = json.loads((run_directory / 'state.json').read_text())
    assert frozen['frozen'] is True
    try:
        command('-m','roho','evaluate','--out',str(run_directory),'--confirm-frozen')
        command('-m','roho','report','--out',str(run_directory))
    except Exception as error:
        evaluation_error = repr(error)
        traceback.print_exc()
else:
    print('Final test not opened because optimization failed.', flush=True)
""")
    cell("markdown", "### 6. Preserve complete or partial evidence\nDownload the archive from the output panel. It contains the exact source ZIP, provenance, diagnostic preflight and every available run artifact. An error is retained, not treated as a scientific failure or success.\n")
    cell("code", """run_directory.mkdir(parents=True, exist_ok=True)
(run_directory / 'source.zip').write_bytes(source_bytes)
shutil.copytree(probe_directory, run_directory / 'preflight', dirs_exist_ok=True)
provenance = {'source_zip_sha256':SOURCE_SHA256, 'dataset_seed':92217,
              'protocol':'CONTRACT_SMOKE_PROTOCOL.md', 'optimization_error':optimization_error,
              'evaluation_error':evaluation_error, 'main_study':False}
(run_directory / 'notebook_provenance.json').write_text(json.dumps(provenance, indent=2))
archive_path = Path(shutil.make_archive(str(workspace / 'roho-contract-smoke-results'), 'zip', run_directory))
print('RESULT_ARCHIVE:', archive_path, flush=True)
print('RESULT_BYTES:', archive_path.stat().st_size, flush=True)
print('RESULT_SHA256:', hashlib.sha256(archive_path.read_bytes()).hexdigest(), flush=True)
from IPython.display import FileLink, display
display(FileLink(str(archive_path)))
if optimization_error or evaluation_error:
    print('PARTIAL / ERROR: inspect preserved evidence before any further run.')
else:
    state = json.loads((run_directory / 'state.json').read_text())
    print('DECISIONS:', json.dumps(state['decisions'], sort_keys=True), flush=True)
    print('FINAL_HARNESS_HASHES:', json.dumps(state['final_harness_hashes'], sort_keys=True), flush=True)
""")
    cell("markdown", "## Takeaways\nFill only from the preserved outputs. Audit all twelve scheduled slots and the predefined feasibility rule, including unsuccessful outcomes. Stop the GPU after downloading the evidence. Do not infer a causal old-versus-new prompt effect.\n")
    if enum or staged:
        # Reuse the validated experiment-log scaffold; never touch the completed
        # contract notebook or its embedded frozen archive.
        replacements = {
            "contract-v2 feasibility experiment": "finite-label feasibility experiment",
            "CONTRACT_SMOKE_PROTOCOL.md": "ENUM_SMOKE_PROTOCOL.md",
            "configs/kaggle-contract-smoke.json": "configs/kaggle-enum-smoke.json",
            "roho-contract-source-": "roho-enum-source-",
            "roho-contract-smoke-20260922": "roho-enum-smoke-20260922",
            "roho-contract-smoke-results": "roho-enum-smoke-results",
            "roho-contract-preflight-": "roho-enum-preflight-",
            "92217": "92317",
        }
        if staged:
            replacements = {
                "contract-v2 feasibility experiment": "staged-proposer feasibility experiment",
                "CONTRACT_SMOKE_PROTOCOL.md": "STAGED_SMOKE_PROTOCOL.md",
                "configs/kaggle-contract-smoke.json": "configs/kaggle-staged-smoke.json",
                "roho-contract-source-": "roho-staged-source-",
                "roho-contract-smoke-20260922": "roho-staged-smoke-20260922",
                "roho-contract-smoke-results": "roho-staged-smoke-results",
                "roho-contract-preflight-": "roho-staged-preflight-",
                "92217": "92417",
            }
        for item in cells:
            lines = []
            for line in item["source"]:
                if not line.startswith("SOURCE_B64 = "):
                    for old, new in replacements.items():
                        line = line.replace(old, new)
                lines.append(line)
            item["source"] = lines
        cells[0]["source"].extend([
            "\nClassifier decoder: finite-json-enum-v1; unknown remains a permitted abstention.\n",
            ("Staged finite edit plans, optional verbatim model-drafted prompts and effective-v2 operators.\n"
             "Task generation, evaluator and gates are unchanged. This bundles two design changes.\n"
             if staged else "Proposer and task generation, evaluator and gates are unchanged. No outcome is presumed.\n"),
        ])
        # The generation-integrity preflight stays unconstrained; exercising the
        # actual enum classifier is part of the preserved optimization phase.
    for item in cells:
        if item["cell_type"] == "code":
            ast.parse("".join(item["source"]))
    notebook.update(cells=cells)
    notebook["metadata"]["roho_source_sha256"] = sha
    assert notebook["nbformat"] == 4
    destination = ROOT / f"dist/roho_{mode}_kaggle.ipynb"
    destination.write_text(json.dumps(notebook, indent=1) + "\n")
    print(json.dumps({"notebook": str(destination), "source_sha256": sha,
                      "cells": len(cells), "execution": "not yet run"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("contract", "enum", "staged"), default="contract")
    build(parser.parse_args().mode)
