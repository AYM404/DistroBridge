"""Deterministic grammar-based differential testing. No command is executed."""
import json
import random
import re
import subprocess
from invariants import ROOT, RULES, translate, target_for, BridgeError, forms

RANDOM = random.Random(310)
CHOICES = [(head,op) for head,op in forms() if op in ("install","remove","search","info","update","refresh")]
PACKAGES = "git curl vim nano jq tmux htop".split()


def segment() -> tuple[str,str]:
    head,op = RANDOM.choice(CHOICES)
    binary = head.split()[0]
    family = RULES["aliases"].get(binary,binary)
    args = [] if op in ("refresh","update") else RANDOM.sample(PACKAGES,1 if op=="search" else RANDOM.randint(1,5))
    if family not in RULES["verbs"]:
        direct=next(k for k,v in RULES["direct"].items() if head in v)
        args=[RULES["extra"][direct][a] for a in args if a in RULES["extra"][direct]] or (["git"] if args else [])
    elif family=="dnf":
        args=["vim-enhanced" if a=="vim" else a for a in args]
    flags=[flag for flag,meaning in RULES["flags"].get(family,{}).items()
           if meaning["kind"]=="ignorable" and flag not in ("-q","--quiet","--auto-agree-with-licenses")]
    flag = [RANDOM.choice(flags)] if flags and op=="install" and RANDOM.randrange(2) else []
    return RANDOM.choice(["","sudo ","doas "])+" ".join([head,*flag,*args]),op


def check_messages(messages):
    internal = {op for _,op in forms() if "-" in op}
    for message in messages:
        for op in internal:
            assert not re.search(r"(?<![\w-])"+re.escape(op)+r"(?![\w-])", message), message


def check(count=3000):
    batch=[]
    for _ in range(count):
        line,op=segment()
        actions=[op]
        if op not in ("refresh","update") and RANDOM.randrange(3)==0:
            tail,other=segment()
            line+=RANDOM.choice([" && "," || "," ; "])+tail
            actions.append(other)
        target=RANDOM.choice(["ubuntu","fedora","arch","leap","alpine","tumbleweed"])
        batch.append((line,target,actions))
    browser=json.loads(subprocess.check_output(["node",str(ROOT/"distrobridge-web/engine.cjs")],
                  input=json.dumps([(line,dest) for line,dest,_ in batch]).encode()))
    assert len(batch)==len(browser)
    rendered=0
    for (line,dest,expected),js in zip(batch,browser):
        try:
            result=translate(target_for(dest),[line])
        except BridgeError as exc:
            check_messages([str(exc),js[2]])
            assert exc.code=="NO_EQUIVALENT" and js[:2]==["",exc.code],(line,dest,exc,js)
            continue
        check_messages([*result.notes,*js[8],*(e.issue for e in result.entries)])
        assert [result.output,result.error_code]==js[:2],(line,dest,result,js)
        assert list(result.actions)==expected==js[5],(line,dest,expected,result,js)
        if result.output:
            rendered+=1
            chunks = re.split(r" (?:&&|;|\|\|) |\n", result.output)
            target = target_for(dest)
            prefixes = []
            for action in expected:
                if action == "update" and target.rolling_suse:
                    prefixes.extend(["zypper refresh", "zypper dup"])
                else:
                    prefixes.extend(RULES["commands"][target.manager][action])
            assert len(chunks) == len(prefixes), (line, dest, chunks, prefixes)
            for chunk, prefix in zip(chunks, prefixes):
                assert (chunk.strip("() ")+" ").startswith(prefix+" "), (line, dest, chunk, prefix)
    assert rendered>count*.75
    print(count,"differential cases passed,",rendered,"rendered, zero crashes, disagreements or changed actions")


if __name__=="__main__":
    check()
