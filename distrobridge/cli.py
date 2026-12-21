"""DistroBridge command line."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__, profiles, inventory, host as system
from .core import CATALOG, VARIANTS, Plan, plan, translate
from .host import RULES, BridgeError, MANAGERS, detect, diagnose, executable, target_for
from .runner import execute


def color(text: str, code: str) -> str:
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ or os.getenv("TERM") == "dumb":
        return text
    return f"\033[{code}m{text}\033[0m"


def heading(title: str) -> None:
    print("\n  " + color("DistroBridge", "1;36") + "  /  " + color(title, "1") + "\n")


def table(headers, rows):
    widths = [max(map(len, col)) for col in zip(headers, *rows)]

    def format_row(row):
        return "  " + "  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip()

    print(color(format_row(headers), "2"))
    for row in rows:
        print(format_row(row))
    print()


def show_plan(result: Plan, preview: bool, machine: bool, verbose: bool = False) -> None:
    if machine:
        print(json.dumps({**asdict(result), "messages": result.messages, "community": result.community, "preview": True, "blocked": result.blocked}, indent=2))
        return
    target = result.target
    label = "Preview" if preview else "Local"
    operation = result.action.replace("-", " ")
    heading(f"{label}  /  {operation} on {target.name} ({target.manager})")
    for level, messages in result.messages.items():
        for message in messages:
            if verbose or level=="warn" or message==RULES["notes"]["purge-scope"]:
                print(f"  [{level}] {message}")
    if result.entries:
        rows = [(e.requested, e.app or "-", e.package or "-", e.issue) for e in result.entries]
        table(["REQUEST", "PORTABLE", "NATIVE", "ISSUE" if result.unresolved else ""], rows)
    if result.blocked:
        detail = f"{len(result.unresolved)} unresolved. " if result.unresolved else ""
        print(color("  BLOCKED", "1;31") + "  " + detail + "No commands started.")
        if result.community:
            print("  "+RULES["aurNote"])
            print("  "+result.community)
        elif target.manager=="special":
            print("  See the distribution guide for the supported workflow.")
        elif result.commands and result.action == "install":
            print("  Review the issues, then use --skip-unresolved to install only mapped apps.")
        elif result.action == "install" and result.commands == []:
            print("  Resolve all missing names before copying an install command.")
        return
    if result.skipped:
        print(color(f"  Skipping {len(result.unresolved)} unresolved request(s).", "33"))
    if result.output:
        print("  " + color(result.output, "1;32"))
    for step, argv in enumerate([] if result.output else result.commands, start=1):
        print(f"  {step:>2}  " + color(shlex.join(argv), "1;32"))
    if result.action == "update" and target.rolling_suse:
        print("  Tumbleweed update performs a distribution upgrade to the next snapshot.")
    if preview:
        print("\n  Preview only. No commands started.")
    elif result.action != "search":
        print("\n  Changes run as root, using sudo when needed. Review native prompts too.")
    print()


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        prog="distrobridge", allow_abbrev=False,
        description="DistroBridge  /  Linux package management and portable app profiles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Try without Linux or administrative privileges
  distrobridge demo
  distrobridge translate --to arch -- apt install python3 fd-find
  distrobridge restore python --target fedora
  distrobridge catalog sqlite

Targets include debian, ubuntu, fedora, arch, leap, tumbleweed and alpine.
Use COMMAND --help for details. All --target and --json plans are previews.""",
    )
    root.add_argument("--version", action="version", version=f"DistroBridge {__version__}")
    sub = root.add_subparsers(dest="cmd", metavar="COMMAND")

    def command(name, description):
        child = sub.add_parser(name, help=description, description=description, allow_abbrev=False)
        child.add_argument("--verbose",action="store_true",help="include informational and routine notes")
        return child

    def options(p, *, change=True, skip=False):
        p.add_argument("--target", "--to", help="preview on another distro or manager (never executes)")
        p.add_argument("-n", "--dry-run", action="store_true", help="show commands without running them")
        p.add_argument("--json", action="store_true", help="print a JSON preview and exit")
        if change:
            p.add_argument("-y", "--yes", action="store_true", help="skip only DistroBridge's own prompt")
        if skip:
            p.add_argument("--skip-unresolved", action="store_true", help="omit unmapped entries after review")

    command("demo", "compare a development setup across five distributions")
    p = command("scan", "inspect installed packages locally without changing the system")
    p.add_argument("--json", action="store_true", help="emit only inventory JSON")
    p.add_argument("--manager", choices=inventory.SOURCES, help="inspect only this source")
    p.add_argument("--target",help="count packages mapped for restore on this destination")
    scope = p.add_mutually_exclusive_group()
    scope.add_argument("--apps-only", action="store_true", help="curated apps and tools, package metadata and Flatpak apps, excluding known dependencies")
    scope.add_argument("--all", action="store_true", help="show every row instead of the first 20")
    output = p.add_mutually_exclusive_group()
    output.add_argument("--export", type=Path, help="write a new inventory .json or .csv")
    output.add_argument("--profile", type=Path, help="write selected portable IDs to a new profile")
    p.add_argument("--select", nargs="+", help="portable IDs to include with --profile")
    command("init", "guide an inventory export, manual list or restore preview")
    command("completion", "print shell completion code").add_argument("shell",choices=["bash","zsh","fish"])
    command("detect", "identify the host distro and package manager").add_argument(
        "--json", action="store_true", help="print reported Linux system facts")
    command("doctor", "check executables, storage, privileges and connectivity").add_argument(
        "--offline", action="store_true", help="omit the network probe")
    command("catalog", "browse portable names and native equivalents").add_argument(
        "filter", nargs="?", default="", help="substring in any column")
    command("presets", "list reusable profiles")
    for name, description in [("install", "install one or more apps"), ("remove", "remove apps")]:
        p = command(name, description)
        p.add_argument("packages", nargs="+", help="portable name, known equivalent or native:NAME")
        options(p, skip=name == "install")
    p = command("search", "search the native repository by keyword")
    p.add_argument("keyword")
    options(p, change=False)
    options(command("update", "refresh metadata and upgrade installed packages"))
    options(command("refresh", "refresh repository metadata where independently supported"))
    p = command("translate", "preview a native command in another ecosystem")
    p.add_argument("--interactive", action="store_true", help="use apt instead of apt-get in previews")
    p.add_argument("--to", "--target", dest="target", required=True, help="destination distro or manager")
    p.add_argument("--json", action="store_true", help="print the plan as JSON")
    p.add_argument("native", nargs=argparse.REMAINDER, help="e.g. -- apt install python3 git")
    p = command("export", "save selected installed apps, or all catalog matches")
    p.add_argument("file", type=Path, help="new JSON file")
    p.add_argument("packages", nargs="*", help="optional selection to verify against installed packages")
    p = command("create", "write a profile without checking the current host")
    p.add_argument("file", type=Path, help="new JSON file")
    p.add_argument("packages", nargs="+", help="portable names or known equivalents")
    p = command("restore", "install the apps in a JSON file or preset")
    p.add_argument("profile", help="path to JSON or a name from 'presets'")
    options(p, skip=True)
    return root


