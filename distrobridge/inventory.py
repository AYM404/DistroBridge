"""Offline inventory queries. No transaction runner or user-supplied arguments."""
import csv
from importlib.resources import files
import json
import os
from pathlib import Path
import re
import select
import subprocess
import time

from . import host
from .core import CATALOG, REVERSE
from .host import BridgeError

CONFIG = json.loads(files("distrobridge").joinpath("inventory.json").read_text(encoding="utf8"))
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
    "flatpak": ("flatpak", "list", "--app", "--columns=application,version,arch"),
    "snap": ("snap", "list", "--color=never", "--unicode=never"),
}
DATABASE = {"apk": "/lib/apk/db/installed", "world": "/etc/apk/world"}


def query(key):
    """Bound both wall time and bytes. Never propagate tool diagnostics into reports."""
    if key in DATABASE:
        with Path(DATABASE[key]).open("rb") as f:
            data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError
        return data.decode("utf8")
    binary, *args = COMMANDS[key]
    path = host.executable(binary)
    if not path:
        raise FileNotFoundError
    env = {"PATH": host.SYSTEM_PATH, "LC_ALL": "C", "HOME": "/nonexistent"}
    if key == "flatpak":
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


def records(source, text, marks):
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
        elif source in ("flatpak", "rpm", "dnf", "zypper") and len(parts) == 3:
            name, version, arch = parts
            if source != "flatpak":
                version = version.removeprefix("0:")
        else:
            yield None
            continue
        yield name, version, arch, reason, section.rsplit("/",1)[-1]


def clean(value):
    return value if value and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9~+_.:@%-]{0,159}", value) else None


def scan(manager=None):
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
            return query(key)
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
        mapping = CONFIG["stores"].get(source, REVERSE.get(source, {}))
        bad = duplicates = redacted = 0
        for row in records(source, raw, marks):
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
            app = mapping.get(name)
            if app not in CATALOG:
                app = None
            category = CATEGORIES.get(app, UNKNOWN)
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
