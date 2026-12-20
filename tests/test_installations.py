"""Reviewed mappings are directional. No package operations are performed."""
import csv
from importlib.resources import files
import unittest

from distrobridge.core import translate, RULES
from distrobridge.host import BridgeError, target_for


def preview(line, dest="arch"):
    return translate(target_for(dest), [line])


class Installations(unittest.TestCase):
    def test_every_reviewed_route(self):
        with files("distrobridge").joinpath("installations.csv").open(encoding="utf8") as stream:
            for row in csv.DictReader(stream):
                dest = "arch" if row["target"] == "pacman" else row["target"]
                source, name = row["source"], row["name"]
                verb = next(iter(RULES["commands"][source]["install"]))
                with self.subTest(source=source, name=name, target=dest):
                    plan = preview(verb + " " + name, dest)
                    self.assertEqual(plan.action, "install")
                    self.assertFalse(plan.blocked)
                    self.assertEqual(plan.entries[0].package, row["packages"])
                    if row["review"] != "exact":
                        self.assertTrue(plan.messages["warn"])

    def test_arch_install_boundaries(self):
        for name in ["nuget", "qemu-utils-hwe", "openvswitch-switch-dpdk"]:
            self.assertTrue(preview("apt remove " + name).blocked)
            self.assertTrue(preview("apt install " + name, "manjaro").blocked)
            self.assertTrue(preview("apt install " + name + " unknown-app").blocked)
        for line in ["apt install apt-transport-https", "apt install apt-transport-https apt-transport-https",
                     "apt remove apt-transport-https git", "apt install apt-transport-https software-properties-common",
                     "apt install percona-xtrabackup", "apt install ubuntu-helper-virt-hwe"]:
            self.assertTrue(preview(line).blocked, line)
        result = preview("apt install apt-transport-https git")
        self.assertEqual(result.output, "pacman -S --needed git")
        self.assertIn("HTTPS", str(result.messages["warn"]))

    def test_bundling_is_install_only(self):
        self.assertEqual(preview("apt install krb5-user libkrb5-dev python3-dev").output,
                         "pacman -S --needed krb5 python")
        for line in ("apt remove krb5-user", "apt remove libc6-dev", "apt remove docker-ce-cli",
                     "apt install php-cli unverified-php-plugin", "apt install git && apt install byobu"):
            p = preview(line)
            self.assertFalse(p.output)
            self.assertFalse(p.community)
            self.assertFalse(p.commands)

    def test_alternative_never_promoted(self):
        plan = preview("apt install samba realmd")
        self.assertTrue(plan.blocked)
        self.assertEqual(plan.community, "paru -S samba realmd")
        self.assertEqual(plan.commands, [])
        self.assertFalse(preview("apt remove realmd").community)
        self.assertFalse(preview("apt install realmd", "manjaro").community)

    def test_release_and_refresh_boundaries(self):
        self.assertEqual(preview("dnf install libicu", "ubuntu-24.04").output,
                         "apt-get install libicu74")
        self.assertFalse(preview("dnf install libicu", "ubuntu-22.04").output)
        self.assertIn("Docker", " ".join(preview("dnf install docker-ce", "ubuntu").messages["warn"]))
        self.assertEqual(preview("apk add --update curl","ubuntu").output,
                         "apt-get update && apt-get install curl")
        with self.assertRaises(BridgeError):
            preview("apk add --update curl || apk add git", "ubuntu")
        self.assertEqual(preview("xbps-install -y findutils bash git","ubuntu").output,
                         "apt-get install findutils bash git")
        with self.assertRaises(BridgeError):
            preview("xbps-install -y --force git","ubuntu")

    def test_additional_providers(self):
        self.assertEqual(preview("pacman -S arch-install-scripts util-linux", "ubuntu").output,
                         "apt-get install arch-install-scripts util-linux")
        self.assertFalse(preview("dnf install dnf-plugins-core", "ubuntu-22.04").output)
        self.assertFalse(preview("apt install nagios3 nagios-nrpe-plugin").community)
        self.assertFalse(preview("apt install kdump-tools").community)
        backup = preview("apt install bacula")
        self.assertIn("PostgreSQL", " ".join(backup.messages["warn"]))
        self.assertTrue(backup.blocked)
        self.assertFalse(backup.commands)
        self.assertIn("bacula-dir-postgresql", backup.community)

    def test_debug_and_driver_boundaries(self):
        symbols = preview("apt-get install xserver-xorg-core-dbgsym")
        self.assertEqual(symbols.output, "pacman -S --needed xorg-server-debug")
        self.assertIn("extra-debug", " ".join(symbols.messages["warn"]))
        self.assertFalse(preview("apt remove xserver-xorg-core-dbgsym").output)
        self.assertEqual(preview("apt install msodbcsql17").community, "paru -S msodbcsql17")
        drivers = preview("apt install msodbcsql17 mssql-tools")
        self.assertEqual(drivers.community, "paru -S msodbcsql17 msodbcsql mssql-tools")
        self.assertFalse(drivers.output)
        self.assertFalse(preview("apt install nvidia-utils-535-server").output)
        with self.assertRaisesRegex(BridgeError, "vmdfmt@v0.1.0"):
            preview("xbps-install -y vmdfmt bash git", "ubuntu")