def run(args) -> int:
    cmd = args.cmd
    if cmd == "scan":
        return scan_command(args)
    if cmd == "init":
        mode = input("Choose export, create or restore [restore] ").strip().lower() or "restore"
        if mode not in ("create","restore","export"):
            raise BridgeError("Choose export, create or restore.")
        path = input("Profile path [apps.json] ").strip() or "apps.json"
        if mode == "restore":
            target = input("Destination [ubuntu] ").strip() or "ubuntu"
            return main(["restore", "--target", target, "--", path])
        names = input("Packages separated by spaces (empty exports detected apps) ").split()
        return main([mode, "--", path, *names])
    if cmd == "completion":
        words = "demo detect scan doctor catalog presets install remove search refresh update translate export create restore init completion"
        print({"bash":f"complete -W '{words}' distrobridge",
               "zsh":f"compdef '_arguments \"1:command:({words})\"' distrobridge",
               "fish":f"complete -c distrobridge -f -n '__fish_use_subcommand' -a '{words}'"}[args.shell])
        return 0
    if cmd == "demo":
        heading("One profile, five destinations")
        apps = ["git", "python", "pip", "fd", "sqlite"]
        print("  Apps    " + "  ".join(apps) + "\n")
        for name in ["ubuntu", "fedora", "arch", "leap", "alpine"]:
            result = plan(target_for(name), "install", apps)
            print(f"  {name:<10}" + color(shlex.join(result.commands[0]), "32"))
        print("\n  Preview only. Try 'restore python --target arch' for a full plan.\n")
        return 0
    if cmd == "catalog":
        rows = []
        variants = []
        for app, mapping in sorted(CATALOG.items()):
            overrides = [f"{distro}: {app} -> {items[app]}" for distro, items in VARIANTS.items() if app in items]
            for destination, routes in RULES["installRoutes"].items():
                if app in routes:
                    overrides.append(f"{destination} install: {app} -> {routes[app][0]}")
            if args.filter.lower() in " ".join([app, *mapping.values(), *overrides]).lower():
                rows.append([app, *(mapping.get(key, "-") for key in MANAGERS)])
                variants.extend(overrides)
        heading(f"{len(rows)} of {len(CATALOG)} apps")
        table(["APP", *(key.upper() for key in MANAGERS)], rows)
        for line in variants:
            print("  " + line)
        return 0 if rows else 1
    if cmd == "presets":
        heading("Reusable profiles")
        table(["PROFILE", "APPS"], [(name, "  ".join(apps)) for name, apps in profiles.PRESETS.items()])
        return 0
    if cmd == "detect":
        facts = system.system_info()
        if args.json:
            print(json.dumps(facts))
            return 0
        show_system(facts)
        if facts["id"] not in system.LOCAL_TARGETS or facts["manager"] not in MANAGERS:
            print("Native transactions unavailable. Use --target for previews.")
            return 0
        try:
            host = detect()
        except BridgeError:
            print("Native transactions unavailable. Use --target for previews.")
            return 0
        binary = MANAGERS[host.manager][0]
        path = executable(binary)
        print(f"{host.name} / {host.manager} / {path or 'missing ' + binary + ' (run doctor)'}")
        return 0 if path else 1
    if cmd == "doctor":
        heading("Host diagnostics" + (" (offline)" if args.offline else ""))
        checks = diagnose(args.offline)
        for label, ok, detail in checks:
            status = color(" OK ", "32") if ok else color("WARN", "33")
            print(f"  {status}  {label:<13} {detail}")
        print()
        return 0 if all(ok for _, ok, _ in checks) else 1
    if cmd in ("export", "create"):
        host = detect() if cmd == "export" else None
        apps, ignored = profiles.select(args.packages, host)
        paths = profiles.export_parts(args.file, apps, host.name if host else "manual")
        print(f"  Wrote {len(apps)} apps to " + ", ".join(repr(str(p)) for p in paths)+".")
        if len(paths)>1:
            print("  Transfer all parts. Review and restore each profile separately.")
        print("  " + ", ".join(apps))
        if host and not args.packages:
            print(f"  {ignored} installed names outside the catalog were omitted.")
        return 0

    target = target_for(args.target) if args.target else detect()
    if cmd == "translate":
        result = translate(target, args.native, interactive=args.interactive, reviewed=True)
        preview = True
    else:
        action = "install" if cmd == "restore" else cmd
        names = getattr(args, "packages", [])
        if cmd == "restore":
            names = profiles.load(args.profile)
        elif cmd == "search":
            names = [args.keyword]
        result = plan(target, action, names, skip=getattr(args, "skip_unresolved", False),
                      allow_native=cmd in ("install", "remove"))
        preview = args.dry_run or args.target is not None or args.json
    show_plan(result, preview, args.json, args.verbose)
    if result.blocked:
        return 2
    if preview:
        return 0
    return execute(result, getattr(args, "yes", False))


