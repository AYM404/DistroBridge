"""Host detection, package inventory and read-only diagnostics."""

from __future__ import annotations

import json
from importlib.resources import files
import os
import platform
import queue
import re
import shutil
import socket
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

MANAGERS = {
    "apt": ("apt-get", "apt-cache"),
    "dnf": ("dnf",),
    "pacman": ("pacman",),
    "zypper": ("zypper",),
    "apk": ("apk",),
}
FAMILIES = {
    "apt": "debian ubuntu linuxmint pop kali raspbian elementary zorin neon devuan",
    "dnf": "fedora centos rhel rocky almalinux ol",
    "pacman": "arch manjaro endeavouros garuda cachyos",
    "zypper": "opensuse opensuse-leap opensuse-tumbleweed leap tumbleweed",
    "apk": "alpine",
}
TARGETS = {name: key for key, names in FAMILIES.items() for name in names.split()}
TARGETS.update({key: key for key in MANAGERS})
LOCAL_TARGETS = TARGETS.copy()
def rules_file(name: str) -> dict:
    return json.loads(files("distrobridge").joinpath("rules").joinpath(name+".json").read_text(encoding="utf8"))


RULES = rules_file("commands")
SNAPSHOTS = rules_file("releases")
RELEASES = SNAPSHOTS["releases"]
RULES["literalVersions"] = sorted(set(SNAPSHOTS.get("literalVersions", [])) | set(RULES["literalVersions"]))
TARGETS.update({k:v["manager"] for k,v in {**RULES["distros"],**RELEASES}.items()})
INVENTORY = {
    "apt": ("dpkg-query", "-W", r"-f=${db:Status-Status}\t${Package}\n"),
    "dnf": ("rpm", "-qa", "--qf", r"%{NAME}\n"),
    "pacman": ("pacman", "-Qq"),
    "apk": ("apk", "info"),
}
INVENTORY["zypper"] = INVENTORY["dnf"]
MIRRORS = {
    "apt": "deb.debian.org",
    "dnf": "mirrors.fedoraproject.org",
    "pacman": "archlinux.org",
    "zypper": "download.opensuse.org",
    "apk": "dl-cdn.alpinelinux.org",
}
SYSTEM_PATH = "/usr/bin:/usr/sbin:/bin:/sbin"

# These describe a system only. They must never expand permission to run transactions.
FLAVORS = {"kubuntu", "lubuntu", "xubuntu", "ubuntu-mate", "ubuntu-budgie", "ubuntu-studio",
           "silverblue", "fedora-coreos"}
BASES = {"apt": "debian", "pacman": "arch", "apk": "alpine", "zypper": "suse",
         "dnf": "fedora", "ostree": "fedora", "xbps": "void", "emerge": "gentoo"}


def derivative_manager(like):
    """Require both a known lineage and local evidence before choosing a reader."""
    databases = {"apt": ("/var/lib/dpkg/status", "dpkg-query"),
                 "pacman": ("/var/lib/pacman/local/ALPM_DB_VERSION", "pacman"),
                 "apk": ("/lib/apk/db/installed", None),
                 "dnf": ("/usr/lib/sysimage/rpm/rpmdb.sqlite", "dnf"),
                 "zypper": ("/usr/lib/sysimage/rpm/rpmdb.sqlite", "zypper")}
    candidates = {TARGETS.get(k) for k in like}
    matches = [m for m, (path, tool) in databases.items() if m in candidates and
               Path(path).is_file() and (not tool or executable(tool))]
    return matches[0] if len(matches) == 1 else None


