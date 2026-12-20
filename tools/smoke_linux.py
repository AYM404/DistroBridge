"""Read-only package checks against a real Linux host, run without sudo."""

import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    print("+ distrobridge", *args, flush=True)
    run = subprocess.run([sys.executable, "-B", "-m", "distrobridge", *args],
                         cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True)
    return run.stdout


if platform.system() != "Linux":
    raise SystemExit("This test requires Linux with a supported native package manager.")

print(cli("detect"))
with tempfile.TemporaryDirectory() as work:
    path = Path(work) / "snapshot.json"
    print(cli("export", str(path)))
    seen = set()
    for part in [path,*sorted(path.parent.glob("snapshot.part*.json"))]:
        apps = json.loads(part.read_text(encoding="utf-8"))["apps"]
        result = json.loads(cli("restore", str(part), "--json"))
        if not apps or result["blocked"] or not result["preview"] or len(result["entries"]) != len(apps):
            raise SystemExit("The installed inventory failed to round-trip.")
        assert not seen.intersection(apps)
        seen.update(apps)
    sys.path.insert(0,str(ROOT))
    from distrobridge.profiles import select
    from distrobridge.host import detect
    assert seen == set(select([],detect())[0])
    for name in ["ubuntu", "fedora", "arch", "tumbleweed", "alpine"]:
        result = json.loads(cli("restore", "web", "--target", name, "--json"))
        if result["blocked"] or not result["commands"]:
            raise SystemExit(f"Could not plan the web profile for {name}.")
print("Linux package inventory and restore previews passed. No installs or removals were run.")
