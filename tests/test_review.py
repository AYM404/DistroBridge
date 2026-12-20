import unittest
from distrobridge.core import translate
from distrobridge.host import BridgeError, target_for


def preview(line, target="arch"):
    return translate(target_for(target),[line])


class Review(unittest.TestCase):
    def test_direct(self):
        for line,action in {
            "xbps-install git":"install","xbps-install -S git":"install","xbps-install -Su":"update",
            "xbps-remove git":"remove","xbps-query -Rs git":"search","eopkg install git":"install",
            "slackpkg install git":"install","rpm-ostree install git":"install","urpmi git":"install",
            "eopkg it git":"install","eopkg rm git":"remove","urpme git":"remove",
        }.items():
            with self.subTest(line=line):
                self.assertEqual(preview(line).action,action)
        for line in ["nix-env -iA nixpkgs.git","swupd bundle-add git","transactional-update pkg install git","apx install git"]:
            with self.subTest(line=line), self.assertRaises(BridgeError) as e:
                preview(line)
            self.assertIn(line.split()[0],str(e.exception))

    def test_containers(self):
        for line,out in [
            ("RUN apt-get install -y curl","apk add curl"),
            ("apt-get update && "+chr(92)+"\n apt-get install -y curl","apk update && apk add curl"),
            ("apt-get install -y curl && rm -rf /var/lib/apt/lists/*","apk add curl && apk cache clean"),
            ("apt-get install -y curl && apt-get clean","apk add curl && apk cache clean"),
            ("dnf clean all","apk cache clean"),("apk cache clean","apk cache clean"),("pacman -Scc","apk cache clean"),
            ("apt update && apt upgrade -y","apk update && apk upgrade")]:
            with self.subTest(line=line):
                self.assertEqual(preview(line,"alpine").output,out)
        for tail in ["true","echo hello","rm -rf /var/lib/apt/lists/* /tmp","rm -rf ."]:
            with self.assertRaisesRegex(BridgeError,"outside package scope"):
                preview("apt install git && "+tail)

    def test_pacman(self):
        for flag in "-Rs -Rn -Rns -Qi -Ql -Qe -Qs -Ss -Si -Syu -Syyu".split():
            with self.subTest(flag=flag):
                try:
                    preview("pacman "+flag+("" if flag in ("-Qe","-Syu","-Syyu") else " git"),"ubuntu")
                except BridgeError as exc:
                    self.assertEqual(exc.code,"NO_EQUIVALENT")
                    self.assertIn(flag,str(exc))
        with self.assertRaises(BridgeError) as e:
            preview("apt purge git")
        self.assertNotIn("rolling",str(e.exception))
        for flag in "-f -s --dry-run --only-upgrade".split():
            with self.assertRaisesRegex(BridgeError,flag) as e:
                preview("apt install "+flag+" git")
            self.assertEqual(e.exception.code,"NO_EQUIVALENT")

    def test_packages(self):
        samples={
          "arch":"libffi-dev libxml2-dev libsqlite3-dev mysql-server redis-server software-properties-common apt-transport-https cargo g++ libgtk-3-0 libnss3 libx11-dev locales",
          "fedora":"python3-venv openjdk-17-jdk openjdk-21-jdk default-jdk redis-server gnupg lsb-release software-properties-common apt-transport-https vlc fonts-liberation libgtk-3-0 libnss3 locales iproute2"}
        for dest,names in samples.items():
            for name in names.split():
                with self.subTest(target=dest,name=name):
                    result=preview("apt install "+name,dest)
                    if result.blocked:
                        self.assertGreater(len(result.unresolved[0].issue),30)

    def test_verified_packages(self):
        verified = {
            "arch": {
                "libffi-dev": "libffi", "libxml2-dev": "libxml2", "libsqlite3-dev": "sqlite",
                "cargo": "rust", "g++": "gcc", "libgtk-3-0": "gtk3", "libnss3": "nss", "libx11-dev": "libx11",
            },
            "fedora": {
                "python3-venv": "python3", "default-jdk": "java-25-openjdk-devel",
                "gnupg": "gnupg2", "lsb-release": "lsb_release", "vlc": "vlc",
                "fonts-liberation": "liberation-sans-fonts liberation-serif-fonts liberation-mono-fonts",
                "libgtk-3-0": "gtk3", "libnss3": "nss", "iproute2": "iproute",
            },
        }
        for target, pairs in verified.items():
            prefix = "pacman -S --needed " if target == "arch" else "dnf install "
            for name, package in pairs.items():
                with self.subTest(target=target, name=name):
                    self.assertEqual(preview("apt install "+name, target).output, prefix+package)
            for name in ("redis-server","software-properties-common","apt-transport-https","locales"):
                self.assertEqual(preview("apt install "+name, target).error_code, "NO_EQUIVALENT")
        self.assertTrue(preview("apt install mysql-server").blocked)
        for jdk in ("openjdk-17-jdk","openjdk-21-jdk"):
            self.assertTrue(preview("apt install "+jdk,"fedora").blocked)

    def test_notices(self):
        self.assertFalse(preview("apt install git","fedora").messages["warn"])
        self.assertTrue(preview("apt install python3-pip","tumbleweed").messages["warn"])
        preset = preview("apt install python3 python3-pip python3-virtualenv", "tumbleweed")
        self.assertEqual(len(preset.messages["warn"]), 1)
        for dest in ("fedora-44", "debian-13", "ubuntu-24.04", "alpine-3.25", "fedora"):
            result = preview("apt install python3-pip sqlite3", dest)
            self.assertFalse(result.blocked)
            self.assertFalse(result.messages["warn"])
        self.assertFalse(preview("apt install nodejs", "fedora-44").messages["warn"])
        self.assertIn("Verify nodejs24", " ".join(preview("apt install nodejs", "fedora").messages["warn"]))
        self.assertTrue(preview("apt remove git", "arch").messages["warn"])
        self.assertTrue(preview("apt install git", "fedora").messages["routine"])
        for key in ("freebsd","macos","fedora-41"):
            with self.assertRaisesRegex(BridgeError,key+" is not a supported destination"):
                target_for(key)
    def test_refreshes(self):
        for dest,output in {"arch":"pacman -Syu","ubuntu":"apt-get update && apt-get upgrade",
              "leap":"zypper refresh && zypper update","alpine":"apk update && apk upgrade",
              "fedora":"dnf upgrade --refresh"}.items():
            self.assertEqual(preview("apt update && apt upgrade -y",dest).output,output)
        self.assertEqual(preview("apt install git || apt upgrade","alpine").output,
                         "apk add git || ( apk update && apk upgrade )")
