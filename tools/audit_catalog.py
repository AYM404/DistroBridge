"""Report exact, cross-family and common renamed candidates. Never auto-fill a gap."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
from build_catalog import ROOT, BASE, OUT, indexes


def audit(cache: Path, rust: Path | None) -> None:
    packages = indexes(cache)
    rules = json.loads((OUT/"rules/commands.json").read_bytes())
    with (OUT/"catalog.csv").open() as source:
        rows = list(csv.DictReader(source))
    for m in BASE:
        native = packages[m]
        lines = ["index\t"+"\t".join(sorted(native))]
        found = []
        count = 0
        for row in rows:
            if row[m]!="-":
                continue
            count += 1
            app = row["app"]
            names = {app, *row.values(), "python-"+app, "py3-"+app, app.replace("-dev","-devel"),
                     app.replace("python3-","python-"),app.replace("python3-","py3-"),
                     app.replace("-daemon","-cli"),rules["bundles"].get(m,{}).get(app,"")}
            candidates = sorted(names-{"","-","="})
            lines.append("\t".join(["gap",app,*candidates]))
            if not rust:
                found.extend(app+"\t"+x for x in candidates if x in native)
        if rust:
            found = subprocess.check_output([str(rust.resolve())],input="\n".join(lines).encode()).decode().splitlines()
        print(m,count,"gaps,",len(found),"candidates")
        for result in found:
            print(m+"\t"+result)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,default=ROOT/"shots/indexes")
    parser.add_argument("--rust",type=Path,help="Path to the compiled audit tool")
    args = parser.parse_args()
    audit(args.cache,args.rust)
