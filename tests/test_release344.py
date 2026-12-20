import unittest

from distrobridge.core import translate
from distrobridge.host import target_for


class ReleaseProviders(unittest.TestCase):
    def test_install_routes(self):
        for source, target, expected in [
            ["apk add supervisor librdkafka-dev","fedora-44","dnf install supervisor librdkafka-devel"],
            ["apt install nfs-kernel-server nfs-common qt5-qmake","fedora-44","dnf install nfs-utils qt5-qtbase-devel"],
            ["apt-get install libxml2-utils libldb-dev","fedora-44","dnf install libxml2 libldb-devel"],
            ["yum install php-mbstring php-intl php-soap httpd-devel","debian-13","apt-get install php-mbstring php-intl php-soap apache2-dev"],
            ["dnf install Xvfb tigervnc-server redis","debian-13","apt-get install xvfb tigervnc-standalone-server redis-server"],
            ["apt install docker-compose git","alpine-3.25","apk add docker-cli-compose git"],
            ["dnf install biber git","tumbleweed","zypper install texlive-biber git"],
        ]:
            with self.subTest(source=source):
                p = translate(target_for(target), [source], reviewed=True)
                self.assertEqual(p.output, expected)
                self.assertEqual(p.action, "install")

    def test_scope(self):
        for line, dest in [
            ("apt remove nfs-common", "fedora-44"),
            ("apt install nfs-common not-a-real-app", "fedora-44"),
            ("apt install libldb-dev", "fedora"),
        ]:
            p = translate(target_for(dest), [line], reviewed=True)
            self.assertTrue(p.blocked)
            self.assertFalse(p.output)
        p = translate(target_for("alpine-3.25"), ["apt install docker-compose"], reviewed=True)
        self.assertIn("docker compose", " ".join(p.messages["warn"]))

    def test_community_patch_cautions(self):
        for app, text in (("bacula-fd", "OpenSSL 3"), ("nagios-nrpe-plugin", "NRPE"),
                          ("mysql-server", "full build"), ("cpu-checker", "revision 41")):
            p = translate(target_for("arch"), ["apt install "+app], reviewed=True)
            self.assertTrue(p.blocked and p.community)
            self.assertFalse(p.commands)
            self.assertIn(text, " ".join(p.messages["warn"]))
