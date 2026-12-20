import unittest

from distrobridge import profiles
from distrobridge.core import CATALOG, REVERSE, canonical, plan, translate
from distrobridge.host import BridgeError, MANAGERS, identify, target_for


class DetectionTests(unittest.TestCase):
    def test_direct_and_derived(self):
        for distro, family in [("ubuntu", "apt"), ("rocky", "dnf"), ("manjaro", "pacman"),
                               ("opensuse-leap", "zypper"), ("alpine", "apk")]:
            with self.subTest(distro=distro):
                self.assertEqual(identify({"ID": distro}).manager, family)
        self.assertEqual(identify({"ID": "sample", "ID_LIKE": "custom ubuntu debian"}).manager, "apt")
        self.assertEqual(identify({"ID": "ubuntu", "ID_LIKE": "fedora"}).manager, "apt")

    def test_unknown_never_guessed(self):
        with self.assertRaises(BridgeError):
            identify({"ID": "unknown", "ID_LIKE": "unknown2"})
        with self.assertRaises(BridgeError):
            target_for("wat")


class PlannerTests(unittest.TestCase):
    def test_apt_recommends_to_fedora(self):
        line = "apt install --no-install-recommends git"
        result = translate(target_for("fedora"), [line])
        self.assertEqual(result.output, "dnf install --setopt=install_weak_deps=False git")
        self.assertIn("DNF weak dependencies are broader than APT Recommends. This option also disables Supplements.", result.messages["warn"])
        self.assertNotIn("Supplements", str(translate(target_for("ubuntu"), [line]).messages))

    def test_catalog_round_trips(self):
        for app, row in CATALOG.items():
            for manager, native in row.items():
                self.assertEqual(REVERSE[manager][native], app)
                self.assertEqual(canonical(native), app)
                self.assertEqual(canonical(native, manager), app)

    def test_every_preset_every_backend(self):
        for preset, apps in profiles.PRESETS.items():
            for key in MANAGERS:
                with self.subTest(preset=preset, manager=key):
                    result = plan(target_for(key), "install", apps)
                    self.assertFalse(result.blocked)
                    self.assertEqual(len(result.entries), len(apps))

    def test_translation_matrix(self):
        for source, verb, package in [
            ("apt-get", "install", "python3-pip"), ("dnf", "install", "python3-pip"),
            ("pacman", "-S", "python-pip"), ("zypper", "in", "python3-pip"),
            ("apk", "add", "py3-pip"),
        ]:
            for dest in MANAGERS:
                with self.subTest(source=source, dest=dest):
                    result = translate(target_for(dest), ["sudo", source, verb, package])
                    self.assertEqual(result.commands[0][-1], CATALOG["pip"][dest])
                    self.assertFalse(result.blocked)

    def test_source_names_must_match(self):
        result = translate(target_for("arch"), ["apt", "install", "python-pip"])
        self.assertTrue(result.blocked)
        self.assertEqual(result.commands, [])

    def test_quoted_translation(self):
        result = translate(target_for("ubuntu"), ["sudo pacman -S --needed fd python-pip"])
        self.assertEqual(result.commands, [["apt-get", "install", "fd-find", "python3-pip"]])

    def test_translate_remove_search(self):
        target = target_for("fedora")
        self.assertEqual(translate(target, ["apk del py3-pip"]).commands, [["dnf", "remove", "python3-pip"]])
        self.assertEqual(translate(target, ["apt-cache search libssl-dev"]).commands,
                         [["dnf", "search", "openssl-devel"]])
        self.assertEqual(translate(target, ["pacman -Ss unknown"]).commands, [["dnf", "search", "unknown"]])

    def test_update_semantics(self):
        self.assertEqual(translate(target_for("alpine"), ["apt update"]).commands, [["apk", "update"]])
        self.assertEqual(translate(target_for("arch"), ["apt upgrade"]).commands, [["pacman", "-Syu"]])
        self.assertEqual(translate(target_for("apt"), ["dnf update"]).commands,
                         [["apt-get", "update"], ["apt-get", "upgrade"]])
        with self.assertRaises(BridgeError):
            translate(target_for("arch"), ["apt update"])
        self.assertEqual(plan(target_for("tumbleweed"), "update", []).commands[-1], ["zypper", "dup"])
        self.assertEqual(plan(target_for("leap"), "update", []).commands[-1], ["zypper", "update"])

    def test_reject_lossy_command_conversions(self):
        for command in ["apt purge git", "pacman -Rns git", "dnf upgrade git", "pacman -S -y git",
                        "sh -c hello", "apt install --purge git", "apt remove", "apt install git && true",
                        "apt install 'git", "apk add native:foo", "apt-get search bat"]:
            with self.subTest(command=command), self.assertRaises(BridgeError):
                translate(target_for("arch"), [command])

    def test_deduplicates_aliases_in_argv(self):
        result = plan(target_for("arch"), "install", ["fd", "fd-find", "fd", "git"])
        self.assertEqual(result.commands, [["pacman", "-S", "--needed", "fd", "git"]])

    def test_partial_plans(self):
        target = target_for("arch")
        names = ["git", "python-dev", "unknown", "unlisted-name"]
        self.assertTrue(plan(target, "install", names).blocked)
        partial = plan(target, "install", names, skip=True)
        self.assertFalse(partial.blocked)
        self.assertEqual(len(partial.unresolved), 2)
        self.assertEqual(partial.commands, [["pacman", "-S", "--needed", "git", "python"]])
        self.assertTrue(plan(target, "install", ["unknown"], skip=True).blocked)
        with self.assertRaises(BridgeError):
            plan(target, "remove", names, skip=True)

    def test_explicit_native(self):
        target = target_for("debIAN")
        result = plan(target, "install", ["native:my-package"], allow_native=True)
        self.assertEqual(result.commands, [["apt-get", "install", "my-package"]])
        for invalid in ["native:", "native:-x", "native:git-", "native:git+", "native:a.b",
                        "native:/etc", "native:--config", "native:*.rpm", "native:a/b"]:
            with self.subTest(invalid=invalid), self.assertRaises(BridgeError):
                plan(target, "install", [invalid], allow_native=True)
        with self.assertRaises(BridgeError):
            plan(target, "install", ["native:foo"])

    def test_preview_flags_and_case(self):
        for cmd in ["sudo apt install -y Git", "apt --yes install git", "dnf -q install GIT",
                    "pacman -S --needed git"]:
            result = translate(target_for("ubuntu"), [cmd])
            self.assertEqual(result.commands, [["apt-get", "install", "git"]])
            self.assertTrue(result.notes)
        self.assertEqual(translate(target_for("fedora"), ["apt install ImageMagick"]).commands[0][-1], "ImageMagick")
        with self.assertRaises(BridgeError):
            translate(target_for("arch"), ["apt install git\ncurl"])
        with self.assertRaisesRegex(BridgeError, "system package"):
            translate(target_for("arch"), ["pip install requests"])

    def test_headers_do_not_uninstall_interpreter(self):
        with self.assertRaises(BridgeError):
            translate(target_for("arch"), ["apt remove docker"])
        self.assertEqual(translate(target_for("arch"), ["apt install python-dev"]).commands[0][-1], "python")
        self.assertTrue(translate(target_for("arch"), ["apt remove python3-dev"]).blocked)
        self.assertEqual(translate(target_for("arch"), ["apt install python3-dev"]).commands[0][-1], "python")

    def test_invalid_input(self):
        for token in ["-y", "git;whoami", "$(id)", "../git", "a b", "a\n", "a\x1b", "", "x" * 128]:
            for action in ["install", "remove", "search"]:
                with self.subTest(token=token, action=action), self.assertRaises(BridgeError):
                    plan(target_for("ubuntu"), action, [token])
