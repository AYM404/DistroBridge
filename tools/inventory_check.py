"""Unprivileged Linux inventory smoke and timings. Print aggregate results only."""
import csv
import json
import os
from pathlib import Path
import resource
from statistics import median
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from distrobridge import inventory as inv


def measure():
    start = time.perf_counter()
    with patch.object(inv.subprocess, "Popen", wraps=inv.subprocess.Popen) as calls:
        report = inv.scan()
    scanned = time.perf_counter()
    with tempfile.TemporaryDirectory() as work:
        doc, table = Path(work)/"scan.json", Path(work)/"scan.csv"
        inv.export(doc, report)
        saved = time.perf_counter()
        inv.export(table, report)
        end = time.perf_counter()
        assert json.loads(doc.read_bytes()) == report
        with table.open(encoding="utf8", newline="") as stream:
            assert len(list(csv.DictReader(stream))) == len(report["packages"])
        for path in (doc, table):
            assert not path.stat().st_mode & 0o077
    return report, (1000*(scanned-start),1000*(saved-scanned),1000*(end-saved),calls.call_count)


if __name__ == "__main__":
    if os.geteuid() == 0:
        raise SystemExit("Run as an ordinary Linux user")
    results = []
    for _ in range(3):
        report, sample = measure()
        results.append(sample)
    system = report["system"]
    print(system["id"], system["version"], system["manager"], report["sources"])
    if len(sys.argv) > 1:
        expected_id, expected_manager = sys.argv[1:]
        assert (system["id"],system["manager"]) == (expected_id,expected_manager)
        if expected_id != "arch":
            assert system["version"]
    assert system["architecture"] and system["manager"] in report["sources"]
    rows = report["packages"]
    native = [r for r in rows if r["source"] == system["manager"]]
    assert native and any(r["architecture"] and r["version"] and r["recognized"] for r in native)
    assert all(r["reason"] in ("manual","dependency","unknown") for r in rows)
    print("Reasons", {k:sum(r["reason"]==k for r in native) for k in ("manual","dependency","unknown")})
    if system["manager"] in ("apt","pacman","apk"):
        assert any(r["reason"] != "unknown" for r in native)
    for name, group in {
        "all": rows,
        "manual": [r for r in rows if r["reason"] == "manual"],
        "apps-only": [r for r in rows if r["reason"] != "dependency" and
                      (r["source"] == "flatpak" or r["category"] not in (inv.UNKNOWN,inv.LIBRARY))],
        "dependency or library": [r for r in rows if r["category"] == inv.LIBRARY or r["reason"] == "dependency"],
    }.items():
        print(name, sum(r["recognized"] for r in group), "/", len(group))
    print("Median scan/json/csv ms and subprocesses",*[round(median(v),2) for v in zip(*results)])
    print("Peak RSS KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
