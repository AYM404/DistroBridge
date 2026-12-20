"""Pure planning. Neither package managers nor a local Linux installation are needed."""

from __future__ import annotations

import csv
from functools import lru_cache
import json
import re
import shlex
from dataclasses import dataclass, replace
from importlib.resources import files

from .host import BridgeError, MANAGERS, Target, target_for, RELEASES, SNAPSHOTS, rules_file

from .grammar import RULES, fail, parse

COMMANDS = RULES["commands"]
VERBS = RULES["verbs"]
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9+._-]{0,126}")


def valid_name(name: str) -> bool:
    return isinstance(name, str) and bool(NAME.fullmatch(name))


def read_catalog() -> dict[str, dict[str, str]]:
    with files("distrobridge").joinpath("catalog.csv").open(encoding="utf-8") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["app", *MANAGERS]:
            raise BridgeError("Unexpected mapping table header.")
        data = {}
        for row in rows:
            key = row.pop("app")
            if not valid_name(key) or key in data or None in row:
                raise BridgeError(f"Invalid or duplicate app on catalog line {rows.line_num}.")
            data[key] = {}
            for manager, value in row.items():
                if value == "-":
                    continue
                name = key if value == "=" else value
                if not valid_name(name):
                    raise BridgeError(f"Invalid package on catalog line {rows.line_num}.")
                data[key][manager] = name
    return data


CATALOG = read_catalog()
VARIANTS = json.loads(files("distrobridge").joinpath("variants.json").read_text(encoding="utf-8"))
REVERSE = {manager: {} for manager in MANAGERS}
ALIASES = {}
for app, mapping in CATALOG.items():
    for manager, package in mapping.items():
        if package in REVERSE[manager]:
            raise BridgeError(f"Duplicate mapping for {manager}/{package}.")
        REVERSE[manager][package] = app
        ALIASES.setdefault(package, set()).add(app)

for distro, overrides in VARIANTS.items():
    manager = target_for(distro).manager
    for app, package in overrides.items():
        if app not in CATALOG or not valid_name(package) or package in REVERSE[manager]:
            raise BridgeError(f"Invalid or duplicate variant for {distro}/{app}.")
        REVERSE[manager][package] = app
        ALIASES.setdefault(package, set()).add(app)


VARIANTS["opensuse-tumbleweed"] = VARIANTS["tumbleweed"]
for family, names in {"apt":{"docker":"docker","steam":"steam","code":"vscode","vscode":"vscode","obs":"obs-studio","python-dev":"python-dev"},
                      "dnf":{"nodejs":"node","npm":"npm","wget":"wget","docker":"docker","code":"vscode"},
                      "pacman":{"visual-studio-code-bin":"vscode","vscode":"vscode"},
                      "zypper":{"nodejs":"node","npm":"npm","code":"vscode"}}.items():
    REVERSE[family].update(names)
for family, aliases in RULES["aliasPackages"].items():
    for app,package in aliases.items():
        REVERSE[family][package] = app
def load_installations() -> dict:
    """Only reviewed install directions. Never infer reverse or removal rules."""
    routes = {}
    with files("distrobridge").joinpath("installations.csv").open(encoding="utf8") as stream:
        for row in csv.DictReader(stream):
            source, name, target = row["source"], row["name"], row["target"]
            packages, review = row["packages"], row["review"]
            if (source not in (*MANAGERS, "xbps") or target not in ("pacman", "ubuntu")
                    or not valid_name(name) or not packages or not all(map(valid_name, packages.split()))
                    or review not in RULES["providerNotes"]):
                raise BridgeError(f"Invalid installation mapping for {source}/{name}")
            app = REVERSE.get(source, {}).get(name, name)
            if source == "apk" and name == "openssh-client":
                app = "ssh"
            if source in REVERSE:
                REVERSE[source][name] = app
            CATALOG.setdefault(app, {})
            dest = routes.setdefault(target, {})
            # The explicit formatter needs more than the generic manual reader.
            if source == "apk" and name == "mandoc":
                app = "apk:mandoc"
            if app in dest and dest[app] != (packages, review):
                raise BridgeError(f"Conflicting installation mapping for {target}/{app}")
            dest[app] = (packages, review)
    return routes


