"""Compare catalog entries with public x86_64 repository metadata. Never install packages."""
import argparse, csv, gzip, io, json, lzma, re, tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':'DistroBridge catalog check/2'}), timeout=45) as response:
        return response.read()

def rpm(repo):
    meta = ElementTree.fromstring(fetch(repo + "repodata/repomd.xml"))
    location = meta.find(".//{*}data[@type='primary']/{*}location").get("href")
    blob = fetch(repo + location)
    if location.endswith(".zst"):
        from compression import zstd
        raw = zstd.decompress(blob)
    elif location.endswith(".xz"):
        raw = lzma.decompress(blob)
    else:
        raw = gzip.decompress(blob)
    return set(re.findall(rb'<name>([^<>]+)</name>', raw))

def names(manager):
    result = set()
    if manager == "apt":
        for section in ('main','contrib','non-free'):
            raw = fetch(f'https://deb.debian.org/debian/dists/stable/{section}/binary-amd64/Packages.xz')
            result.update(re.findall(rb'^Package: (\S+)', lzma.decompress(raw), re.M))
    if manager == "apk":
        for section in ('main','community'):
            raw = fetch(f'https://dl-cdn.alpinelinux.org/alpine/latest-stable/{section}/x86_64/APKINDEX.tar.gz')
            with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz',ignore_zeros=True) as archive:
                result.update(re.findall(rb'^P:(\S+)',archive.extractfile('APKINDEX').read(),re.M))
    if manager == "pacman":
        for section in ('core','extra','multilib'):
            raw = fetch(f'https://geo.mirror.pkgbuild.com/{section}/os/x86_64/{section}.db')
            with tarfile.open(fileobj=io.BytesIO(raw),mode='r|*') as archive:
                for member in archive:
                    if member.name.endswith('/desc'):
                        result.add(archive.extractfile(member).read().split(b'%NAME%\n')[1].splitlines()[0])
    if manager == "dnf":
        result = rpm("https://dl.fedoraproject.org/pub/fedora/linux/releases/44/Everything/x86_64/os/")
    if manager == "zypper":
        result = rpm("https://download.opensuse.org/tumbleweed/repo/oss/")
    if len(result)<1000:
        raise ValueError('Incomplete package index')
    return sorted(n.decode() for n in result)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,help='Reuse or populate this directory of name lists')
    parser.add_argument('--manager', choices=['apt','apk','dnf','pacman','zypper'])
    args = parser.parse_args()
    if args.cache:
        args.cache.mkdir(exist_ok=True, parents=True)
    with (Path(__file__).resolve().parents[1]/'distrobridge/catalog.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    def check(manager):
        path = args.cache / (manager+'.json') if args.cache else None
        try:
            if path and path.exists():
                packages=set(json.loads(path.read_text()))
            else:
                packages=set(names(manager))
                if path:
                    path.write_text(json.dumps(sorted(packages)))
            base=Path(__file__).resolve().parents[1]/"distrobridge"/"rules"
            snapshots=json.loads((base/"releases.json").read_bytes())
            rules=json.loads((base/"commands.json").read_bytes())
            release=snapshots["releases"][snapshots["base"][manager]]
            overrides=release["overrides"]
            expected={overrides.get(r["app"],r["app"] if r[manager]=="=" else r[manager]) for r in rows if r["app"] not in release["missing"]} - {"-"}
            expected.update(rules["aliasPackages"].get(manager,{}).values())
            expected.update(rules["bundles"].get(manager,{}).values())
            missing=sorted(expected-packages)
            print(manager,len(packages),'index entries, absent:',', '.join(missing) or 'none',flush=True)
            return bool(missing)
        except Exception as error:
            print(manager, 'index unavailable:',error,flush=True)
            return True
    with ThreadPoolExecutor(3) as pool:
        raise SystemExit(int(any(list(pool.map(check,[args.manager] if args.manager else ['apt','apk','pacman','dnf','zypper'])))))
