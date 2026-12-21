"""Offline inventory queries. No transaction runner or user-supplied arguments."""
import csv
from importlib.resources import files
import json
import os
from pathlib import Path
import re
import select
import stat
from xml.etree import ElementTree
import subprocess
import time

from . import host
from .core import CATALOG, REVERSE, plan
from .host import BridgeError, RULES

CONFIG = json.loads(files("distrobridge").joinpath("inventory.json").read_text(encoding="utf8"))
for app, identifier in RULES["extra"]["flatpak"].items():
    CONFIG["stores"]["flatpak"].setdefault(identifier,app)
# Generic RPM has no distro-specific resolver. Require agreement on an exact native name.
CONFIG["stores"]["rpm"] = {row["dnf"]: app for app, row in CATALOG.items()
                           if "dnf" in row and row["dnf"] == row.get("zypper")}
CATEGORIES = {app: cat for cat, apps in CONFIG["categories"].items() for app in apps}
LIBRARY = "Libraries and dependencies"
UNKNOWN = "Other or unknown"
SOURCES = (*host.MANAGERS, "rpm", "flatpak", "snap")
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORDS = 50000
RPM = ("rpm", "-qa", "--qf", r"%{NAME}\t%{EPOCHNUM}:%{VERSION}-%{RELEASE}\t%{ARCH}\n")
COMMANDS = {
    "apt": ("dpkg-query", "-W", r"-f=${db:Status-Status}\t${Package}\t${Version}\t${Architecture}\t${Section}\n"),
    "auto": ("apt-mark", "-o", "Dir::Cache::pkgcache=", "-o", "Dir::Cache::srcpkgcache=", "showauto"),
    "dnf": RPM, "zypper": RPM, "rpm": RPM, "pacman": ("pacman", "-Qi"),
    "flatpak-basic": ("flatpak", "list", "--app", "--columns=application,version,arch"),
    "flatpak": ("flatpak", "list", "--app", "--columns=application,version,arch,branch,installation"),
    "snap": ("snap", "list", "--all", "--color=never", "--unicode=never"),
}
DATABASE = {"apk": "/lib/apk/db/installed", "world": "/etc/apk/world"}


def kind(row):
    app = row["portable"]
    if row["category"] == LIBRARY:
        return "library"
    if row["source"] == "flatpak" or app in CONFIG["desktop"]:
        return "desktop"
    if app in CONFIG["system"]:
        return "system"
    return "tool" if row["category"] != UNKNOWN else "unknown"


def portable(app, destination):
    """Match a single portable profile entry against the existing restore planner."""
    try:
        preview = plan(destination, "install", [app])
    except BridgeError:
        return False
    return not preview.blocked and bool(preview.commands)


def read_database(path):
    """Read only fixed absolute paths, refusing symlinks, FIFOs and devices."""
    safe = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    directory = safe | getattr(os, "O_DIRECTORY", 0)
    fd = os.open("/", directory)
    try:
        for part in Path(path).parts[1:-1]:
            child = os.open(part, directory, dir_fd=fd)
            os.close(fd)
            fd = child
        file_fd = os.open(Path(path).name, safe | getattr(os, "O_NONBLOCK", 0), dir_fd=fd)
        with os.fdopen(file_fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(file_fd).st_mode):
                raise ValueError
            content = stream.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                raise ValueError
            return content.decode("utf8")
    finally:
        os.close(fd)


def query(key):
    """Bound both wall time and bytes. Never propagate tool diagnostics into reports."""
    if key in DATABASE:
        return read_database(DATABASE[key])
    binary, *args = COMMANDS[key]
    return run_reader(binary, args)