RULES["installRoutes"] = load_installations()


def install_route(app: str | None, target: Target):
    if target.name in ("arch", "pacman"):
        return RULES["installRoutes"]["pacman"].get(app)
    if target.name in ("ubuntu", "ubuntu-24.04"):
        return RULES["installRoutes"]["ubuntu"].get(app)
    return None


for lookup in REVERSE.values():
    for package, app in list(lookup.items()):
        lookup.setdefault(package.lower(),app)
FOLDED = {key.lower(): value for key,value in ALIASES.items()}


MATCHED = set(SNAPSHOTS["nameMatches"])
# Distinguish actual release changes from stable names like sqlite3.
# Generic destinations also need a check for explicitly version-bound mappings.
variable_names = {manager: set() for manager in MANAGERS}
for key, apps in rules_file("versions").items():
    variable_names[RELEASES[key]["manager"]].update(apps)
for key, snapshot in RELEASES.items():
    snapshot["missing"] = set(snapshot["missing"])
    manager = snapshot["manager"]
    series = key.split("-")[0]
    variants = VARIANTS.get(series, {})
    for app, name in snapshot["overrides"].items():
        if CATALOG[app].get(manager) != name:
            variable_names[manager].add(app)
        if name != variants.get(app, CATALOG[app].get(manager)) or key == "tumbleweed" and app in variants:
            variable_names.setdefault(series, set()).add(app)
RULES["variableNames"] = {key: sorted(names) for key, names in variable_names.items()}


def native_name(app: str, target: Target) -> str | None:
    if target.manager in RULES["extra"]:
        return RULES["extra"][target.manager].get(app)
    release = RELEASES.get(RULES["verifiedAliases"].get(target.name,target.name),{})
    if app in release.get("missing",()):
        return None
    if app in RULES["aliasPackages"].get(target.manager,{}):
        return RULES["aliasPackages"][target.manager][app]
    if app=="build-essential" and target.manager=="dnf":
        return RULES["groupDNF"]
    return release.get("overrides",{}).get(app, VARIANTS.get(target.name, {}).get(app, CATALOG[app].get(target.manager)))


def canonical(name: str, source: str | None = None) -> str | None:
    if source in RULES["extra"]:
        return name if name in CATALOG else None
    if source:
        return REVERSE[source].get(name.lower())
    name = name.lower()
    if name in CATALOG:
        return name
    matches = FOLDED.get(name, set())
    return next(iter(matches)) if len(matches) == 1 else None


@dataclass(frozen=True)
class Entry:
    requested: str
    app: str | None
    package: str | None
    issue: str = ""
    reason: str = ""


@dataclass(frozen=True)
class Plan:
    target: Target
    action: str
    entries: list[Entry]
    commands: list[list[str]]
    skipped: bool = False
    notes: tuple[str, ...] = ()

    output: str = ""
    error_code: str = ""
    actions: tuple[str, ...] = ()
    reason: str = ""

    @property
    def community(self) -> str:
        """Optional Arch preview. Never part of executable argv or exported scripts."""
        if self.target.name != "arch" or self.action != "install" or not self.blocked:
            return ""
        packages = []
        for entry in self.entries:
            value = entry.package or RULES["aur"].get(entry.requested)
            if not value:
                return ""
            packages.extend(value.split())
        if "msodbcsql17" in packages and "mssql-tools" in packages:
            packages.insert(packages.index("msodbcsql17")+1, "msodbcsql")
        return "paru -S " + " ".join(dict.fromkeys(packages)) if packages else ""

    @property
    def messages(self) -> dict[str,list[str]]:
        levels = {RULES["notes"][key]:level for level,keys in RULES["severity"].items() for key in keys}
        tiers = {"warn":[], "info":[], "routine":[]}
        guide = RULES["distros"].get(self.target.name,{}).get("note")
        if self.community:
            for entry in self.entries:
                caution = RULES["aurCautions"].get(entry.requested)
                if caution:
                    tiers["warn"].append(caution)
        for message in dict.fromkeys(self.notes):
            if message == RULES["notes"]["purge-install"]:
                continue  # Legacy raw note. Display the full transaction explanation.
            level=levels.get(message,"info")
            if message==RULES["matched"] or message==guide:
                level="routine"
            if message.startswith(("Verify ","Interpreting ")) or "bundled in" in message or message==RULES["bundleNote"]:
                level="warn"
            tiers[level].append(message)
        return tiers

    @property
    def unresolved(self) -> list[Entry]:
        return [entry for entry in self.entries if entry.issue]

    @property
    def blocked(self) -> bool:
        return not self.commands or (bool(self.unresolved) and not self.skipped)


