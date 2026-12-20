import unittest

from distrobridge.core import translate
from distrobridge.host import BridgeError, target_for


def preview(line, target="arch"):
    return translate(target_for(target), [line], reviewed=True)


class PreviewChecks(unittest.TestCase):
    def test_install_purge(self):
        for manager in ("apt", "apt-get"):
            for form in ("--purge install", "install --purge"):
                p = preview(f"{manager} {form} git")
                self.assertEqual((p.action, p.output), ("install", "pacman -S --needed git"))
                self.assertIn("--purge only affects packages removed during this transaction. No equivalent flag was added.", p.messages["info"])

    def test_metadata_only(self):
        line = "rm -rf /var/lib/apt/lists/*"
        for target, expected in {"arch":"","fedora":"dnf clean metadata","tumbleweed":"zypper clean --metadata","alpine":"","debian":"apt-get distclean"}.items():
            p = preview(line, target)
            self.assertEqual(p.output, expected)
            self.assertNotIn("-Scc", p.output)
            self.assertEqual(p.error_code, "" if expected else "NO_EQUIVALENT")
            self.assertTrue(p.messages["warn"])
        self.assertEqual(preview(line).reason, "This only removes APT index metadata. Pacman has no command that clears only its sync databases safely. `pacman -Scc` would also delete the package cache.")
        for target in ("arch", "alpine"):
            self.assertTrue(preview("apt install git && "+line, target).blocked)

    def test_vendor_message(self):
        for name in ["google-chrome-stable","visual-studio-code","mongodb-org","spotify-client","cuda"]:
            p = preview("apt install "+name)
            self.assertTrue(p.blocked)
            self.assertEqual(p.entries[0].issue.splitlines()[0],
                             f"`{name}` is a vendor package. Check the publisher's install page for your distribution.")

    def test_release_providers(self):
        for line, dest, expected in [
            ["apt install libseccomp-dev libcmocka-dev","fedora-44","dnf install libseccomp-devel libcmocka-devel"],
            ["apt-get install libusb-1.0-0-dev git","fedora-44","dnf install libusb1-devel git"],
            ["apt install git qemu-utils","tumbleweed","zypper install git qemu-tools"],
            ["dnf install ruby-devel nmap","debian-13","apt-get install ruby-dev nmap"],
            ["apt install git bridge-utils","alpine-3.25","apk add git bridge-utils"],
            ["apt remove tor git","arch","pacman -R tor git"],
            ["apt-get install nsis git","fedora-44","dnf install mingw32-nsis git"],
            ["apt install idle git","arch","pacman -S --needed python tk git"],
        ]:
            self.assertEqual(preview(line, dest).output, expected, line)
        self.assertTrue(preview("apt remove idle").blocked)
        for gcc in ("gcc-aarch64-linux-gnu", "gcc-arm-linux-gnueabihf"):
            self.assertTrue(preview("apt install git "+gcc, "fedora-44").blocked)
        with self.assertRaises(BridgeError) as err:
            preview("apt install libusb-1.0-0-dev=1.2", "fedora-44")
        self.assertEqual(err.exception.code, "VERSION_PIN")
