import contextlib
import csv
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from distrobridge import cli, host, profiles, inventory


def invoke(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = cli.main(list(args))
        except SystemExit as exc:
            rc = exc.code
    return rc, out.getvalue(), err.getvalue()


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.inv = inventory
        self.enter = contextlib.ExitStack()
        self.addCleanup(self.enter.close)
        self.tmp = Path(self.enter.enter_context(tempfile.TemporaryDirectory()))
        self.system_info = host.system_info
        self.enter.enter_context(patch.object(host, "system_info", return_value=host.system_info(
            {"ID":"debian"}, "x86_64", "6.1", "", False)))
        self.execute = self.enter.enter_context(patch.object(cli, "execute", side_effect=AssertionError))
        self.original = self.inv.query
        self.query = self.enter.enter_context(patch.object(self.inv, "query"))
        self.query.side_effect = lambda key: {
            "apt":"installed\tgit\t1:2.4\tamd64\tvcs\ninstalled\tlocal-app\t2\tamd64\tmisc\n"
                  "installed\tlibdemo\t1\tamd64\tlibs\nconfig-files\tgone\t1\tamd64\tmisc\n",
            "auto":"local-app\n", "flatpak":"org.mozilla.firefox\t131.0\tx86_64\n",
            "snap":"Name Version Rev Tracking Publisher Notes\nhello 2 1 latest/stable private -\n"
        }[key]

    def test_json_counts_mapping_and_reasons(self):
        rc, text, err = invoke("scan", "--json")
        self.assertEqual((rc,err), (0,""))
        data = json.loads(text)
        self.assertEqual(len(data["packages"]), 5)
        git, local, lib, firefox, snap = data["packages"]
        self.assertEqual((git["version"], git["architecture"], git["portable"], git["reason"]),
                         ("1:2.4", "amd64", "git", "manual"))
        self.assertEqual(lib["category"], "Libraries and dependencies")
        self.assertEqual(local["reason"], "dependency")
        self.assertIsNone(local["portable"])
        self.assertEqual(firefox["portable"], "firefox")
        self.assertEqual(snap["reason"], "unknown")
        self.assertNotIn("private", text)
        self.assertNotIn("\x1b", text)
        self.assertIn("local-app", invoke("scan", "--all")[1])
        self.assertNotIn("libdemo", invoke("scan", "--apps-only")[1])

    def test_filter_and_validation(self):
        self.assertIn("scan", invoke("scan", "--help")[1])
        data = json.loads(invoke("scan", "--json", "--manager", "flatpak")[1])
        self.assertEqual([x["name"] for x in data["packages"]], ["org.mozilla.firefox"])
        self.query.assert_called_once_with("flatpak")
        for args in [("--manager","shell"),("--apps-only","--all"),("--export","bad.exe")]:
            self.assertEqual(invoke("scan",*args)[0],2)
        for shell in ["bash","fish","zsh"]:
            self.assertIn("scan",invoke("completion",shell)[1])

    def test_other_managers(self):
        for manager, row, reason in [
            ("pacman","Name : git\nVersion : 2.1\nArchitecture : x86_64\nInstall Reason : Explicitly installed\n","manual"),
            ("dnf","git\t2.1\tx86_64\n","unknown"),("zypper","git\t2.1\tx86_64\n","unknown"),
            ("apk","P:git\nV:2.1\nA:x86_64\n","manual")]:
            with self.subTest(manager=manager):
                self.query.side_effect = lambda k: "git=2.1\n" if k=="world" else row
                data = self.inv.scan(manager)
                item, = data["packages"]
                self.assertEqual([item[k] for k in ("name","version","architecture","reason","source")],
                                 ["git","2.1","x86_64",reason,manager])

    def test_partial_and_malformed(self):
        self.query.side_effect = ["installed\tgit\t1\tamd64\tvcs\n"*2+"bad\n",
                                  OSError("private"), TimeoutError(), FileNotFoundError()]
        data = self.inv.scan()
        self.assertEqual(len(data["packages"]),1)
        self.assertEqual(data["packages"][0]["reason"],"unknown")
        self.assertGreaterEqual(len(data["warnings"]),4)
        self.assertNotIn("private",json.dumps(data))
        self.query.side_effect = lambda k: ""
        self.assertEqual(self.inv.scan("flatpak")["packages"],[])
        with patch.object(host, "system_info", return_value={"manager":None}):
            self.assertTrue(self.inv.scan()["warnings"])

    def test_files_do_not_overwrite_or_restore(self):
        for ext in ("json", "csv"):
            dest = self.tmp / ("scan."+ext)
            self.assertEqual(invoke("scan","--export",str(dest))[0],0)
            before = dest.read_bytes()
            self.assertEqual(invoke("scan","--export",str(dest))[0],2)
            self.assertEqual(dest.read_bytes(),before)
            if ext=="json":
                self.assertEqual(json.loads(before)["kind"],"distrobridge.inventory")
                with self.assertRaises(host.BridgeError):
                    profiles.load(str(dest))
            else:
                self.assertEqual(len(list(csv.DictReader(io.StringIO(before.decode())))),5)

    def test_profiles_only_include_selected_matches(self):
        dest = self.tmp/"profile.json"
        self.assertEqual(invoke("scan","--profile",str(dest),"--select","firefox")[0],0)
        self.assertEqual(profiles.load(str(dest)),["firefox"])
        self.assertEqual(invoke("scan","--profile",str(self.tmp/"bad.json"),"--select","local-app")[0],2)
        self.assertFalse((self.tmp/"bad.json").exists())
        self.assertFalse(self.execute.called)


    def test_source_limits_and_unsafe_metadata(self):
        self.query.side_effect = lambda key: "git\t=HYPERLINK(1)\tamd64\nother\t1\tarm64\n"
        data = self.inv.scan("dnf")
        self.assertIsNone(data["packages"][0]["version"])
        self.assertTrue(data["warnings"])
        with patch.object(self.inv, "MAX_RECORDS", 1), self.assertRaises(host.BridgeError):
            self.inv.scan("dnf")

    def test_inventory_only_uses_explicit_sources(self):
        self.query.side_effect = lambda key: "git\t1\tx86_64\n"
        with self.assertRaises(host.BridgeError):
            self.inv.scan("apt;echo")
        self.query.assert_not_called()
        with patch.object(host,"system_info",return_value={"manager":"rpm-ostree"}):
            self.assertIn("rpm", self.inv.scan()["sources"])
        self.assertNotIn("rpm", self.inv.COMMANDS["apt"])

    def test_ambiguous_manual_marks_and_scan_filter(self):
        self.query.side_effect = ["installed\tgit\t1\tamd64\tvcs\n", "not valid\n"]
        self.assertEqual(self.inv.scan("apt")["packages"][0]["reason"], "unknown")
        self.assertTrue("scan" in invoke("completion","bash")[1])

    def test_query_allowlist(self):
        for key, args in self.inv.COMMANDS.items():
            self.assertIn(args[0], {"dpkg-query","apt-mark","pacman","rpm","flatpak","snap"})
            self.assertFalse(set(args) & {"install","remove","update","upgrade","sudo","refresh","-S"})
            with patch.object(host,"executable",return_value=None), self.assertRaises(FileNotFoundError):
                self.original(key)

    def test_bad_source_cannot_export(self):
        self.query.side_effect = lambda key: "bad row\n"
        dest = self.tmp / "bad.json"
        rc, text, _ = invoke("scan","--manager","dnf","--json","--export",str(dest))
        self.assertEqual(rc,1)
        self.assertFalse(dest.exists())
        self.assertEqual(json.loads(text)["sources"],[])

    def test_shared_rpm_names_only(self):
        self.query.side_effect = lambda key: "git\t0:2.1\tx86_64\nmy-own-rpm\t1\taarch64\n"
        rows = self.inv.scan("rpm")["packages"]
        self.assertEqual([r["portable"] for r in rows], ["git",None])

    def test_detect_preview_only_flavor(self):
        facts = self.system_info({"ID": "kubuntu"}, "", "", "", False)
        with patch.object(host, "system_info", return_value=facts), patch.object(cli, "detect", side_effect=AssertionError):
            rc, text, _ = invoke("detect")
            self.assertEqual(rc, 0)
            self.assertIn("Kubuntu", text)
            self.assertIn("previews", text)

    @unittest.skipUnless(os.name == "posix", "POSIX file permissions")
    def test_private_profile_parts(self):
        dest = self.tmp/"apps.json"
        for path in profiles.export_parts(dest, list(self.inv.CATALOG)[:513], "inventory"):
            self.assertEqual(path.stat().st_mode & 0o077,0)
            self.assertLessEqual(len(profiles.load(str(path))),512)
        dest = self.tmp/"private.json"
        self.assertEqual(invoke("scan","--export",str(dest))[0],0)
        self.assertEqual(dest.stat().st_mode & 0o077,0)

    def test_bounded_reader_stops_and_reaps_failed_queries(self):
        with patch.object(host, "executable", return_value="/usr/bin/rpm"), \
             patch.object(inventory.subprocess, "Popen") as spawn, \
             patch.object(inventory.select, "select", return_value=([], [], [])) as wait:
            child = spawn.return_value.__enter__.return_value
            child.poll.return_value = None
            with self.assertRaises(TimeoutError):
                self.original("dnf")
            child.kill.assert_called_once()
            self.assertFalse(spawn.call_args.kwargs.get("shell", False))
            self.assertEqual(spawn.call_args.args[0], ["/usr/bin/rpm", *inventory.RPM[1:]])
            wait.return_value = ([child.stdout], [], [])
            with patch.object(inventory.os, "read", return_value=b"1234"), \
                 patch.object(inventory, "MAX_BYTES", 3), self.assertRaises(ValueError):
                self.original("dnf")
            self.assertEqual(child.kill.call_count, 2)
