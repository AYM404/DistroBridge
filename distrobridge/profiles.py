"""Profiles are data. They never contain native flags, command lines or scripts."""

from __future__ import annotations

import json
import os
from importlib.resources import files
from pathlib import Path

from .core import CATALOG, canonical, native_name, valid_name
from .host import BridgeError, Target, installed

PRESETS = json.loads(files("distrobridge").joinpath("presets.json").read_text(encoding="utf-8"))
LIMIT = 65536


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BridgeError(f"Duplicate profile field {key!r}.")
        result[key] = value
    return result


def load(name: str) -> list[str]:
    if name in PRESETS:
        return list(PRESETS[name])
    path = Path(name)
    if not path.is_file():
        raise BridgeError(f"No profile {name!r}. Use 'presets' or supply a JSON file.")
    with path.open("rb") as stream:
        payload = stream.read(LIMIT + 1)
    if len(payload) > LIMIT:
        raise BridgeError("Profile exceeds 64 KiB.")
    try:
        data = json.loads(payload.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (ValueError, RecursionError) as exc:
        raise BridgeError(f"Invalid JSON profile: {exc}") from exc
    if not isinstance(data, dict) or set(data) - {"version", "source", "apps"}:
        raise BridgeError("Expected a profile with only version, optional source and apps fields.")
    if type(data.get("version")) is not int or data["version"] != 1:
        raise BridgeError("Unsupported profile version. Expected version 1.")
    if not valid_name(data.get("source", "manual")):
        raise BridgeError("Invalid profile source name.")
    apps = data.get("apps")
    if not isinstance(apps, list) or not 1 <= len(apps) <= 512 or not all(map(valid_name, apps)):
        raise BridgeError("Expected 1 to 512 plain package names in apps.")
    return list(dict.fromkeys(apps))


def select(names: list[str], host: Target | None = None) -> tuple[list[str], int]:
    """Return portable names and the number of inventory items outside the catalog."""
    inventory = installed(host.manager) if host else set()
    ignored = len(inventory.difference(native_name(app, host) for app in CATALOG)) if host else 0
    if not names and host:
        names = [app for app in CATALOG if native_name(app, host) in inventory]
    selected = []
    errors = []
    for name in names:
        app = canonical(name)
        if not app:
            errors.append(f"{name!r} is outside the catalog")
        elif host and native_name(app, host) not in inventory:
            errors.append(f"{app} has no installed match on {host.name}")
        elif app not in selected:
            selected.append(app)
    if errors:
        raise BridgeError(". ".join(errors) + ". No profile written.")
    if not selected:
        raise BridgeError(f"No matching applications found ({ignored} outside the catalog). No profile written.")
    return selected, ignored


def write(path: Path, apps: list[str], source: str) -> None:
    if str(path) in PRESETS:
        raise BridgeError("That name is reserved for a preset. Use a filename ending in .json.")
    document = {"version": 1, "source": source, "apps": apps}
    if not 1 <= len(apps) <= 512 or len(json.dumps(document,indent=2).encode())+1>LIMIT:
        raise BridgeError("Profile exceeds 512 apps or 64 KiB.")
    try:
        with open(path, "x", encoding="utf-8", newline="\n",
                  opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
            json.dump(document, stream, indent=2)
            stream.write("\n")
    except FileExistsError as exc:
        raise BridgeError(f"{str(path)!r} already exists. Choose a new filename.") from exc


def export_parts(path: Path, apps: list[str], source: str) -> list[Path]:
    """Keep each independently importable part within the existing v1 limits."""
    chunks = [apps[i:i+480] for i in range(0,len(apps),480)] if len(apps)>512 else [apps]
    paths = [path]+[path.with_name(f"{path.stem}.part{i:03}{path.suffix}") for i in range(2,len(chunks)+1)]
    for dest in paths:
        if dest.exists():
            raise BridgeError(f"{str(dest)!r} already exists. Choose a new filename.")
    for dest,chunk in zip(paths,chunks):
        write(dest,chunk,source)
    return paths
