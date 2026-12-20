import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from distrobridge import profiles
from distrobridge.core import plan
from distrobridge.host import BridgeError, installed, target_for


class ProfileTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "apps.json"

    def test_export_ubuntu_restore_arch(self):
        host = target_for("ubuntu")
        with patch("distrobridge.profiles.installed", return_value={"git", "python3", "fd-find", "custom"}):
            apps, ignored = profiles.select(["python3", "git", "fd-find"], host)
        self.assertEqual(ignored, 1)
        profiles.write(self.path, apps, host.name)
        self.assertEqual(json.loads(self.path.read_text())["source"], "ubuntu")
        result = plan(target_for("arch"), "install", profiles.load(str(self.path)))
        self.assertEqual(result.commands, [["pacman", "-S", "--needed", "python", "git", "fd"]])

    def test_all_matches(self):
        with patch("distrobridge.profiles.installed", return_value={"py3-pip", "git", "custom"}):
            apps, ignored = profiles.select([], target_for("alpine"))
        self.assertEqual(set(apps), {"git", "pip"})
        self.assertEqual(ignored, 1)

    def test_missing_install_or_unknown_blocks_export(self):
        with patch("distrobridge.profiles.installed", return_value={"git"}):
            for names in [["git", "python"], ["unknown"]]:
                with self.assertRaises(BridgeError):
                    profiles.select(names, target_for("fedora"))

    def test_create_dedup_and_no_overwrite(self):
        apps, _ = profiles.select(["python", "python3"])
        self.assertEqual(apps, ["python"])
        profiles.write(self.path, apps, "manual")
        with self.assertRaises(BridgeError):
            profiles.write(self.path, ["git"], "manual")
        self.assertEqual(profiles.load(str(self.path)), apps)

    def test_bad_profiles(self):
        for payload in [
            "no", "[]", "{}", '{"version":true,"apps":["git"]}',
            '{"version":2,"apps":["git"]}', '{"version":1,"apps":[]}',
            '{"version":1,"apps":["git"],"postinstall":"anything"}',
            '{"version":1,"apps":[{"cmd":"git"}]}', '{"version":1,"apps":["native:foo"]}',
            '{"version":1,"apps":["--force"]}', '{"version":1,"apps":["git; echo"]}',
            '{"version":1,"version":1,"apps":["git"]}', " " * 65537,
        ]:
            self.path.write_text(payload)
            with self.subTest(payload=payload[:40]), self.assertRaises(BridgeError):
                profiles.load(str(self.path))

    def test_unknown_app_remains_visible(self):
        self.path.write_text('{"version":1,"apps":["nonexistent"]}')
        result = plan(target_for("fedora"), "install", profiles.load(str(self.path)))
        self.assertTrue(result.blocked)
        self.assertEqual(result.unresolved[0].requested, "nonexistent")


@patch("distrobridge.host.require", side_effect=lambda tool: "/usr/bin/" + tool)
@patch("distrobridge.host.subprocess.run")
class InventoryTests(unittest.TestCase):
    def test_alpine_busybox_tree_is_not_an_installed_tree_package(self, run, require):
        # Alpine restores /usr/bin/tree -> /bin/busybox after apk del tree.
        target = target_for("alpine")
        self.assertEqual(plan(target, "remove", ["tree"]).commands, [["apk", "del", "tree"]])
        with patch("shutil.which", return_value="/usr/bin/tree"):
            run.return_value = subprocess.CompletedProcess([], 0, "busybox\ntree\n")
            self.assertEqual(profiles.select(["tree"], target)[0], ["tree"])
            run.return_value = subprocess.CompletedProcess([], 0, "busybox\n")
            with self.assertRaises(BridgeError):
                profiles.select(["tree"], target)
        self.assertEqual(run.call_args.args[0], ["/usr/bin/apk", "info"])

    def test_dpkg_filter(self, run, require):
        run.return_value = subprocess.CompletedProcess([], 0, "installed\tgit\nconfig-files\tvim\n")
        self.assertEqual(installed("apt"), {"git"})
        self.assertIn(r"-f=${db:Status-Status}\t${Package}\n", run.call_args.args[0])

    def test_inventory(self, run, require):
        for key, tool in [("dnf", "rpm"), ("zypper", "rpm"), ("pacman", "pacman"), ("apk", "apk")]:
            run.return_value = subprocess.CompletedProcess([], 0, "git\nvim\ngit\n")
            self.assertEqual(installed(key), {"git", "vim"})
            require.assert_called_with(tool)

    def test_query_failure(self, run, require):
        run.return_value = subprocess.CompletedProcess([], 1, "git")
        with self.assertRaises(BridgeError):
            installed("apt")
        run.side_effect = subprocess.TimeoutExpired("rpm", 60)
        with self.assertRaises(BridgeError):
            installed("dnf")
