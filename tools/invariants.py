"""Exercise every declared input form on every target in both planners."""
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from distrobridge.core import translate
from distrobridge.host import RULES, TARGETS, BridgeError, target_for


def forms():
    for family, verbs in RULES["verbs"].items():
        for binary in [family]+[b for b,f in RULES["aliases"].items() if f==family]:
            for verb, action in verbs.items():
                if binary=="apt-cache" and verb not in ("show","search"):
                    continue
                if binary=="apt-get" and verb in ("show","search","list"):
                    continue
                yield binary+" "+verb, action
    for verbs in RULES["direct"].values():
        yield from verbs.items()


def verify():
    # Independent verb inventory catches deletions and misclassified rules
    # even if both parsers agree on the same wrong fallback.
    by_action = {
        "install": "apt install|dnf install|pacman -S|zypper install|zypper in|apk add|xbps-install|xbps-install -S|urpmi|eopkg install|eopkg it|rpm-ostree install|slackpkg install|tce-load -wi",
        "remove": "apt remove|dnf remove|pacman -R|zypper remove|zypper rm|apk del|xbps-remove|urpme|eopkg remove|eopkg rm|rpm-ostree uninstall|slackpkg remove",
        "search": "apt search|dnf search|pacman -Ss|zypper search|zypper se|apk search|xbps-query -Rs|urpmq -y|eopkg search|slackpkg search",
        "info": "apt show|dnf info|pacman -Si|zypper info|zypper if|apk info|xbps-query -R|urpmq -i|eopkg info|slackpkg info",
        "refresh": "apt update|dnf makecache|zypper refresh|zypper ref|apk update|urpmi.update -a|eopkg update-repo|slackpkg update",
        "update": "apt upgrade|dnf update|dnf upgrade|pacman -Syu|pacman -Syyu|zypper update|zypper up|apk upgrade|xbps-install -Su|urpmi --auto-select|eopkg upgrade|rpm-ostree upgrade",
        "full": "apt full-upgrade|apt dist-upgrade|zypper dup",
        "list-installed": "pacman -Q|xbps-query -l|eopkg list-installed",
        "bare-list": "apt list|apk list|dnf list",
        "unsafe": "pacman -Sy|pacman -Syy",
        "purge": "apt purge", "autoremove": "apt autoremove|dnf autoremove",
        "reinstall": "apt reinstall|dnf reinstall", "group-install": "dnf groupinstall",
        "recursive-remove": "pacman -Rns|pacman -Rsn", "remove-deps": "pacman -Rs",
        "remove-nosave": "pacman -Rn", "explicit": "pacman -Qe",
        "local-search": "pacman -Qs", "local-info": "pacman -Qi", "list-files": "pacman -Ql",
        "partial-clean":"apt autoclean|pacman -Sc", "group-remove":"dnf groupremove", "group-list":"dnf grouplist",
        "clean-cache": "apt clean|dnf clean all|pacman -Scc|zypper clean|apk cache clean",
    }
    required = {k:op for op,heads in by_action.items() for k in heads.split("|")}
    assert RULES["aliases"] == {"apt-get":"apt","apt-cache":"apt","aptitude":"apt","dnf5":"dnf","yum":"dnf"}
    declared = {head:op for head,op in forms() if head.split()[0] not in RULES["aliases"]}
    assert declared == required, set(declared.items()) ^ set(required.items())
    cases=[]
    for head,op in forms():
        if op=="bare-list":
            head+=" --installed"
            op="list-installed"
        suffix=' "Development Tools"' if op in ("group-install","group-remove") else " git" if op in RULES["requiresNames"]+["search","recursive-remove"] else ""
        for dest in TARGETS:
            cases.append((head+suffix,dest,op))
    for line,dest,action in [
        ("apt-get remove --auto-remove git","arch","remove-deps"),
        ("apt-get purge --auto-remove git","arch","recursive-remove"),
        ("apt purge git","arch","purge"),
        ("pacman -Rn git","ubuntu","remove-nosave"),
        ("pacman -Rs git","ubuntu","remove-deps"),
        ("pacman -Rns git","ubuntu","recursive-remove")]:
        p = translate(target_for(dest),[line],reviewed=True)
        assert p.action==action and p.messages["warn"]
        assert p.commands[0][1] in ("purge","remove","-Rn","-Rs","-Rns")
    js=json.loads(subprocess.check_output(["node",str(ROOT/"distrobridge-web/engine.cjs")],
                  input=json.dumps([(s,t) for s,t,_ in cases]).encode()))
    assert len(js)==len(cases)
    for (line,dest,action),other in zip(cases,js):
        target=target_for(dest)
        try:
            p=translate(target,[line])
        except BridgeError as exc:
            assert exc.code in ("NO_EQUIVALENT","UNSAFE_REFRESH") and other[:2]==["",exc.code],(line,dest,exc,other)
            continue
        assert p.action==action==other[4],(line,dest,action,p,other)
        assert [p.output,p.error_code]==other[:2],(line,dest,other)
        if p.output:
            prefix=RULES["commands"][target.manager][action][-1]
            if target.rolling_suse and action in ("full","update"):
                prefix="zypper dup"
            assert (p.output.splitlines()[-1]+" ").startswith(prefix+" "),(line,dest,p.output)
    installs = [(binary+" "+form+" git", dest, True)
                for dest in TARGETS for binary in ("apt", "apt-get")
                for form in ("install --purge", "--purge install")]
    previews = json.loads(subprocess.check_output(["node",str(ROOT/"distrobridge-web/engine.cjs")],
                          input=json.dumps(installs).encode()))
    for (line, dest, _), browser in zip(installs, previews, strict=True):
        target = target_for(dest)
        base = translate(target, ["apt install git"], reviewed=True)
        p = translate(target, [line], reviewed=True)
        assert p.action == browser[4] == "install", (line, dest, browser)
        assert (base.output, base.error_code) == (p.output, p.error_code) == tuple(browser[:2])
        note = RULES["notes"]["purge-scope"]
        assert note in p.messages["info"] and note in browser[8]
    print(len(installs), "public install --purge checks passed in both runtimes")
    print(len(cases),"action checks passed in both runtimes")


if __name__=="__main__":
    verify()
