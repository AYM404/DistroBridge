"""Generate offline package data from public repository metadata. Build host: Python 3.14+."""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re

from validate_catalog import fetch, names, lzma

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "distrobridge"
BASE = dict(apt="debian-13", dnf="fedora-44", pacman="arch", zypper="tumbleweed", apk="alpine-3.25")
SITES = dict(apt="https://deb.debian.org/debian/dists/stable/",dnf="https://dl.fedoraproject.org/pub/fedora/linux/releases/44/Everything/x86_64/os/",pacman="https://geo.mirror.pkgbuild.com/",zypper="https://download.opensuse.org/tumbleweed/repo/oss/",apk="https://dl-cdn.alpinelinux.org/alpine/latest-stable/")
ARCH_FILES = {"python":["/Python.h","/venv/__init__.py"],"postgresql-libs":["/libpq-fe.h","/bin/psql"],"openssh":["/bin/sshd"],"transmission-cli":["/bin/transmission-daemon"],"openssl":["/openssl/ssl.h"]}


def cached(cache: Path, key: str, url: str) -> bytes:
    path = cache/key
    if not path.exists():
        path.write_bytes(fetch(url))
    return path.read_bytes()


def indexes(cache: Path) -> dict[str,set[str]]:
    cache.mkdir(parents=True,exist_ok=True)
    result = {}
    for manager in BASE:
        path = cache/(manager+".json")
        if not path.exists():
            path.write_text(json.dumps(names(manager)))
        result[manager] = set(json.loads(path.read_bytes()))
    return result


def apt_release(cache: Path, release: str, suite: str) -> set[str]:
    deb = release=="debian-12"
    origin = "https://deb.debian.org/debian" if deb else "https://archive.ubuntu.com/ubuntu"
    result = set()
    for section in (["main"] if deb else ["main","universe","multiverse","restricted"]):
        key = release+("" if deb else "-"+section)+".json"
        path = cache/key
        if not path.exists():
            url = f"{origin}/dists/{suite}/{section}/binary-amd64/Packages.xz"
            path.write_text(json.dumps(sorted(set(re.findall(r"^Package: (\S+)",lzma.decompress(fetch(url)).decode(),re.M)))))
        result.update(json.loads(path.read_bytes()))
    return result


def main(cache: Path) -> None:
    idx = indexes(cache)
    for pkg, suffixes in ARCH_FILES.items():
        repo = "extra" if pkg in ("postgresql-libs","transmission-cli") else "core"
        url = f"https://archlinux.org/packages/{repo}/x86_64/{pkg}/files/json/"
        listing = json.loads(cached(cache,pkg+".files",url))["files"]
        for suffix in suffixes:
            if not any(f.endswith(suffix) for f in listing):
                raise ValueError(f"Missing Arch evidence for {pkg} {suffix}")
    pop = "https://popcon.debian.org/by_inst"
    top = [s.split()[1] for s in cached(cache,"popcon",pop).decode("latin1").splitlines() if re.match(r"^\d+\s",s)][:1500]
    assert len(set(top))==1500
    with (ROOT/"tools/curated.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        row.pop("verified",None)
    pinned = json.loads((OUT/"rules/versions.json").read_bytes())
    for row in rows:
        for manager,release in BASE.items():
            if row[manager]=="@":
                name = pinned[release][row["app"]]
                if name not in idx[manager]:
                    raise ValueError(f"{name} absent from {release}. Review versions.json.")
                row[manager] = name
    def actual(row, m):
        return row["app"] if row[m]=="=" else row[m]
    used = {m:{actual(row,m).lower() for row in rows} for m in BASE}
    used["apt"].update(["firefox-esr","chromium-browser"])
    reserved = {r["app"] for r in rows}
    matched = []
    for name in top:
        if name.lower() in used["apt"]:
            continue
        key = name if name not in reserved else "deb-"+name
        row = {"app":key,"apt":name if key!=name else "="}
        for m in list(BASE)[1:]:
            candidate = name
            if name.startswith("python3-") and m in ("pacman","apk"):
                candidate = ("python-" if m=="pacman" else "py3-")+name[8:]
            row[m] = "-"
            if candidate in idx[m] and candidate not in used[m]:
                row[m] = "=" if candidate==key else candidate
                used[m].add(candidate)
        matched.append(key)
        rows.append(row)
    releases = {v:idx[k] for k,v in BASE.items()}
    for key,suite in [("debian-12","bookworm"),("ubuntu-22.04","jammy"),("ubuntu-24.04","noble")]:
        releases[key] = apt_release(cache,key,suite)
    variants = json.loads((OUT/"variants.json").read_bytes())
    metadata = {}
    for key,packages in releases.items():
        manager = next((k for k,v in BASE.items() if v==key),"apt")
        overrides = dict(variants.get(key.split("-")[0],{}))
        missing = []
        for row in rows:
            app = row["app"]
            pkg = overrides.get(app,actual(row,manager))
            if pkg == "-":
                continue
            if pkg not in packages:
                alternative = {"libgtk-3-0":"libgtk-3-0t64","dnsutils":"bind9-dnsutils"}.get(app)
                if alternative in packages:
                    overrides[app] = alternative
                else:
                    missing.append(app)
            elif re.search(r"\d",pkg) or pkg=="zlib-ng-compat-devel":
                overrides[app] = pkg
        stamp = (manager if key in BASE.values() else key+("-main" if key.startswith("ubuntu") else ""))+".json"
        metadata[key] = dict(manager=manager,overrides=overrides,missing=missing,
            checked=datetime.fromtimestamp((cache/stamp).stat().st_mtime, timezone.utc).date().isoformat())
    with (OUT/"catalog.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=["app",*BASE],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    provenance = dict(generated=datetime.now(timezone.utc).isoformat(),sources=SITES,base=BASE,ranking=pop,
        ubuntu="https://archive.ubuntu.com/ubuntu/dists/{jammy,noble}/",bookworm="https://deb.debian.org/debian/dists/bookworm/main/",
        archFiles=ARCH_FILES,top=top,nameMatches=matched,releases=metadata)
    provenance["literalVersions"] = sorted({actual(row,m).lower() for row in rows for m in BASE if re.search(r"-\d+\.\d",actual(row,m))})
    (OUT/"rules/releases.json").write_text(json.dumps(provenance,indent=2)+"\n")
    print(len(rows),"portable names,",len(top),"popcon entries,",len(releases),"snapshots")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,default=ROOT/"shots/indexes")
    main(parser.parse_args().cache)
