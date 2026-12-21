import json
import unittest
from unittest.mock import patch

from distrobridge import host


class SystemFacts(unittest.TestCase):
    def test_unlisted_derivative_keeps_identity_and_variant(self):
        self.assertTrue(hasattr(host, "system_info"))
        facts = host.system_info({"ID": "myspin", "NAME": "My Spin", "ID_LIKE": "ubuntu debian",
                                  "VARIANT_ID": "studio", "VERSION_ID": "12"}, "x86_64",
                                 "5.15-microsoft-standard-WSL2", "KDE", False)
        self.assertEqual((facts["id"], facts["flavor"], facts["family"], facts["version"]),
                         ("myspin", "studio", "debian", "12"))
        self.assertTrue(facts["wsl"])
        self.assertIsNone(facts["container"])
        self.assertIsNone(facts["manager"])

    def test_explicit_flavor_and_unknown_fields(self):
        self.assertTrue(hasattr(host, "system_info"))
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
