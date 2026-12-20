"""Audit 3.2.1 install directions against public x86-64 metadata, without installing anything.

Python 3.14+ for Zstandard. A cache directory is reusable. Start with an empty
directory to check a new snapshot. Never run a downloaded package or build file.
"""
import argparse
import csv
import gzip
import json
import lzma
import plistlib
import re
import tarfile
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree

from validate_catalog import fetch

ROOT = Path(__file__).resolve().parents[1]
ARCH = "https://geo.mirror.pkgbuild.com/"
UBUNTU = "https://archive.ubuntu.com/ubuntu/dists/"
FEDORA = "https://dl.fedoraproject.org/pub/fedora/linux/releases/44/Everything/x86_64/os/"
ALPINE = "https://dl-cdn.alpinelinux.org/alpine/v3.25/"
VOID = "https://repo-default.voidlinux.org/current/"
MS = "https://packages.microsoft.com/"
DOCKER = "https://download.docker.com/linux/"


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    def download(key, url):
        path = cache / key
        if not path.exists():
            print("Fetching", url, flush=True)
            path.write_bytes(fetch(url))
        return path

    def deb(key, url, unpack=lzma.decompress):
        raw = unpack(download(key, url).read_bytes())
        return {p.decode() for p in re.findall(rb"^Package: (\S+)", raw, re.M)}

    def rpm(key, base):
        from compression import zstd
        root = ElementTree.parse(download(key, base+"repodata/repomd.xml"))
        path = root.find(".//{*}data[@type='primary']/{*}location").get("href")
        if not path.startswith("repodata/"):
            raise ValueError("Unexpected RPM index path")
        data = download(key+".data", base+path).read_bytes()
        raw = zstd.decompress(data) if path.endswith(".zst") else gzip.decompress(data)
        packages = set()
        for block in raw.split(b'<package type="rpm">')[1:]:
            if b"<arch>i686" in block:
                continue
            packages.add(re.search(rb"<name>([^<]+)</name>",block)[1].decode())
            if b"<rpm:provides>" in block:
                provides = block.split(b"<rpm:provides>")[1].split(b"</rpm:provides>")[0]
                packages.update(x.decode() for x in re.findall(rb'<rpm:entry name="([\w+.-]+)"', provides))
        return packages

    with (ROOT/"distrobridge/installations.csv").open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    arch, contents = set(), {}
    inspect = {r["packages"].split()[0] for r in rows if r["file"]}
    for repo in ("core","extra","multilib","core-debug","extra-debug"):
        suffix = ".db" if repo.endswith("-debug") else ".files"
        path = download("debug.db" if repo=="core-debug" else repo+suffix,
                        f"{ARCH}{repo}/os/x86_64/{repo}{suffix}")
        keys = {}
        with tarfile.open(path, mode="r|*") as stream:
            for member in stream:
                directory, _, filename = member.name.rpartition("/")
                if filename=="desc":
                    package = stream.extractfile(member).read().split(b"%NAME%\n")[1].splitlines()[0].decode()
                    keys[directory] = package
                    arch.add(package)
                elif filename=="files" and keys.get(directory) in inspect:
                    contents[keys[directory]] = set(stream.extractfile(member).read().decode().splitlines())
    ubuntu = set()
    for section in ("main","universe"):
        ubuntu.update(deb(section+".xz", UBUNTU+f"noble/{section}/binary-amd64/Packages.xz"))
    docker = deb("docker",DOCKER+"ubuntu/dists/noble/stable/binary-amd64/Packages",bytes)
    microsoft = deb("ms",MS+"ubuntu/24.04/prod/dists/noble/main/binary-amd64/Packages.gz",gzip.decompress)
    apt = ubuntu | docker | microsoft | deb("debian.xz","https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz")
    apt |= deb("googledb","https://packages.cloud.google.com/apt/dists/cloud-sdk/main/binary-amd64/Packages",bytes)
    apt |= deb("yarn","https://dl.yarnpkg.com/debian/dists/stable/main/binary-amd64/Packages.gz",gzip.decompress)
    apt |= deb("nvidia","https://nvidia.github.io/libnvidia-container/stable/deb/amd64/Packages",bytes)
    apt |= deb("icu78",UBUNTU+"resolute/main/binary-amd64/Packages.xz")
    apt |= deb("jammy-universe",UBUNTU+"jammy/universe/binary-amd64/Packages.xz")
    apt |= deb("ddebs","https://ddebs.ubuntu.com/dists/noble/main/binary-amd64/Packages.xz")
    noble = lzma.decompress((cache/"main.xz").read_bytes())
    for virtual in ("libz-dev","qemu-kvm"):
        if re.search(rb"^Provides: .*?\b"+virtual.encode()+rb"\b",noble,re.M):
            apt.add(virtual)
    dnf = rpm("fedora.xml",FEDORA) | rpm("dockerfedora",DOCKER+"fedora/43/x86_64/stable/")
    dnf |= rpm("msfedora", MS+"rhel/9/prod/")
    apk = set()
    for section in ("main","community"):
        with tarfile.open(download(section+".apk",ALPINE+section+"/x86_64/APKINDEX.tar.gz"),ignore_zeros=True) as tar:
            index = tar.extractfile("APKINDEX").read().decode()
            apk.update(re.findall(r"^P:(\S+)",index,re.M))
            for providers in re.findall(r"^p:(.+)",index,re.M):
                apk.update(p.split("=")[0].removeprefix("cmd:") for p in providers.split())
    with tarfile.open(download("void",VOID+"x86_64-repodata")) as tar:
        void = plistlib.loads(tar.extractfile("index.plist").read())
    sources = dict(apt=apt, apk=apk, pacman=arch, dnf=dnf, xbps=void)
    failures = []
    for row in rows:
        name, packages = row["name"], row["packages"].split()
        if name not in sources[row["source"]]:
            failures.append("Unconfirmed source "+row["source"]+"/"+name)
        dest = arch if row["target"]=="pacman" else {"docker":docker,"microsoft":microsoft}.get(row["review"],ubuntu)
        missing = set(packages)-dest
        if missing:
            failures.append(name+" missing endpoints "+str(sorted(missing)))
        if row["file"] and row["file"] not in contents.get(packages[0],set()):
            failures.append(name+" missing evidence "+row["file"])
    rules = json.loads((ROOT/"distrobridge/rules/commands.json").read_bytes())
    names = {name for group in rules["aur"].values() for name in group.split()}
    names.add("msodbcsql")  # Explicit tools dependency alongside Driver 17.
    query = urlencode([("arg[]",name) for name in sorted(names)])
    records = json.loads(download("aur-verified-322","https://aur.archlinux.org/rpc/v5/info?"+query).read_bytes())
    by_name = {row["Name"]:row for row in records["results"]}
    if ("msodbcsql" not in by_name.get("mssql-tools",{}).get("Depends",[])
            or any(not by_name.get(key,{}).get("Version","").startswith(major)
                   for key,major in (("msodbcsql17","17."),("msodbcsql","18.")))):
        failures.append("Review Microsoft ODBC driver versions and SQL tools dependencies")
    current = {r["Name"] for r in records["results"] if not r.get("OutOfDate")}
    if names-current:
        failures.append("Missing or outdated AUR entries "+str(sorted(names-current)))
    if failures:
        raise SystemExit("\n".join(failures))
    print(len(rows),"install mappings,",sum(bool(r["file"]) for r in rows),
          "file checks,",len(names),"AUR entries verified. Transaction success was not tested.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,default=ROOT/"shots/install-indexes")
    verify(parser.parse_args().cache)
