import json
import unittest
from unittest.mock import patch

from distrobridge import host


class SystemFacts(unittest.TestCase):
    def test_preserve_all_guide_ids_and_explicit_flavors(self):
        for distro in host.RULES["distros"]:
            with self.subTest(distro=distro):
                facts = host.system_info({"ID":distro, "VARIANT":"Studio", "VARIANT_ID":"studio"},
                                         "aarch64", "6.1", "GNOME", False)
                self.assertEqual((facts["id"], facts["flavor"], facts["variant_id"]),
                                 (distro, "Studio", "studio"))

    def test_transaction_restrictions_do_not_block_inspection(self):
        with patch.object(host.platform, "system", return_value="Linux"), \
             patch.object(host.platform, "freedesktop_os_release", return_value={"ID":"fedora"}), \
             patch.object(host, "executable", side_effect=lambda k: "/usr/bin/rpm-ostree" if k=="rpm-ostree" else None), \
             patch.object(host.Path, "exists", lambda path: path.as_posix()=="/run/ostree-booted"):
            self.assertEqual(host.system_info()["manager"], "rpm-ostree")
            with self.assertRaises(host.BridgeError):
                host.detect()

    def test_unlisted_derivative_keeps_identity_and_variant(self):
        facts = host.system_info({"ID": "myspin", "NAME": "My Spin", "ID_LIKE": "ubuntu debian",
                                  "VARIANT_ID": "studio", "VERSION_ID": "12"}, "x86_64",
                                 "5.15-microsoft-standard-WSL2", "KDE", False)
        self.assertEqual((facts["id"], facts["flavor"], facts["family"], facts["version"]),
                         ("myspin", "studio", "debian", "12"))
        self.assertTrue(facts["wsl"])
        self.assertIsNone(facts["container"])
        self.assertIsNone(facts["manager"])

    def test_explicit_flavor_and_unknown_fields(self):
        for distro, flavor, manager in [("kubuntu", "Kubuntu", "apt"), ("ubuntu", None, "apt"),
                                        ("unknown-os", None, None), ("opensuse-tumbleweed", None, "zypper")]:
            facts = host.system_info({"ID": distro, "HOSTNAME": "private"}, "", "", "KDE", True)
            self.assertEqual((facts["flavor"], facts["manager"]), (flavor, manager))
            self.assertTrue(facts["container"])
            self.assertIsNone(facts["version"])
            self.assertNotIn("private", json.dumps(facts))
        facts = host.system_info({"ID": "fedora", "VARIANT": "Silverblue",
                                  "VARIANT_ID": "silverblue"}, "", "", "", False)
        self.assertEqual(facts["manager"], "rpm-ostree")
        self.assertEqual(facts["flavor"], "Silverblue")
        self.assertIsNone(facts["desktop"])
        self.assertIsNone(facts["wsl"])

    def test_distribution_name_and_private_desktop(self):
        for unknown in ("192.0.2.1", "person123", "user:GNOME", "secret=value"):
            facts = host.system_info({"ID":"debian","NAME":"Debian GNU/Linux"}, "", "", unknown, False)
            self.assertIsNone(facts["desktop"])
            self.assertEqual(facts["name"],"Debian GNU/Linux")
        self.assertEqual(host.system_info({}, "", "", "ubuntu:GNOME", False)["desktop"],"GNOME")

    def test_compatible_manager_requires_database_evidence(self):
        release = {"ID":"newspin","ID_LIKE":"debian"}
        with patch.object(host.platform,"system",return_value="Linux"), \
             patch.object(host.platform,"freedesktop_os_release",return_value=release), \
             patch.object(host,"executable",side_effect=lambda s: "/usr/bin/dpkg-query" if s=="dpkg-query" else None), \
             patch.object(host.Path,"is_file",lambda p:p.as_posix().endswith("var/lib/dpkg/status")):
            self.assertEqual(host.system_info()["manager"],"apt")