def run_reader(binary, args):
    path = host.executable(binary)
    if not path:
        raise FileNotFoundError
    env = {"PATH": host.SYSTEM_PATH, "LC_ALL": "C", "HOME": "/nonexistent"}
    if binary == "flatpak":
        for name in ("HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR"):
            if os.environ.get(name):
                env[name] = os.environ[name]
    deadline = time.monotonic() + 30
    output = bytearray()
    with subprocess.Popen([path, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=env, cwd="/") as proc:
        try:
            while True:
                left = deadline - time.monotonic()
                if left <= 0 or not select.select([proc.stdout], [], [], left)[0]:
                    raise TimeoutError
                chunk = os.read(proc.stdout.fileno(), 65536)
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > MAX_BYTES:
                    raise ValueError
            if proc.wait(timeout=max(0, deadline - time.monotonic())):
                raise OSError
        finally:
            if proc.poll() is None:
                proc.kill()
    return output.decode("utf8")


def reason_index(key, text):
    """Use query tags, never infer user intent from absence in another set."""
    if key not in ("dnf4","dnf5"):
        return None
    index = {}
    for line in text.splitlines():
        fields = line.split("\t")
        if len(fields) != 3:
            return None
        name, arch, value = fields
        reason = {"user":"manual", "dependency":"dependency", "dep":"dependency",
                  "weak dependency":"dependency", "weak":"dependency"}.get(value.lower(), "unknown")
        pair = (name, arch)
        index[pair] = reason if index.get(pair,reason) == reason else "unknown"
    return index


def state_marks(data):
    if not isinstance(data,dict) or data.get("version") != "1.0" or not isinstance(data.get("packages"),dict):
        return None
    rows = []
    for key, info in data["packages"].items():
        name, _, arch = key.rpartition(".")
        if not clean(name) or not clean(arch) or not isinstance(info,dict):
            return None
        reason = info.get("reason")
        if not isinstance(reason,str) or not reason.isprintable():
            return None
        rows.append(f"{name}\t{arch}\t{reason}")
    return reason_index("dnf5","\n".join(rows))


def zypp_marks(text, reason):
    if "<!" in text:
        return None
    try:
        tree = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        return None
    if tree.tag != "stream" or tree.find(".//solvable-list") is None:
        return None
    return {(row.get("name"),row.get("arch")):reason for row in tree.iter("solvable")
            if row.get("kind") == "package" and row.get("name") and row.get("arch")}


def group_members(data):
    if not isinstance(data,dict) or data.get("version") != "1.0" or not isinstance(data.get("groups"),dict):
        return None
    members = set()
    for group in data["groups"].values():
        if not isinstance(group,dict) or not isinstance(group.get("packages"),list):
            return None
        for name in group["packages"]:
            if not isinstance(name,str) or not clean(name):
                return None
            members.add(name)
    return members


def can_isolate():
    return os.name == "posix" and os.geteuid() != 0 and bool(host.executable("bwrap"))


def isolated_query(key):
    # Manager front ends can log or create caches even for queries. Permit
    # them only in a read-only mount namespace with private scratch space.
    if not can_isolate():
        raise FileNotFoundError
    if key in ("dnf4","dnf5"):
        command = host.executable(key) or host.executable("dnf")
        options = ["--cacheonly", "--disablerepo=*", "--noplugins", "repoquery",
                   "--installed", "--queryformat", "%{name}\t%{arch}\t%{reason}"]
        if key == "dnf5":
            options[-1] += "\\n"
    else:
        command = host.executable("zypper")
        options = ["--non-interactive","--xmlout","--no-refresh","--disable-repositories",
                   "packages","--"+key]
    if not command:
        raise FileNotFoundError
    return run_reader("bwrap", ["--unshare-all","--die-with-parent","--ro-bind","/","/",
                                "--tmpfs","/tmp","--tmpfs","/run","--dev","/dev","--proc","/proc",
                                "--setenv","HOME","/tmp","--",command,*options])


def rpm_reasons(source):
    if source == "zypper":
        try:
            manual = zypp_marks(isolated_query("userinstalled"),"manual")
            auto = zypp_marks(isolated_query("autoinstalled"),"dependency")
            if manual is not None and auto is not None:
                return {**manual, **auto, **dict.fromkeys(manual.keys() & auto.keys(),"unknown")}
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
        # libzypp saves positive automatic marks by name. Absence alone
        # cannot prove a manual install when the list is stale or incomplete.
        names = read_database("/var/lib/zypp/AutoInstalled").splitlines()
        return {(name,None):"dependency" for name in names if clean(name)}
    command = host.executable("dnf")
    if not command:
        return {}
    key = "dnf5" if Path(command).resolve().name == "dnf5" else "dnf4"
    try:
        result = reason_index(key, isolated_query(key))
        if result:
            return result
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    if key == "dnf5":
        try:
            import tomllib
            root = "/usr/lib/sysimage/libdnf5/"
            marks = state_marks(tomllib.loads(read_database(root+"packages.toml")))
            if marks:
                grouped = group_members(tomllib.loads(read_database(root+"groups.toml")))
                if grouped is None:
                    return {}
                return {k:v for k,v in marks.items() if v=="manual" or k[0] not in grouped}
        except (ImportError, RecursionError, TypeError, AttributeError):
            pass
    return {}


def records(source, text, marks, details=None):
    """Yield name, version, architecture, reason, section. None marks a malformed row."""
    if source in ("pacman", "apk"):
        for block in re.split(r"\n\s*\n", text.strip()):
            if not block:
                continue
            fields = {}
            for line in block.splitlines():
                if line and not line[0].isspace() and ":" in line:
                    k, v = line.split(":", 1)
                    fields[k.strip()] = v.strip()
            if source == "pacman":
                reason = {"Explicitly installed": "manual", "Installed as a dependency for another package": "dependency"}.get(
                    fields.get("Install Reason"), "unknown")
                yield fields.get("Name",""), fields.get("Version"), fields.get("Architecture"), reason, ""
            else:
                name = fields.get("P","")
                reason = "manual" if marks and name in marks else "unknown"
                yield name, fields.get("V"), fields.get("A"), reason, ""
        return
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        reason, section = "unknown", ""
        if source == "apt" and len(parts) == 5:
            status, name, version, arch, section = parts
            if status != "installed":
                if status not in ("config-files", "not-installed"):
                    yield None
                continue
            if marks is not None:
                reason = "dependency" if name in marks or name+":"+arch in marks else "manual"
        elif source == "snap":
            cols = line.split()
            if cols[:2] == ["Name", "Version"]:
                continue
            if len(cols) < 3 or not re.fullmatch(r"x?\d+",cols[2]):
                yield None
                continue
            name, version, arch = cols[0], cols[1], None
            status = "unknown"
            if len(cols) >= 6:
                status = "disabled" if "disabled" in cols[-1].split(",") else "current"
            if details is not None and clean(name):
                channel = cols[3] if len(cols) >= 6 and re.fullmatch(r"[\w.-]{1,48}/(stable|candidate|beta|edge)",cols[3]) else "unknown"
                details.setdefault((source,name,clean(version),arch),set()).add(
                    f"rev {cols[2][:24]} · {channel} · {status}")
            if status == "disabled":
                continue
        elif source == "flatpak" and len(parts) == 5:
            name, version, arch, branch, scope = parts
            if details is not None and clean(name):
                scope = scope if scope in ("system","user") else "unknown"
                details.setdefault((source,name,clean(version),clean(arch)),set()).add(
                    f"{clean(branch) or 'unknown'} · {scope}")
        elif source in ("flatpak", "rpm", "dnf", "zypper") and len(parts) == 3:
            name, version, arch = parts
            if source != "flatpak":
                if name == "gpg-pubkey":
                    continue
                version = version.removeprefix("0:")
                if marks:
                    reason = marks.get((name,arch), marks.get((name,None),"unknown"))
        else:
            yield None
            continue
        yield name, version, arch, reason, section.rsplit("/",1)[-1]


def clean(value):
    return value if value and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9~+_.:@%-]{0,159}", value) else None