def system_info(release=None, architecture=None, kernel=None, desktop=None, container=None):
    local = release is None
    if release is None:
        if platform.system() != "Linux":
            raise BridgeError("System inventory requires Linux.")
        try:
            release = platform.freedesktop_os_release()
        except (OSError, ValueError):
            release = {}
        architecture, kernel = platform.machine(), platform.release()
        desktop = os.getenv("XDG_CURRENT_DESKTOP")
        container = any(Path(p).is_file() for p in
                        ("/.dockerenv", "/run/.containerenv", "/run/systemd/container"))

    def field(value, *, label=False):
        checked = value.replace("GNU/Linux", "") if label and value else value
        if value and len(value) <= 160 and value.isprintable() and not re.search(r"[<>@/\\]", checked):
            return value.strip() or None
        return None

    distro = field(release.get("ID"))
    name = field(release.get("NAME"), label=True)
    if distro == "linux":  # platform's fallback when ID is absent
        distro = None
    variant = field(release.get("VARIANT_ID"))
    flavor = field(release.get("VARIANT")) or variant
    if not flavor and distro in FLAVORS:
        flavor = RULES["distros"][distro]["name"]
    manager = TARGETS.get(distro)
    if manager in ("special", "flatpak", "brew"):
        manager = None
    if manager == "ostree" or distro == "bazzite" or (distro == "fedora" and
            variant in ("silverblue", "kinoite", "coreos", "sericea", "onyx", "sway-atomic", "budgie-atomic")):
        manager = "rpm-ostree"
    like = (field(release.get("ID_LIKE")) or "").split()
    if local and distro not in TARGETS and like:
        manager = derivative_manager(like)
    if local and manager == "dnf" and Path("/run/ostree-booted").exists():
        manager = "rpm-ostree" if executable("rpm-ostree") else None
    sessions = ("GNOME", "KDE", "Plasma", "XFCE", "LXQt", "LXDE", "MATE", "Cinnamon",
                "X-Cinnamon", "Unity", "Pantheon", "Budgie", "COSMIC", "Sway", "Hyprland",
                "i3", "Deepin", "Enlightenment", "Openbox", "Wayfire")
    allowed = {s.lower():s for s in sessions}
    tokens = (desktop or "").lower().split(":")
    desktop = None
    if all(t in allowed or t in ("ubuntu", distro) or t in FLAVORS for t in tokens):
        desktop = next((allowed[t] for t in tokens if t in allowed), None)
    family = next((BASES[TARGETS[k]] for k in [distro, *like] if TARGETS.get(k) in BASES),
                  like[0] if like else None)
    return dict(id=distro, name=name, version=field(release.get("VERSION_ID")) or field(release.get("VERSION")),
                family=family, manager=manager, flavor=flavor, variant_id=variant,
                architecture=field(architecture), kernel=field(kernel), desktop=field(desktop),
                wsl=True if re.search(r"microsoft|\bwsl2?\b", kernel or "", re.I) else None,
                container=True if container else None)


class BridgeError(Exception):
    """An actionable error for the terminal."""

    def __init__(self, message: str, code: str = "INVALID_ARGUMENT"):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Target:
    name: str
    manager: str

    @property
    def rolling_suse(self) -> bool:
        return self.name in ("tumbleweed", "opensuse-tumbleweed")


def target_for(name: str) -> Target:
    key = name.lower()
    if key not in TARGETS:
        key = next((k for k,v in RULES["distros"].items()
                    if key in (v["name"].lower(),v["name"].lower().replace(" ","-"))),key)
    if key not in TARGETS:
        family = key.split("-")[0]
        releases = sorted(k for k in TARGETS if k.startswith(family+"-") and k[len(family)+1].isdigit())
        choices = ", ".join(releases or sorted(RELEASES))
        raise BridgeError(f"{name} is not a supported destination. Valid releases include {choices}.","UNSUPPORTED_TARGET")
    return Target(key, TARGETS[key])


def executable(binary: str) -> str | None:
    # Never resolve an executable from the working directory for sudo.
    if platform.system() != "Linux":
        return None
    return shutil.which(binary, path=SYSTEM_PATH)


