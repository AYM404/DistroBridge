"""Check process boundaries using a tiny stand-in program, never a real system change."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Use the interpreter as the fake apt-get binary. Its first argument selects
# one of the temporary files in the test directory (install, update, upgrade).
DRIVER = """
import sys
from unittest.mock import patch
sys.path.insert(0, sys.argv.pop(1))
from distrobridge import cli, runner, host
target = host.target_for('debian')
with patch.object(cli, 'detect', return_value=target), \
     patch.object(runner, 'detect', return_value=target), \
     patch.object(runner, 'require', return_value=sys.executable), \
     patch.object(runner.os, 'geteuid', create=True, return_value=0):
    raise SystemExit(cli.main())
"""


class ProcessTests(unittest.TestCase):
    def simulate(self, *args):
        with tempfile.TemporaryDirectory() as directory:
            for name, code in [("install", 0), ("update", 42), ("upgrade", 0)]:
                (Path(directory) / name).write_text(
                    "import sys\nprint('STUB', *sys.argv)\n"
                    f"if {code}: print('fixture error', file=sys.stderr)\n"
                    f"sys.exit({code})\n", encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-I", "-B", "-c", DRIVER, str(ROOT), *args],
                cwd=directory, capture_output=True, text=True, timeout=30,
                env={**os.environ, "NO_COLOR": "1"},
            )

    def test_real_child_receives_resolved_argv(self):
        proc = self.simulate("install", "firefox", "python", "fd", "--yes")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("STUB install firefox-esr python3 fd-find", proc.stdout)

    def test_errors_propagate_and_stop(self):
        proc = self.simulate("update", "-y")
        self.assertEqual(proc.returncode, 42, proc.stderr)
        self.assertIn("fixture error", proc.stderr)
        self.assertIn("STUB update", proc.stdout)
        self.assertNotIn("STUB upgrade", proc.stdout)

    def test_dry_run_never_starts_child(self):
        proc = self.simulate("install", "git", "--dry-run", "--yes")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("STUB", proc.stdout)
