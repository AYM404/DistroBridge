import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from distrobridge import cli, host
from distrobridge.core import plan
from distrobridge.host import BridgeError, target_for
from distrobridge.runner import execute


def invoke(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        status = cli.main(list(args))
    return status, out.getvalue(), err.getvalue()


class CommandLineTests(unittest.TestCase):
    @patch("distrobridge.cli.execute")
    def test_wizard_preview(self,execute_plan):
        with patch("builtins.input",side_effect=["restore","terminal","arch"]):
            status,text,err=invoke("init")
            self.assertEqual(status,0,err)
            self.assertIn("pacman -S",text)
        execute_plan.assert_not_called()

    def test_completion(self):
        for shell in ("bash","zsh","fish"):
            status,text,err=invoke("completion",shell)
            self.assertEqual(status,0,err)
            self.assertIn("restore",text)

    @patch("distrobridge.cli.execute")
    @patch("distrobridge.cli.detect", return_value=target_for("ubuntu"))
    def test_no_preview_executes(self, detect, execute_plan):
        for argv in [
            ["install", "git", "--target", "ubuntu", "-y"],
            ["install", "git", "--dry-run", "-y"],
            ["restore", "terminal", "--target", "arch"],
            ["update", "--json"], ["search", "editor", "-n"],
            ["remove", "git", "--dry-run"], ["translate", "--to", "arch", "--", "apt", "install", "git"],
            ["demo"], ["catalog", "git"], ["presets"],
        ]:
            with self.subTest(argv=argv):
                code, text, errors = invoke(*argv)
                self.assertEqual(code, 0, errors)
                self.assertTrue(text)
        execute_plan.assert_not_called()

    @patch("distrobridge.cli.execute")
    @patch("distrobridge.cli.detect", return_value=target_for("ubuntu"))
    def test_blocked_returns_failure(self, detect, execute_plan):
        status, text, _ = invoke("install", "git", "unknown", "-y")
        self.assertEqual(status, 2)
        self.assertIn("BLOCKED", text)
        execute_plan.assert_not_called()

    def test_json(self):
        status, text, _ = invoke("restore", "web", "--json", "--target", "alpine")
        self.assertEqual(status, 0)
        result = json.loads(text)
        self.assertTrue(result["preview"])
        self.assertFalse(result["blocked"])
        self.assertIn("nodejs", result["commands"][0])
        self.assertEqual(result["target"]["manager"], "apk")

    def test_create_and_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = str(Path(folder) / "portable apps.json")
            self.assertEqual(invoke("create", filename, "python3-pip", "fd-find")[0], 0)
            status, text, _ = invoke("restore", filename, "--target", "arch")
            self.assertEqual(status, 0)
            self.assertIn("pacman -S --needed python-pip fd", text)

    @patch("distrobridge.host.platform.system", return_value="Windows")
    def test_no_linux_no_write(self, system):
        self.assertEqual(invoke("install", "git", "-y")[0], 2)
        self.assertIn("Linux", invoke("detect")[2])
        self.assertEqual(invoke("doctor", "--offline")[0], 1)


class ExecutionTests(unittest.TestCase):
    def stub(self, name, **kwargs):
        p = patch(name, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def setUp(self):
        self.target = target_for("ubuntu")
        self.detect = self.stub("distrobridge.runner.detect", return_value=self.target)
        self.stub("distrobridge.cli.detect", return_value=self.target)
        self.uid = self.stub("distrobridge.runner.os.geteuid", create=True, return_value=1000)
        self.require = self.stub("distrobridge.runner.require", side_effect=lambda x: "/usr/bin/" + x)
        self.run = self.stub("distrobridge.runner.subprocess.run",
                             return_value=subprocess.CompletedProcess([], 0))
        self.tty = self.stub("distrobridge.runner.sys.stdin.isatty", return_value=True)
        self.answer = self.stub("builtins.input", return_value="no")

    def test_decline(self):
        for answer in ("", "no", "n", "maybe"):
            self.answer.return_value = answer
            self.assertEqual(invoke("remove", "git")[0], 3)
        self.run.assert_not_called()

    def test_interactive_confirm(self):
        self.answer.return_value = "YES"
        self.assertEqual(invoke("install", "python")[0], 0)
        self.run.assert_called_once_with(["/usr/bin/sudo", "/usr/bin/apt-get", "install", "python3"])

    def test_noninteractive_needs_explicit_yes(self):
        self.tty.return_value = False
        self.assertEqual(invoke("install", "git")[0], 2)
        self.run.assert_not_called()
        self.assertEqual(invoke("install", "git", "--yes")[0], 0)
        self.run.assert_called_once_with(["/usr/bin/sudo", "/usr/bin/apt-get", "install", "git"])

    def test_root_skips_sudo(self):
        self.uid.return_value = 0
        self.assertEqual(invoke("remove", "git", "-y")[0], 0)
        self.run.assert_called_once_with(["/usr/bin/apt-get", "remove", "git"])

    def test_search_unprivileged(self):
        self.assertEqual(invoke("search", "editor")[0], 0)
        self.run.assert_called_once_with(["/usr/bin/apt-cache", "search", "editor"])
        self.answer.assert_not_called()

    def test_failure_stops_next_step(self):
        self.run.return_value = subprocess.CompletedProcess([], 100)
        status, _, err = invoke("update", "--yes")
        self.assertEqual(status, 100)
        self.assertIn("Step 1/2 failed", err)
        self.run.assert_called_once_with(["/usr/bin/sudo", "/usr/bin/apt-get", "update"])

    def test_missing_executable(self):
        self.require.side_effect = BridgeError("missing")
        self.assertEqual(invoke("update", "-y")[0], 2)
        self.run.assert_not_called()

    def test_host_mismatch_and_blocked(self):
        for result in [plan(target_for("arch"), "install", ["git"]),
                       plan(self.target, "install", ["unknown"])]:
            with self.assertRaises(BridgeError):
                execute(result, True)
        self.run.assert_not_called()


class DoctorTests(unittest.TestCase):
    @patch("distrobridge.host.os.geteuid", create=True, return_value=1000)
    @patch("distrobridge.host.detect", return_value=target_for("fedora"))
    @patch("distrobridge.host.executable", return_value=None)
    @patch("distrobridge.host.shutil.disk_usage")
    @patch("distrobridge.host.network", return_value=(False, "DNS failed"))
    def test_missing_tools_low_space_and_network(self, network, disk, executable, detect, uid):
        disk.return_value.free = 123
        code, text, _ = invoke("doctor")
        self.assertEqual(code, 1)
        for label in ("DNS failed", "free space", "Install dnf", "Install rpm", "sudo missing"):
            self.assertIn(label, text)
        invoke("doctor", "--offline")
        network.assert_called_once()

    @patch("distrobridge.host.socket.create_connection", side_effect=OSError("offline"))
    def test_offline(self, connection):
        ok, message = host.network("example.invalid")
        self.assertFalse(ok)
        self.assertIn("offline", message)