@lru_cache(maxsize=2048)
def suggest(name: str, source: str | None) -> str:
    lookup = REVERSE.get(source, CATALOG)
    if len(name) > 48:
        return ""
    for i in range(1,len(name)):
        candidate = name[:i-1]+name[i]+name[i-1]+name[i+1:]
        if candidate != name and candidate in lookup:
            return candidate
    if len(name) >= 5:
        for candidate in lookup:
            if not candidate.startswith(name[:4]) or abs(len(candidate)-len(name))>1:
                continue
            short,long = sorted([candidate,name],key=len)
            if short == long:
                continue
            if len(short)==len(long) and sum(a!=b for a,b in zip(short,long))==1:
                return candidate
            if any(long[:i]+long[i+1:]==short for i in range(4,len(long))):
                return candidate
    return ""


def resolve(name: str, target: Target, source: str | None, allow_native: bool) -> Entry:
    if allow_native and name.startswith("native:"):
        package = name[7:]
        # Conservative subset. Exclude apt-get regex fallback and +/- action suffixes.
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,125}[A-Za-z0-9]|[A-Za-z0-9]", package):
            raise BridgeError(f"Invalid literal package {package!r}. Use letters, digits and internal - or _.")
        return Entry(name, None, package)
    if not valid_name(name):
        raise BridgeError(f"Invalid package name {name!r}. Flags, paths and shell syntax are unsupported.")
    app = canonical(name, source)
    if not app:
        url = RULES["vendors"].get(name)
        if url:
            return Entry(name, None, None, RULES["catalogMessages"]["third_party"].format(name=name)+"\n"+url, "third_party")
        message = RULES["diagnostics"].get(name)
        if not message and re.match(r"^(?:openjdk-[679]-|php5|python3\.[0-9]|nvidia-\d|oracle-java)", name):
            message = RULES["catalogMessages"]["obsolete"]
        if not message:
            manager = RULES["managers"].get(source,"the source repository")
            message = name+" "+RULES["catalogMessages"]["not_in_catalog"].replace("{manager}",manager)
            hint = suggest(name.lower(), source)
            if hint:
                message += f" Did you mean {hint}?"
        return Entry(name, None, None, message, "not_in_catalog")
    package = native_name(app, target)
    return Entry(name, app, package, "" if package else f"no {target.manager} mapping")


