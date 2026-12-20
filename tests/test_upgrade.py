import unittest
from distrobridge.core import suggest, translate
from distrobridge.host import target_for, BridgeError


class Upgrade(unittest.TestCase):
    def test_guesses(self):
        for name in ('pip','libpq-dev','python3-venv'):
            self.assertFalse(suggest(name,'apt'))
        self.assertEqual(suggest('gti','apt'),'git')

    def test_diagnostics(self):
        for item, code in [('git=1:2.39','VERSION_PIN'),('git-2.39','VERSION_PIN'),
                           ('./x.deb','LOCAL_FILE'),('--wat','UNKNOWN_FLAG'),('@cloud','GROUP')]:
            with self.assertRaises(BridgeError) as error:
                translate(target_for('arch'), ['apt install '+item])
            self.assertEqual(error.exception.code,code)
            self.assertIn(item,str(error.exception))

    def test_chains(self):
        for sep in (' && ', ' || ', ' ; '):
            p = translate(target_for('alpine'), ['sudo -n -u root apt install git'+sep+'doas apk add curl'])
            self.assertEqual(p.output,'apk add git'+sep+'apk add curl')
        self.assertEqual(translate(target_for('arch'),['apt update && apt install git']).output,'pacman -Syu git')
        self.assertFalse(translate(target_for('fedora'),['apt install git; apt install notapackage']).output)
    def test_bundled_headers(self):
        for name, package in [("libpq-dev","postgresql-libs"),("libssl-dev","openssl"),("python3-venv","python")]:
            p=translate(target_for("arch"),["apt install "+name])
            self.assertEqual(p.commands[0][-1],package)
            self.assertTrue(translate(target_for("arch"),["apt remove "+name]).blocked)

    def test_targets(self):
        from distrobridge.host import RULES, SNAPSHOTS, identify
        from distrobridge.core import REVERSE
        for name in SNAPSHOTS["top"]:
            self.assertIn(name,REVERSE["apt"])
        for key,distro in RULES["distros"].items():
            self.assertTrue(distro["note"])
            target=target_for(distro["name"])
            self.assertEqual(target.name,key)
            r=translate(target,["apt install "+("firefox" if target.manager=="flatpak" else "git")])
            self.assertEqual(r.blocked,target.manager=="special",key)
        with self.assertRaises(BridgeError):
            identify({"ID":"bazzite","ID_LIKE":"fedora"})
        self.assertTrue(translate(target_for("debian-13"),["apt install mysql-server"]).blocked)
        self.assertEqual(translate(target_for("ubuntu-24.04"),["apt install mysql-server"]).output,"apt-get install mysql-server")
    def test_profile_parts(self):
        from distrobridge import profiles
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            apps=[f"app-{i}" for i in range(1050)]
            path=Path(tmp)/"inventory.json"
            parts=profiles.export_parts(path,apps,"manual")
            self.assertEqual(len(parts),3)
            self.assertEqual([x for part in parts for x in profiles.load(str(part))],apps)
            with self.assertRaises(BridgeError):
                profiles.export_parts(path,apps,"manual")
