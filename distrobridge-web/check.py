"""Compare browser translations to the original planner, with no package execution."""
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
source = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(source.resolve()))
from distrobridge.core import REVERSE, VERBS, translate
from distrobridge.host import TARGETS, LOCAL_TARGETS, target_for, BridgeError

def check(distro: str) -> int:
    cases = []
    target = target_for(distro)
    lines = ["sudo apt install -y Git", "apt -q install --yes Git", "pacman -S --needed git",
             "apt install python3-dev", "apt install ffmpeg", "apt install git curl"]
    for manager,verbs in VERBS.items():
        for verb,action in verbs.items():
            names = (list(REVERSE[manager]) if distro in LOCAL_TARGETS else ["git","curl","python3","fd-find","firefox","python3-dev","build-essential","libssl-dev","libpq-dev"])+["nonexistentpkg"] if action in ("install","remove") else ["git"] if action=="search" else [""]
            lines.extend(f"{manager} {verb} {name}".strip() for name in names)
    for line in lines:
        try:
            result = translate(target,[line])
            cases.append([result.output,result.error_code])
        except BridgeError as error:
            cases.append(["",error.code])
    script = source/"distrobridge-web/engine.cjs"
    js = json.loads(subprocess.check_output(["node",str(script)],input=json.dumps([[line,distro] for line in lines]).encode()))
    assert len(js)==len(cases)
    for line, actual, expected in zip(lines,js,cases):
        assert actual[:2]==expected,(line,distro,actual,expected)
    return len(lines)


if __name__=="__main__":
    print(sum(check(d) for d in TARGETS),"translation checks passed",flush=True)
    subprocess.run([sys.executable,str(source/"tools/benchmark.py"),*sys.argv[1:]],check=True)