def plan(target: Target, action: str, names: list[str], *, source: str | None = None,
         skip: bool = False, allow_native: bool = False, reviewed: bool = False, typed: str = "") -> Plan:
    manager = target.manager
    templates = COMMANDS[manager].get(action)
    if not templates and reviewed and action in RULES["reviewed"].get(manager,{}):
        templates = [RULES["reviewed"][manager][action]]
    guide = RULES["distros"].get(target.name,{}).get("note","")
    if (not templates or action in RULES["limits"].get(target.name,[])) and not (action=="install" and manager=="special"):
        cause = "Standalone refresh on Arch risks a partial upgrade." if action=="refresh" and manager=="pacman" else RULES["notes"].get(action,"No supported target operation.")
        fail("NO_EQUIVALENT", f"{typed or 'This command'} has no exact equivalent on {target.name}. {cause}")
    if target.rolling_suse and action in ("update","full"):
        templates = ["zypper refresh", "zypper dup"]
    if skip and action != "install":
        raise BridgeError("Only installs and restores can skip unresolved packages.")
    entries = []
    args = []
    notes = []
    release = RELEASES.get(RULES["verifiedAliases"].get(target.name,target.name))
    if not release:
        notes.append(guide or RULES["matched"])
    if len(names)>512:
        fail("LIMIT","512 packages")
    if action in RULES["requiresNames"]:
        if not names:
            raise BridgeError(f"This command needs at least one package.")
        # APT's transitional HTTPS helper has no package to install on Arch.
        # A helper-only request must still be refused, never an empty install.
        if (source == "apt" and target.name in ("arch", "pacman") and action == "install"
                and "apt-transport-https" in names and len(set(names)) > 1):
            names = [name for name in names if name != "apt-transport-https"]
            notes.append(RULES["archHttps"])
        for name in dict.fromkeys(names):
            alias = RULES["installAliases"].get(source,{}).get(name) if action in ("install","upgrade-install") else None
            if alias:
                entry = replace(resolve(alias[0], target, None, False), requested=name)
                notes.append("Interpreting "+name+". "+alias[1])
            else:
                entry = resolve(name, target, source, allow_native and not source)
            key = "apk:mandoc" if source=="apk" and name=="mandoc" else entry.app
            route = install_route(key, target)
            if action in ("install","upgrade-install") and route:
                package, review = route
                entry = Entry(name, entry.app, package)
                reason = RULES["providerNotes"][review]
                if reason:
                    notes.append(f"Verify {package}. {reason}")
            packages = RULES["installSets"].get(manager,{}).get(entry.app)
            if packages:
                entry = (Entry(name,entry.app," ".join(packages)) if action in ("install","upgrade-install")
                         else Entry(name,entry.app,None,"This collection is split. Select individual packages explicitly."))
            if not entry.package and entry.app in RULES["gaps"].get(manager,{}):
                entry=Entry(name,entry.app,None,RULES["gaps"][manager][entry.app])
            bundle = RULES["bundles"].get(manager,{}).get(entry.app)
            if bundle:
                if action in ("install","upgrade-install","info"):
                    entry = Entry(name,entry.app,bundle)
                    notes.append(f"{name} is bundled in {bundle}.")
                else:
                    entry = Entry(name,entry.app,None,RULES["bundleNote"])
            if action in ("install", "remove") and source:
                routes = RULES["releaseInstalls" if action == "install" else "releaseRemovals"]
                dest = RULES["verifiedAliases"].get(target.name, target.name)
                provider = routes.get(dest, {}).get(source, {}).get(name)
                if provider:
                    entry = Entry(name, entry.app or name, provider)
                    if provider in RULES["routeChecks"]:
                        notes.append("Verify "+provider+". "+RULES["routeChecks"][provider])
            if not entry.package and entry.app and release and entry.app in release["missing"]:
                entry = Entry(name,entry.app,None,f"not in the {target.name} index snapshot", "absent_from_snapshot")
            if manager=="special" and entry.app:
                entry = Entry(name,entry.app,None,"no direct host install on "+target.name)
            if manager!="special" and (entry.app in MATCHED or not release):
                notes.append(RULES["matched"])
            scope = RULES["scopeChecks"].get(manager,{}).get(entry.app)
            if scope and entry.package and action in ("install","upgrade-install","reinstall"):
                notes.append(RULES["notes"][scope])
            if entry.app in RULES["notes"] and action in ('install','upgrade-install','reinstall'):
                notes.append(RULES["notes"][entry.app])
            if entry.app=="build-essential" and manager=="dnf" and action not in ("install","group-install"):
                fail("NO_EQUIVALENT","DNF development group removal or lookup needs an explicit group operation.")
            if entry.issue and entry.app in RULES["diagnostics"]:
                entry = replace(entry, issue=RULES["diagnostics"][entry.app])
            if entry.issue and target.name in ("ubuntu","ubuntu-24.04","arch"):
                hint = RULES["installHints"].get(name)
                if hint:
                    entry = replace(entry, issue=hint)
            if entry.issue and target.name == "arch" and action == "install" and name in RULES["aur"]:
                entry = replace(entry, issue=f'{RULES["aurOnly"]}: {RULES["aur"][name]}.')
            entries.append(entry)
            for package in (entry.package or "").split():
                if package not in args:
                    args.append(package)
        if not args:
            templates = []
    elif action == "search":
        if len(names) != 1 or not valid_name(names[0]):
            raise BridgeError("Search needs one plain keyword, for example 'python'.")
        app = canonical(names[0], source)
        package = native_name(app, target) if app and manager not in RULES["extra"] else None
        args = [package or names[0]]
        entries = [Entry(names[0], app, args[0])]
    elif names:
        fail("INVALID_ARGUMENT", f"This command does not take {names[0]}")
    if manager=="special":
        templates = []
    commands = [template.split() + args for template in templates]
    if action != "index-clean" and action in RULES["notes"]:
        notes.append(RULES["notes"][action])
    series = RULES["verifiedAliases"].get(target.name, target.name).split("-")[0]
    checks = variable_names.get(series, ()) if release else variable_names.get(manager, ())
    versions = list(dict.fromkeys(e.package for e in entries if e.package and e.app in checks))
    if versions:
        detail = (". Use python3.14 for these modules. The default python3 may differ."
                  if all(name.startswith("python314") for name in versions)
                  else " against the selected release.")
        notes.append("Verify " + ", ".join(versions) + detail)
    for entry in entries:
        if entry.requested=="firefox-esr" and entry.package=="firefox":
            notes.append("Verify the Firefox release channel. The destination package may not provide extended support.")
        if entry.requested in RULES["homonyms"] and entry.app:
            notes.append(f"Interpreting {entry.requested} as {'Docker Engine (docker.io)' if entry.requested=='docker' else entry.app}. Verify the intended application.")
    return Plan(target, action, entries, commands, skip and any(e.issue for e in entries), tuple(dict.fromkeys(notes)))


