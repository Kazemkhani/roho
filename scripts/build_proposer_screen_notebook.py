"""Reuse the repository's v4 notebook scaffold; embed frozen source, no credentials."""
import ast
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build():
    raw=(ROOT/"dist/roho-proposer-screen-source.zip").read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    notebook=json.loads((ROOT/"notebooks/roho_kaggle.ipynb").read_text())
    cells=[]
    def cell(kind,text):
        item={"cell_type":kind,"id":f"proposer-screen-{len(cells)}","metadata":{},"source":text.splitlines(keepends=True)}
        if kind=="code":
            ast.parse(text)
            item.update(execution_count=None,outputs=[])
        cells.append(item)
    cell("markdown",f"""# ROHO AKSM — paired proposer feasibility screen
## Status
Prospective training-only experiment. No result is presumed. No development/test
cases will be opened and no harness will be promoted. Keep this notebook private.
Frozen source SHA-256: `{sha}`.
## Context & Methods
Compare pinned 1.5B float32 and 7B NF4/float32 proposers with the same training
evidence and three directed slots each. Task executor: unchanged 1.5B float32.
Sequential processes keep model weights from coexisting on the GPU.
### Key Assumptions
Ten synthetic training cases, fresh seed 92517, original five template families.
This is a configuration screen, not an isolated size effect or generalization test.
See the embedded PROPOSER_SCREEN_PROTOCOL.md before execution.
""")
    cell("markdown","### 1. Verify source and inspect the prespecified protocol\nPrevious research outputs are never overwritten.\n")
    cell("code",f'''from pathlib import Path
import ast, base64, hashlib, io, json, os, shutil, stat, subprocess, sys, time, traceback, zipfile
SOURCE_SHA256 = {sha!r}
SOURCE_B64 = {base64.b64encode(raw).decode()!r}
source_bytes = base64.b64decode(SOURCE_B64, validate=True)
assert hashlib.sha256(source_bytes).hexdigest() == SOURCE_SHA256
workspace = Path('/kaggle/working')
source_root = workspace / ('roho-proposer-screen-source-' + SOURCE_SHA256[:12])
project = source_root / 'roho'
source_root.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(source_bytes)) as archive:
    assert archive.testzip() is None
    for member in archive.infolist():
        target = (source_root / member.filename).resolve()
        assert target.is_relative_to(project.resolve()), 'Unsafe member path'
        assert not stat.S_ISLNK(member.external_attr >> 16), 'Symlink forbidden'
        if target.exists() and not member.is_dir():
            assert target.read_bytes() == archive.read(member), 'Existing source changed'
    archive.extractall(source_root)
os.chdir(project)
def command(*args):
    subprocess.run([sys.executable, *args], cwd=project, check=True)
print('SOURCE_SHA256:', SOURCE_SHA256, flush=True)
print((project / 'PROPOSER_SCREEN_PROTOCOL.md').read_text(), flush=True)
''')
    cell("markdown","### 2. Install pinned dependencies and check the actual GPU\nKeep Kaggle's CUDA PyTorch. The software suite uses test doubles, not experimental data.\n")
    cell("code",'''command('-m','pip','install','-r','requirements-proposer-screen.txt')
command('-m','unittest','discover','-s','tests','-q')
command('-c', "import torch; assert torch.cuda.is_available(); print('GPU:',torch.cuda.get_device_name(0)); print('MEMORY:',torch.cuda.get_device_properties(0).total_memory); print('TORCH:',torch.__version__)")
''')
    cell("markdown","### 3. Run once, with bounded phases and durable call reservations\nNo automatic restart. A timeout or error preserves partial evidence. Status below reports the existing process; do not rerun this cell to poll it.\n")
    cell("code",'''run_directory = workspace / 'roho-proposer-screen-20260922'
assert not run_directory.exists(), 'Output exists: inspect it, do not rerun or overwrite'
screen_error = None
coordinator_log = workspace / 'roho-proposer-screen-coordinator.log'
with coordinator_log.open('x') as log:
    process = subprocess.Popen([sys.executable,'-u','-m','roho.proposer_screen','--out',str(run_directory)], cwd=project, stdout=log, stderr=subprocess.STDOUT)
    print('COORDINATOR_PID:',process.pid,flush=True)
    while process.poll() is None:
        time.sleep(20)
        phase_file = run_directory / 'phase-status.json'
        if phase_file.exists():
            try:
                phases = json.loads(phase_file.read_text())
                latest = phases[-1]
                print('PHASE:',json.dumps(latest,sort_keys=True),flush=True)
                phase_log = run_directory / (latest['phase'] + '.log')
                if phase_log.exists():
                    tail = phase_log.read_text(errors='replace').splitlines()[-2:]
                    print('LOG:', '\\n'.join(line[-500:] for line in tail),flush=True)
            except json.JSONDecodeError:
                print('Status file updating; original process remains active.',flush=True)
    print('COORDINATOR_EXIT:',process.returncode,flush=True)
    if process.returncode:
        screen_error = 'Coordinator exited ' + str(process.returncode)
print(coordinator_log.read_text()[-5000:],flush=True)
''')
    cell("markdown","### 4. Preserve complete or partial outputs\nDownload the ZIP, audit before interpretation, and stop the GPU.\n")
    cell("code",'''assert run_directory.exists(), 'No run directory; inspect setup failure'
(run_directory / 'source.zip').write_bytes(source_bytes)
shutil.copy2(coordinator_log, run_directory / 'coordinator.log')
(run_directory / 'notebook-provenance.json').write_text(json.dumps({'source_zip_sha256':SOURCE_SHA256,'error':screen_error,'main_study':False,'protocol':'PROPOSER_SCREEN_PROTOCOL.md'},indent=2))
archive_path = workspace / 'roho-proposer-screen-results.zip'
assert not archive_path.exists(), 'Do not overwrite an existing result archive'
shutil.make_archive(str(archive_path.with_suffix('')), 'zip', run_directory)
print('RESULT_ARCHIVE:',archive_path,flush=True)
print('RESULT_BYTES:',archive_path.stat().st_size,flush=True)
print('RESULT_SHA256:',hashlib.sha256(archive_path.read_bytes()).hexdigest(),flush=True)
summary = run_directory / 'screen-summary.json'
if summary.exists():
    print(summary.read_text(),flush=True)
else:
    print('PARTIAL: no completed screening result; inspect phase logs.',flush=True)
from IPython.display import FileLink, display
display(FileLink(str(archive_path)))
''')
    cell("markdown","## Takeaways\nPopulate only from audited outputs. Training usefulness is not the ROHO development gate, a promotion, or evidence of generalization. Preserve abstentions, duplicates, failed slots and costs.\n")
    notebook.update(cells=cells,nbformat=4,nbformat_minor=5)
    notebook["metadata"]["kernelspec"]={"display_name":"Python 3","language":"python","name":"python3"}
    destination=ROOT/"dist/roho_proposer_screen_kaggle.ipynb"
    destination.write_text(json.dumps(notebook,indent=2)+'\n')
    assert len({c['id'] for c in cells})==len(cells)
    print(json.dumps({"notebook":str(destination),"source_sha256":sha,"cells":len(cells),"code_cells":sum(c['cell_type']=='code' for c in cells)}))


if __name__=="__main__":
    build()
