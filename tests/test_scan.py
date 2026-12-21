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

    def test_target_is_display_only_and_guards_selection(self):
        self.query.side_effect = lambda k: "" if k=="auto" else "".join(
            f"installed\t{name}\t1\tamd64\tmisc\n" for name in ("git","base-files","base-passwd"))
        cmd = ("scan","--manager","apt")
        args = (*cmd,"--target","arch")
        self.assertIn("Portable to arch: 1 of 3",invoke(*args)[1])
        self.assertEqual(invoke(*cmd,"--json"),invoke(*args,"--json"))
        dest = self.tmp/"profile.json"
        self.assertEqual(invoke(*args,"--profile",str(dest),"--select","base-files")[0],2)
        self.assertFalse(dest.exists())

    def test_curated_tools(self):
        names = "gcc clang nodejs nginx zsh code python3-pip docker.io".split()
        self.query.side_effect = ["".join(f"installed\t{n}\t1\tamd64\tutils\n" for n in
                                        [*names,"unknown","libabc"]), ""]
        rows = json.loads(invoke("scan","--manager","apt","--json","--apps-only")[1])["packages"]
        self.assertEqual([r["name"] for r in rows],names)
        self.assertIn("curated",invoke("scan","--help")[1])

    def test_rpm_key_is_not_software(self):
        for source in ("dnf","rpm","zypper"):
            self.query.side_effect = lambda k:"gpg-pubkey\t0:abc-1\t(none)\ngit\t0:1\tx86_64\n"
            result = inventory.scan(source)
            self.assertEqual([r["name"] for r in result["packages"]],["git"])
            self.assertFalse(any("unusable" in w for w in result["warnings"]))

    def test_closed_pipe(self):
        with patch("sys.stdout") as stream:
            stream.flush.side_effect = BrokenPipeError()
            with patch("os.dup2") as redirect:
                self.assertEqual(cli.main(["scan","--json"]),0)
                redirect.assert_called_once()

    def test_ambiguous_names_and_cli_metadata(self):
        self.query.side_effect = ["installed\tdocker\t1\tamd64\tx11\ninstalled\tcustom\t1\tamd64\teditors\n", ""]
        rows = inventory.scan("apt")["packages"]
        self.assertIsNone(rows[0]["portable"])
        self.assertEqual(rows[1]["category"],"Productivity")

    def test_zypp_explicit_lists(self):
        xml = '<stream><solvable-list><solvable name="git" arch="x86_64" kind="package"/></solvable-list></stream>'
        self.assertEqual(inventory.zypp_marks(xml,"manual"),{("git","x86_64"):"manual"})
        self.assertIsNone(inventory.zypp_marks("<bad","manual"))

    def test_dnf5_state(self):
        data = {"version":"1.0","packages":{"git.x86_64":{"reason":"user"},"foo.noarch":{"reason":"weak dependency"}}}
        self.assertEqual(inventory.state_marks(data),{("git","x86_64"):"manual",("foo","noarch"):"dependency"})

    def test_unsafe_db_path(self):
        with patch.object(inventory.os,"open",side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                inventory.read_database("/etc/apk/world")

    @unittest.skipUnless(os.name == "posix","Linux database paths")
    def test_reject_db_symlinks(self):
        path = self.tmp/"status"
        path.write_text("data")
        self.assertEqual(inventory.read_database(str(path)), "data")
        link = self.tmp/"link"
        link.symlink_to(path)
        with self.assertRaises(OSError):
            inventory.read_database(str(link))

    def test_store_aliases_and_native_variants(self):
        self.query.side_effect = ["org.kde.kate\t23\tx86_64\ncom.visualstudio.code\t1\tx86_64\n",
                                  "installed\tvim-nox\t1\tamd64\teditors\n",""]
        self.assertEqual([r["portable"] for r in inventory.scan("flatpak")["packages"]],["kate","vscode"])
        data = inventory.scan("apt")
        self.assertEqual(data["packages"][0]["portable"],"vim")
        self.assertIn("vim-nox",str(data["warnings"]))

    def test_classification_and_discovery(self):
        for source,app,category,kind in [
            ("flatpak",None,inventory.UNKNOWN,"desktop"),
            ("apt","firefox","Internet","desktop"),
            ("apt","clang","Development","tool"),
            ("apt",None,inventory.LIBRARY,"library"),
            ("apt","systemd",inventory.UNKNOWN,"system"),
            ("apt",None,inventory.UNKNOWN,"unknown")]:
            self.assertEqual(inventory.kind(dict(source=source,portable=app,category=category)),kind)

    def test_legacy_flatpak(self):
        self.query.side_effect = [OSError(), "org.mozilla.firefox\t131\tx86_64\n"]
        self.assertEqual(inventory.scan("flatpak")["packages"][0]["portable"],"firefox")

    def test_partial_zypp_xml(self):
        with patch.object(inventory,"isolated_query",side_effect=OSError), \
             patch.object(inventory,"read_database",return_value="git\n"), \
             patch.object(inventory.os,"name","posix"):
            self.assertEqual(inventory.rpm_reasons("zypper"),{("git",None):"dependency"})

    def test_foreign_source_cannot_mislabel_rpm(self):
        self.query.side_effect = lambda key: "git\t1\tx86_64\n"
        with patch.object(inventory,"rpm_reasons",return_value={("git","x86_64"):"manual"}):
            self.assertEqual(inventory.scan("dnf")["packages"][0]["reason"],"unknown")

    def test_dnf_query_dispatch(self):
        for family in ("dnf4","dnf5"):
            with patch.object(host,"system_info",return_value={"manager":"dnf"}), \
                 patch.object(host,"executable",return_value="/usr/bin/"+family), \
                 patch.object(inventory,"isolated_query",return_value="git\tx86_64\tUser\n") as query:
                self.query.side_effect = ["git\t1\tx86_64\n"]
                self.assertEqual(inventory.scan("dnf")["packages"][0]["reason"],"manual")
                query.assert_called_once_with(family)

    def test_csv_formula_safety(self):
        self.query.side_effect = ["bad\t+SUM\t@x\n=bad\t1\tx\ngit\t-1\tx\n"]
        path = self.tmp/"rows.csv"
        self.assertEqual(invoke("scan","--manager","rpm","--export",str(path))[0],0)
        with path.open() as f:
            for row in csv.reader(f):
                self.assertFalse(any(s.startswith(("=","+","-","@")) for s in row))

    def test_reason_metadata(self):
        for name, reason in [("user","manual"),("dependency","dependency"),
                             ("weak dependency","dependency"),("group","unknown"),
                             ("external","unknown"),("unrecognized","unknown")]:
            for key in ("dnf4","dnf5"):
                self.assertEqual(inventory.reason_index(key, "git\tx86_64\t"+name+"\n")[("git","x86_64")],reason)
        self.assertIsNone(inventory.reason_index("dnf4","malformed"))
        self.assertEqual(inventory.reason_index("dnf5","git\tx\tuser\ngit\tx\tdependency")[("git","x")],"unknown")

    def test_store_details(self):
        self.query.side_effect = ["org.mozilla.firefox\t131\tx86_64\tstable\tuser\norg.mozilla.firefox\t131\tx86_64\tstable\tsystem\n",
                                  "Name Version Rev Tracking Publisher Notes\nfirefox 131 48 latest/stable private disabled\nfirefox 132 49 latest/stable private -\n"]
        details = {}
        flat = inventory.scan("flatpak", details=details)
        snap = inventory.scan("snap", details=details)
        self.assertEqual(len(flat["packages"]),1)
        self.assertEqual(len(snap["packages"]),1)
        self.assertEqual(snap["packages"][0]["version"],"132")
        self.assertIn("latest/stable",str(details))
        self.assertIn("disabled",str(details))
        self.assertIn("stable · user",str(details))
        self.assertIn("stable · system",str(details))
        self.assertNotIn("private",str(details))
        self.assertNotIn("private",str(snap))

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

    def test_empty_target(self):
        self.assertEqual(invoke("scan","--target=")[0],2)

    def test_pipe_preserves_failure(self):
        with patch("sys.stdout") as stream, patch("os.dup2"),patch.object(cli,"run",return_value=1):
            stream.flush.side_effect = BrokenPipeError()
            self.assertEqual(cli.main(["scan","--json"]),1)

    def test_group_state_invalid(self):
        for data in ({"groups":{}},{"version":"2.0","groups":{}},{"version":"1.0","groups":{"g":{"packages":"git"}}}):
            self.assertIsNone(inventory.group_members(data))

    def test_reason_query_guards(self):
        with patch.object(inventory,"can_isolate",return_value=True), \
             patch.object(host,"executable",side_effect=lambda s:"/usr/bin/"+s), \
             patch.object(inventory,"run_reader") as call:
            for key in ("dnf4","dnf5","userinstalled","autoinstalled"):
                inventory.isolated_query(key)
                binary,args=call.call_args.args
                self.assertEqual(binary,"bwrap")
                self.assertIn("--unshare-all",args)
                self.assertIn("--ro-bind",args)
                self.assertIn("--cacheonly" if key.startswith("dnf") else "--no-refresh",args)