def identify(release: dict[str, str]) -> Target:
    distro = release.get("ID", "").lower()
    family = release.get("ID_LIKE", "").lower().split()
    if (distro in TARGETS and distro not in LOCAL_TARGETS) or distro in ("talos","flatcar","steamos","vanillaos","bazzite","qubes","slax","clear-linux-os"):
        raise BridgeError(f"{distro} supports previews only. Use --target.")
    key = next((base for base in [distro, *family] if base in LOCAL_TARGETS), None)
    if key is None:
        raise BridgeError(f"Unsupported Linux distribution {distro!r}. Use --target for a preview.")
    if key in ("opensuse-tumbleweed", "tumbleweed"):
        return target_for(key)
    return Target(distro or key, TARGETS[key])


def detect() -> Target:
    if platform.system() != "Linux":
        raise BridgeError("Native operations need Linux. For a preview try --target fedora.")
    try:
        release = platform.freedesktop_os_release()
    except OSError as exc:
        raise BridgeError(f"Cannot read Linux os-release: {exc}. Use --target for a preview.") from exc
    if Path("/run/ostree-booted").exists() or Path("/usr/sbin/transactional-update").exists():
        raise BridgeError("Image-based or transactional hosts are unsupported. Use --target for previews.")
    return identify(release)


def require(binary: str) -> str:
    path = executable(binary)
    if not path:
        raise BridgeError(f"Cannot find {binary} in {SYSTEM_PATH}. Run 'doctor' to check this host.")
    return path


def installed(manager: str) -> set[str]:
    binary, *args = INVENTORY[manager]
    try:
        result = subprocess.run(
            [require(binary), *args], stdout=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace", timeout=60, env={**os.environ, "LC_ALL": "C"},
        )
    except subprocess.TimeoutExpired as exc:
        raise BridgeError(f"{binary} did not finish within 60 seconds. No profile written.") from exc
    if result.returncode:
        raise BridgeError(f"{binary} failed with exit code {result.returncode}. No profile written.")
    lines = result.stdout.splitlines()
    if manager == "apt":
        return {line.split("\t", 1)[1] for line in lines if line.startswith("installed\t")}
    return {line.strip() for line in lines if line.strip()}


def network(address: str) -> tuple[bool, str]:
    # The caller's deadline includes name resolution, which socket timeouts may exclude.
    result = queue.Queue()

    def check():
        try:
            with socket.create_connection((address, 443), timeout=3):
                result.put((True, f"TCP connection to {address}:443 succeeded"))
        except OSError as exc:
            result.put((False, f"{address}:443 unreachable ({exc}). Check DNS, proxy or connectivity."))

    threading.Thread(target=check, daemon=True).start()
    try:
        return result.get(timeout=4)
    except queue.Empty:
        return False, f"{address}:443 timed out. Check DNS, proxy or connectivity."


def diagnose(offline: bool) -> list[tuple[str, bool, str]]:
    checks = []
    try:
        host = detect()
    except BridgeError as exc:
        checks.append(("Host", False, str(exc)))
    else:
        checks.append(("Host", True, f"{host.name} / {host.manager}"))
        binaries = (*MANAGERS[host.manager], INVENTORY[host.manager][0])
        for binary in dict.fromkeys(binaries):
            path = executable(binary)
            checks.append((binary, bool(path), path or f"Install {binary} or repair the system PATH."))
        if os.geteuid() != 0:
            path = executable("sudo")
            checks.append(("Privileges", bool(path), path or "sudo missing. Use a root session for changes."))
        else:
            checks.append(("Privileges", True, "Running as root"))
        if not offline:
            checks.append(("Network", *network(MIRRORS[host.manager])))
    try:
        free = shutil.disk_usage("/").free / 1024**3
        advice = " (below 1 GiB, free space before upgrading)" if free < 1 else ""
        checks.append(("Storage", free >= 1, f"{free:.1f} GiB free on /{advice}"))
    except OSError as exc:
        checks.append(("Storage", False, f"Cannot check /: {exc}"))
    return checks
