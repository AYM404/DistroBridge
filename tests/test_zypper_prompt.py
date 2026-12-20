"""Exercise the smoke test's actual PTY handler against a simulated terminal."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(os.name == "posix", "requires a POSIX pseudo-terminal")
class ZypperPromptTests(unittest.TestCase):
    def test_confirm_only_transactions_after_terminal_flush(self):
        smoke = Path(__file__).resolve().parents[1] / "tools/container-smoke.sh"
        # Use only the function, without bootstrap or any real package operations.
        function = "apply_plan() {" + smoke.read_text().split("apply_plan() {", 1)[1].split("\n}", 1)[0] + "\n}"
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "distrobridge.py").write_text("""
import select, sys, termios, time
print("Trust this key? [y/n] (n): ", end="", flush=True)
assert not select.select([sys.stdin], [], [], 0.5)[0]
for default in ("y", "n"):
    print("Continue? [y/n/v/...? shows all options] (" + default + "): ", end="", flush=True)
    time.sleep(0.05)
    termios.tcflush(sys.stdin, termios.TCIFLUSH)
    assert select.select([sys.stdin], [], [], 2)[0]
    assert input() == "y"
""")
            subprocess.run(
                ["sh", "-ec", function + "\nID=opensuse-tumbleweed\napply_plan prompt-test"],
                cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, check=True, timeout=10,
            )
