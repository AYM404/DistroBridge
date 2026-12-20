"""Release tests use only the preview path."""
import unittest

from distrobridge.core import translate
from distrobridge.host import BridgeError, RULES, target_for


def preview(line, dest="arch"):
    return translate(target_for(dest), [line], reviewed=True)


class Release34(unittest.TestCase):
    def test_catalog_reasons(self):
        for dest in ("arch", "fedora"):
            for name in ("git-ftp", "clamav", "gnome-shell", "texlive-full", "open-vm-tools", "autotools-dev"):
                result = preview("apt install "+name, dest)
                self.assertNotIn("unknown in", str(result))
                if name == "git-ftp":
                    self.assertEqual(result.reason, "not_in_catalog")
                    self.assertEqual(result.error_code, "UNKNOWN_PACKAGE")
                elif name in ("clamav", "gnome-shell", "open-vm-tools"):
                    self.assertIn(name, result.output)
                else:
                    self.assertTrue(result.output or result.unresolved)
            for name in ("gitlab-runner", "cuda", "mongodb-org", "google-chrome-stable"):
                result = preview("apt install "+name, dest)
                self.assertEqual(result.reason, "third_party")
                self.assertIn("https://", result.entries[0].issue)
        self.assertEqual(preview("apt install openjdk-8-jdk","debian-13").reason, "absent_from_snapshot")

    def test_cache(self):
        for line, target, output in [
            ("apt-get clean","arch","pacman -Scc"), ("pacman -Scc","ubuntu","apt-get clean"),
            ("apt-get autoclean","arch","pacman -Sc"), ("pacman -Sc","ubuntu","apt-get autoclean")]:
            result=preview(line,target)
            self.assertEqual(result.output,output)
            self.assertTrue(result.messages["warn"])
        self.assertIn("index metadata"," ".join(preview("rm -rf /var/lib/apt/lists/*").messages["warn"]))

    def test_removals(self):
        for apt, arch in [("purge","-Rn"),("remove --auto-remove","-Rs"),("purge --auto-remove","-Rns")]:
            a, b = "apt-get "+apt+" git", "pacman "+arch+" git"
            for line,target,out in [(a,"arch",b),(b,"ubuntu",a)]:
                p = preview(line,target)
                self.assertEqual(p.output,out)
                self.assertTrue(p.messages["warn"])
        self.assertEqual(preview("apt-get remove --autoremove git").output,"pacman -Rs git")
        self.assertEqual(preview("apt-get remove --purge git").output,"pacman -Rn git")
        self.assertEqual(preview("pacman -Rs git","tumbleweed").output,"zypper remove --clean-deps git")

    def test_public_errors(self):
        for line in ("pacman -Rn git","pacman -Rs git","pacman -Rns git","apt purge git"):
            with self.assertRaises(BridgeError) as caught:
                preview(line,"alpine")
            self.assertIn(line,str(caught.exception))
            self.assertNotRegex(str(caught.exception),r"remove-nosave|remove-deps|recursive-remove|purge on")

    def test_flags(self):
        self.assertIn("--purge only affects removal.",preview("apt-get install --purge git").notes)
        for flag,phrase in [("-t stable","Target release"),("--install-suggests","Suggested packages"),
                            ('-o Dpkg::Options::="--force-confnew"', "configuration overrides"),
                            ("-o key=value","configuration overrides"),("-f","partial upgrades")]:
            with self.assertRaisesRegex(BridgeError,phrase):
                preview("apt-get install "+flag+" git")
        for name,phrase in [("libxml2:i386","multilib"),("thunderbird[*]","Wildcards")]:
            with self.assertRaisesRegex(BridgeError,phrase):
                preview("apt remove "+name)
        for flag in ("-U","--update"):
            self.assertEqual(preview("apk add "+flag+" tzdata","ubuntu").output,
                             "apt-get update && apt-get install tzdata")
        self.assertEqual(preview("apk del --no-network git","ubuntu").output,"apt-get remove git")
        for op in ("install development-tools","remove development-tools","list"):
            self.assertEqual(preview("dnf group "+op,"fedora").output,preview("dnf group"+op,"fedora").output)

    def test_reinstall(self):
        for dest in ("arch","fedora","ubuntu","tumbleweed","alpine"):
            p=preview("apt-get --reinstall install git",dest)
            self.assertEqual(p,preview("apt-get install --reinstall git",dest))
            self.assertNotIn("ignored"," ".join(p.notes))
            if dest=="arch":
                self.assertEqual(p.output,"pacman -S git")
                self.assertIn("--needed"," ".join(p.notes))

    def test_wording_and_aliases(self):
        for flags in RULES["flags"].values():
            for flag in flags.values():
                self.assertNotRegex(flag["note"],r"ignored|requested\.$")
        for src,package in [("python","python"),("svn","subversion"),("BLAS","blas"),
                            ("netstat","net-tools"),("aclocal","automake"),("tomcat7","tomcat10"),
                            ("libreoffice-writer","libreoffice-fresh")]:
            result=preview("apt install "+src)
            self.assertIn(package,result.output)
            self.assertTrue(result.messages["warn"])
        self.assertTrue(preview("apt remove libreoffice-writer").blocked)
        self.assertEqual(preview("apt install redis","debian-13").output,"apt-get install redis-server")
    def test_container_previews(self):
        from distrobridge.profiles import PRESETS
        from distrobridge.core import plan
        for name in ("debian", "arch", "fedora", "tumbleweed", "alpine"):
            for action, apps in [("install", PRESETS["terminal"]), ("remove", ["tree"]), ("update", [])]:
                result = plan(target_for(name), action, apps)
                self.assertFalse(result.blocked)
                self.assertTrue(result.commands)
                self.assertEqual(result.action, action)
