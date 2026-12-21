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


def check_inventory():
    from distrobridge.inventory import CATALOG, portable
    script = """
    const {inventoryPortable,data}=require('./distrobridge-web/engine.cjs')
    console.log(JSON.stringify(Object.fromEntries(Object.keys(data.targets).map(target=>
      [target,Object.keys(data.catalog).filter(app=>inventoryPortable(app,target))]))))
    """
    js = json.loads(subprocess.check_output(["node","-e",script],cwd=source))
    assert set(js)==set(TARGETS)
    for key in TARGETS:
        target = target_for(key)
        expected = {app for app in CATALOG if portable(app,target)}
        assert set(js[key])==expected, (key, set(js[key]) ^ expected)
    print(len(TARGETS)*len(CATALOG),"inventory destination checks passed",flush=True)


if __name__=="__main__":
    check_inventory()
    print(sum(check(d) for d in TARGETS),"translation checks passed",flush=True)
    subprocess.run([sys.executable,str(source/"tools/benchmark.py"),*sys.argv[1:]],check=True)