def translate(target: Target, tokens: list[str], *, interactive: bool = False, reviewed: bool = False) -> Plan:
    segments = parse(tokens, target.manager, reviewed)
    for seg in segments:
        if seg.action == "index-clean" and seg.action not in COMMANDS[target.manager]:
            return Plan(target, seg.action, [], [], notes=tuple(seg.notes), error_code="NO_EQUIVALENT",
                        actions=tuple(s.action for s in segments), reason=seg.notes[0])
    chained = any("&&" in tok for tok in tokens)
    entries, commands, notes = [], [], []
    output = ""
    for seg in segments:
        action = seg.action
        if seg.source == "apt" and "docker" in seg.names:
            if action in ("remove", "purge", "remove-deps", "recursive-remove"):
                fail("AMBIGUOUS_PACKAGE", "docker. Specify docker.io for Docker Engine.")

        result = plan(target, action, seg.names, source=seg.source, reviewed=reviewed, typed=" ".join(tokens).removeprefix("-- "))
        entries.extend(result.entries)
        notes.extend([*seg.notes, *result.notes])
        if action != "index-clean" and action in RULES["notes"]:
            notes.append(RULES["notes"][action])
        lines = []
        for argv in result.commands:
            if interactive and argv[0] in ("apt-get","apt-cache"):
                argv[0] = "apt"
                if argv[1] == "dist-upgrade":
                    argv[1] = "full-upgrade"
            pos = len(argv) - len({pkg for e in result.entries for pkg in (e.package or "").split()})
            argv[pos:pos] = [x for x in seg.options if x not in argv]
            commands.append(argv)
            lines.append(shlex.join(argv))
        if seg.refresh_first:
            if len(segments) != 1:
                fail("UNSUPPORTED_SYNTAX", "Use an explicit refresh in a chain.")
            refresh = ["apt" if interactive else "apt-get", "update"]
            commands.insert(0, refresh)
            output = shlex.join(refresh) + " && "
        if seg.before:
            output += " " + seg.before + " "
        if (chained or len(segments)>1) and len(lines)>1:
            joined = " && ".join(lines)
            output += "( "+joined+" )" if seg.before=="||" else joined
        else:
            output += "\n".join(lines)
    bad = next((e for e in entries if e.issue), None)
    code = ("UNKNOWN_PACKAGE" if not bad.app else "NO_EQUIVALENT") if bad else ""
    return Plan(target, segments[0].action if len(segments)==1 else "chain",
                entries, [] if bad else commands, False, tuple(dict.fromkeys(notes)), "" if bad else output, code,tuple(seg.action for seg in segments),bad.reason if bad else "")