def scan_command(args):
    if args.export and args.export.suffix.lower() not in (".json", ".csv"):
        raise BridgeError("Use a new .json or .csv inventory filename.")
    if bool(args.profile) != bool(args.select):
        raise BridgeError("Use --profile FILE with --select PORTABLE_ID ...")
    destination = target_for(args.target) if args.target is not None else None
    details = {}
    report = inventory.scan(args.manager, details=details)
    rows = report["packages"]
    if args.apps_only:
        rows = report["packages"] = [r for r in rows if r["reason"] != "dependency" and
            inventory.kind(r) in ("desktop","tool")]
    eligible = {r["portable"] for r in rows if r["recognized"]}
    if destination:
        eligible = {app for app in eligible if inventory.portable(app, destination)}
    if args.export and report["sources"]:
        inventory.export(args.export, report)
    if args.profile:
        names = list(dict.fromkeys(args.select))
        if set(names) - eligible:
            raise BridgeError("Select only recognized IDs in the scan with a mapping for the chosen destination.")
        paths = profiles.export_parts(args.profile, names, "inventory")
        if not args.json:
            print("Saved", len(paths), "profile file(s).")
    if args.json:
        print(json.dumps(report))
    else:
        show_system(report["system"])
        heading(f"Inventory / {len(rows)} records" + (" / apps only" if args.apps_only else ""))
        print("  ".join(f"{k}: {sum(r['reason']==k for r in rows)}" for k in ("manual","dependency","unknown")))
        known = sum(r["recognized"] for r in rows)
        from collections import Counter
        kinds = Counter(map(inventory.kind,rows))
        print("  ".join(f"{k}: {kinds[k]}" for k in ("desktop","tool","library","system","unknown")))
        print(f"Recognized: {known}  Unmapped: {len(rows)-known}")
        if destination:
            mapped = sum(r["portable"] in eligible for r in rows)
            print(f"Portable to {destination.name}: {mapped} of {len(rows)} records ({len(eligible)} unique IDs)")
        print("  ".join(k + ": " + (str(sum(r["source"] == k for r in rows))
              if k in report["sources"] else "not scanned") for k in ("flatpak", "snap")))
        for warning in report["warnings"]:
            print("Warning:", warning)
        fields = ("name","version","architecture","source","reason","portable","category")
        table([s.upper() for s in fields], [[r[k] or "-" for k in fields]
              for r in (rows if args.all else rows[:20])])
        if not args.apps_only:
            for (source,name,version,_), metadata in list(details.items())[:None if args.all else 20]:
                for detail in sorted(metadata)[:10]:
                    print(f"  {source} / {name} {version or '-'} · {detail}")
        if len(rows) > 20 and not args.all:
            print("Showing 20 records. Use --all for the full list.")
        if args.export and report["sources"]:
            print("Inventory saved.")
    return 0 if report["sources"] else 1


def show_system(facts):
    heading("System")
    table(["FIELD", "VALUE"], [(k.replace("_", " ").title(), str(v or "unknown"))
                                for k, v in facts.items()])


def main(argv=None) -> int:
    args = None
    result = None
    try:
        root = parser()
        args = root.parse_args(argv)
        if not args.cmd:
            root.print_help()
            return 0
        result = run(args)
        sys.stdout.flush()
        return result
    except BrokenPipeError:
        # Prevent a second flush of the broken pipe during interpreter shutdown.
        with open(os.devnull, "w") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        return result if result is not None else (0 if args and args.cmd == "scan" else 1)
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted. Check the native transaction status before retrying.", file=sys.stderr)
        return 130
    except (BridgeError, OSError) as exc:
        code = getattr(exc,"code","IO_ERROR")
        if getattr(args,"json",False):
            print(json.dumps({"error_code":code,"message":str(exc),"preview":True,"blocked":True,"output":""}))
        else:
            print(f"distrobridge [{code}]: {exc}", file=sys.stderr)
        return 2
