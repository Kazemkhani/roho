"""Mutate temporary copies only; never change the real result archive."""
import json
from pathlib import Path
import tempfile
import zipfile
from audit_proposer_screen import audit


def check(path):
    with zipfile.ZipFile(path) as z:
        original={name:z.read(name) for name in z.namelist()}
    assert audit(path)["audit"]=="passed_completed"
    def altered_grade(files):
        key="candidate-propose-large-0.json"
        rows=json.loads(files[key]); rows[0]["success"]=not rows[0]["success"]
        files[key]=json.dumps(rows).encode()
    def altered_ledger(files):
        events=[json.loads(line) for line in files["reservations.jsonl"].splitlines()]
        events[0]["input_tokens"]+=1
        files["reservations.jsonl"]='\n'.join(json.dumps(e) for e in events).encode()
    def invented_prompt(files):
        key="propose-large-proposals.json"
        rows=json.loads(files[key]); rows[0]["candidate"]["system_prompt"]="Fabricated edit"
        files[key]=json.dumps(rows).encode()
    attacks={"changed_grade":altered_grade,"changed_ledger":altered_ledger,
        "invented_harness":invented_prompt,
        "whole_candidate_omission":lambda f:f.pop("candidate-propose-large-0.json"),
        "missing_model_identity":lambda f:f.pop("propose-large/model.json"),
        "source_replacement":lambda f:f.update({"source.zip":b"not the frozen source"})}
    outcomes={}
    with tempfile.TemporaryDirectory(prefix="roho-screen-audit-attacks-") as tmp:
        for name,change in attacks.items():
            files=dict(original); change(files)
            candidate=Path(tmp)/(name+".zip")
            with zipfile.ZipFile(candidate,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for member,data in files.items():
                    z.writestr(member,data)
            try:
                audit(candidate)
            except (AssertionError,ValueError,KeyError,zipfile.BadZipFile):
                outcomes[name]="rejected"
            else:
                raise AssertionError("Attack escaped: "+name)
    return {"scope":"Six temporary mutations of the observed screen artifact; not exhaustive security validation",
        "attacks":outcomes,"original_unchanged":audit(path)["audit"]=="passed_completed"}


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    text=json.dumps(check(args.archive),indent=2)+'\n'
    if args.out:
        args.out.write_text(text)
    print(text,end='')