def scan(manager=None, *, details=None):
    system = host.system_info()
    warnings, items, sources, seen = [], [], [], set()
    native = system["manager"]
    if manager:
        requested = [manager]
    else:
        requested = ["flatpak", "snap"]
        if native in host.MANAGERS:
            requested.insert(0, native)
        elif native == "rpm-ostree":
            requested.insert(0, "rpm")
        else:
            warnings.append("Native inventory unsupported or unknown. Only additional sources checked.")

    def read(key):
        try:
            try:
                return query(key)
            except (TimeoutError, FileNotFoundError):
                raise
            except OSError:
                if key != "flatpak":
                    raise
                warnings.append("Flatpak detail query failed. Trying basic columns.")
                return query("flatpak-basic")
        except FileNotFoundError:
            message = "unavailable"
        except (TimeoutError, subprocess.TimeoutExpired):
            message = "timed out"
        except (ValueError, OSError):
            message = "failed or exceeded limits"
        warnings.append(key + " " + message)
        return None

    for source in requested:
        if source not in SOURCES:
            raise BridgeError("Unsupported inventory manager.")
        raw = read(source)
        if raw is None:
            continue
        start = len(items)
        marks = None
        if source in ("apt", "apk"):
            reasons = read("auto" if source == "apt" else "world")
            if reasons is not None:
                marks = {re.split(r"[@=<>~]", s)[0] for s in reasons.splitlines() if s}
                if not all(re.fullmatch(r"[a-zA-Z0-9+_.:-]+", s) for s in marks):
                    marks = None
                    warnings.append(source+" installation reasons incomplete")
        if source in ("dnf","zypper") and source == native and raw:
            try:
                marks = rpm_reasons(source)
            except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired):
                marks = None
            if not marks:
                warnings.append(source+" installation reasons unavailable")
        mapping = CONFIG["stores"].get(source, REVERSE.get(source, {}))
        bad = duplicates = redacted = 0
        for row in records(source, raw, marks, details):
            if not row or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9+_.@:-]{0,199}", row[0]):
                bad += 1
                continue
            name, version, arch, reason, section = row
            key = (source, name, clean(version), clean(arch))
            if (version and not key[2]) or (arch and not key[3]):
                redacted += 1
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            if len(seen) > MAX_RECORDS:
                raise BridgeError("Inventory exceeds 50,000 records. Scan one manager at a time.")
            alias = CONFIG["aliases"].get(source,{}).get(name)
            app = mapping.get(name) or alias
            if alias:
                warnings.append(f"{name} maps to {alias}. Build options can differ on the destination.")
            if name in CONFIG["ambiguous"].get(source, ()):
                warnings.append(f"{source}: ambiguous package {name} left unmapped")
                app = None
            if app not in CATALOG:
                app = None
            category = CATEGORIES.get(app, UNKNOWN)
            if category == UNKNOWN and section == "editors":
                category = "Productivity"
            if section in ("libs", "libdevel"):
                category = LIBRARY
            items.append(dict(source=source, name=name, version=key[2], architecture=key[3],
                              reason=reason, portable=app, recognized=bool(app), category=category))
        if bad:
            warnings.append(f"{source}: {bad} malformed or incomplete records skipped")
        if not bad or len(items) > start:
            sources.append(source)
        if duplicates:
            warnings.append(f"{source}: {duplicates} duplicate records merged")
        if redacted:
            warnings.append(f"{source}: {redacted} records with unusable version or architecture")
    warnings = list(dict.fromkeys(warnings))
    return dict(kind="distrobridge.inventory", version=1, system=system, sources=sources,
                packages=items, warnings=warnings)


def export(path, report):
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":"))
    if path.suffix.lower() == ".json" and len(payload.encode()) > MAX_BYTES:
        raise BridgeError("Inventory exceeds 16 MiB. Scan one manager at a time.")
    try:
        with open(path, "x", encoding="utf8", newline="", opener=lambda p,f: os.open(p,f,0o600)) as stream:
            if path.suffix.lower() == ".json":
                stream.write(payload)
            else:
                writer = csv.DictWriter(stream, fieldnames=["source", "name", "version", "architecture", "reason",
                                                            "portable", "recognized", "category"])
                writer.writeheader()
                writer.writerows(report["packages"])
    except FileExistsError:
        raise BridgeError("Export already exists. Choose another filename.") from None
