"""Execute only fully reviewed, local plans. Keep native prompts and output attached."""

from __future__ import annotations

import os
import subprocess
import sys

from .core import Plan
from .host import BridgeError, detect, require


def execute(plan: Plan, yes: bool) -> int:
    if plan.blocked:
        raise BridgeError("Cannot execute a blocked plan.")
    if detect() != plan.target:
        raise BridgeError("The detected host does not match this plan. Generate a new plan.")
    changing = plan.action != "search"
    prefix = [require("sudo")] if changing and os.geteuid() != 0 else []
    commands = [prefix + [require(binary), *args] for binary, *args in plan.commands]
    if changing and not yes:
        if not sys.stdin.isatty():
            raise BridgeError("Confirmation needs a terminal. Review --dry-run before using --yes.")
        try:
            confirmed = input("  Apply this plan? [y/N] ").strip().lower() in ("y", "yes")
        except EOFError:
            confirmed = False
        if not confirmed:
            print("  Cancelled. No commands started.")
            return 3
    sys.stdout.flush()
    for index, command in enumerate(commands, start=1):
        result = subprocess.run(command)
        if result.returncode:
            print(f"Step {index}/{len(commands)} failed with status {result.returncode}. "
                  "Stopped. Check the native output above before retrying.", file=sys.stderr)
            return result.returncode if result.returncode > 0 else 128 - result.returncode
    return 0
