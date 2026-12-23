"""Offline receipt, raw-score, decision and table audit. Run in a fresh extraction."""
import hashlib, json, subprocess, sys, tempfile, shutil
from pathlib import Path
import os
root=Path(__file__).resolve().parent
os.chdir(root)
def ok(x,error):
    if not x:
        raise ValueError(error)
def run(*argv):
    print("+",*argv,flush=True)
    subprocess.run([sys.executable,*argv],check=True)
for f in ("SHA256SUMS","LOCK.sha256"):
    lines=Path(f).read_text().splitlines()
    for line in lines:
        hx,name=line.split(maxsplit=1)
        ok(hashlib.sha256(Path(name).read_bytes()).hexdigest()==hx,name+" differs")
    print(f,len(lines),"verified",flush=True)
run("-m","unittest","-v","test_study")
run("replay.py","results")
with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)/"audit"
    shutil.copytree("results",dest)
    run("analyze.py",str(dest))
    for name in ["accuracy.csv","contrasts.csv","cost.csv","cost_comparisons.csv","decision.csv","outcome.json"]:
        ok((dest/name).read_bytes()==(Path("results")/name).read_bytes(),"table mismatch: "+name)
print("All archived decisions, counts and analysis tables verified. This check uses the archived timing observations.")
