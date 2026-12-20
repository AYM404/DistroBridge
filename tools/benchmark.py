"""Score exact, independently specified commands and diagnostic codes."""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from distrobridge.core import translate
from distrobridge.host import BridgeError, target_for


def run(split: str) -> bool:
    cases = [json.loads(line) for line in (ROOT / f"tests/corpus/{split}.jsonl").read_text(encoding="utf8").splitlines()]
    inputs = [(x["input"],x["target"]) for x in cases]
    assert len(inputs)==len(set(inputs)) and len(inputs)>0
    independent = split=="independent"
    if independent:
        assert len(set(x["input"] for x in cases)) == len(cases) >= 300
        assert all(x["url"].startswith("https://") and x["fetched"] for x in cases)
        for source in ("dev","held","extended-dev","extended-held"):
            regressions = (ROOT / f"tests/corpus/{source}.jsonl").read_text(encoding="utf8")
            assert not {json.loads(s)["input"] for s in regressions.splitlines()}.intersection(x["input"] for x in cases)
    reviews = {}
    if independent:
        # The published 3.1 corpus stays byte-for-byte intact. Only previously
        # refused inputs may receive separately reviewed expectations.
        for line in (ROOT/"tests/corpus/review-3.2.jsonl").read_text(encoding="utf8").splitlines():
            item = json.loads(line)
            index = item["case"] - 1
            assert 0 <= index < len(cases) and index not in reviews
            original = cases[index]
            assert original["input"] == item["input"] and original.get("expected_error_code")
            assert sum(k in item for k in ("community","expected_output","expected_error_code")) == 1
            reviews[index] = item
    changed = rendered = correct_outputs = alternatives = added = 0
    js = json.loads(subprocess.check_output(["node",str(ROOT/"distrobridge-web/engine.cjs")],input=json.dumps(inputs).encode()))
    assert len(js)==len(cases)
    misses = silent = vague = differences = 0
    for index,(case, (line,target), browser) in enumerate(zip(cases,inputs,js)):
        assert ("expected_output" in case) != ("expected_error_code" in case)
        expected = [case.get("expected_output",""),case.get("expected_error_code","")]
        review = reviews.get(index,{})
        if "expected_output" in review:
            expected = [review["expected_output"],""]
        elif "expected_error_code" in review:
            expected = ["",review["expected_error_code"]]
        community = ""
        try:
            result = translate(target_for(target),[line])
            community = result.community
            cli = [result.output,result.error_code,",".join(e.requested for e in result.unresolved),bool(result.notes),result.action,list(result.actions),result.messages["warn"]]
        except BridgeError as error:
            cli = ["",error.code,str(error),False]
        differences += cli[:2] != browser[:2]
        if independent:
            # Inspect the emitted executable and verb as well as the planner labels.
            prefix = {("arch","install"):"pacman -S --needed ", ("ubuntu","install"):"apt-get install ",
                      ("fedora","reinstall"):"dnf reinstall "}[(target,case["action"])]
            if expected[0].startswith("apt-get update && apt-get install "):
                assert target=="ubuntu" and line.startswith("apk add --update ")
                prefix = "apt-get update && apt-get install "
            changed += any((len(r)>4 and (r[4]!=case["action"] or r[5]!=[case["action"]]))
                           or (r[0] and (not r[0].startswith(prefix) or any(s in r[0][len(prefix):] for s in (";","&","|","\n","\r"))))
                           for r in (cli,browser))
            if "warning" in review:
                assert cli[6] == browser[6] and any(review["warning"] in msg for msg in cli[6]), line
            rendered += bool(cli[0])
            added += bool(cli[0]) and "expected_error_code" in case
            browser_community = browser[7] if len(browser)>7 else ""
            differences += community != browser_community
            alternatives += bool(community)
            assert community == review.get("community",""), (line,community)
            assert not (community and cli[0]), line
            correct_outputs += bool(expected[0]) and cli[:2]==browser[:2]==expected
            # Routine notes and omitted wrapper messages never excuse a wrong output.
            silent += any(r[0] and r[0]!=expected[0] and not r[6] for r in (cli,browser))
        if any(r[:2]!=expected for r in [cli,browser]):
            misses += 1
            print(line,target,"expected",expected,"got",cli[:2],browser[:2])
        if not independent:
            silent += any(r[0] and r[0]!=expected[0] and not r[3] for r in (cli,browser))
        vague += any(r[1] and (not r[2].strip() or r[2].strip().lower() in ("blocked","translation blocked","error")) for r in (cli,browser))
    accuracy = (len(cases)-misses)/len(cases)
    print(f"{split} {len(cases)-misses}/{len(cases)} ({accuracy:.2%}), silent {silent}, vague {vague}, disagreements {differences}")
    if independent:
        print(f"Rendered {rendered}, exact commands {correct_outputs}, exact refusals {len(cases)-misses-correct_outputs}, changed actions {changed}")
        print(f"Coverage {rendered}/{len(cases)} ({rendered/len(cases):.2%}), recovered {added}/258, AUR previews {alternatives}, unresolved {len(cases)-rendered-alternatives}")
        original = sum("expected_output" in c for c in cases)
        promised = sum("expected_output" in c for c in reviews.values())
        assert original == 97 and promised >= 166
        assert correct_outputs == original+promised and added == promised, "Lost installation coverage"
    return accuracy>=.95 and not (silent or vague or differences or changed)


def fresh():
    """Measure preview availability only. No output here is a reference answer."""
    import re
    corpus = ROOT / "tests/corpus"
    def key(line):
        command = " ".join(line.lower().split())
        return re.sub(r"^(?:run )?(?:sudo )?", "", command).replace("apt-get ", "apt ").replace(" -y ", " ")
    def read(path):
        return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    cases = read(corpus / "fresh.jsonl")
    keys = {key(c["input"]) for c in cases}
    assert len(keys) == len(cases) >= 100
    for path in corpus.glob("*.jsonl"):
        if path.name != "fresh.jsonl":
            assert keys.isdisjoint(key(c["input"]) for c in read(path) if "input" in c)
    inputs = [[c["input"], c["target"], True] for c in cases]
    js = json.loads(subprocess.check_output(["node",str(ROOT/"distrobridge-web/engine.cjs")], input=json.dumps(inputs).encode()))
    assert len(js) == len(cases)
    totals = Counter()
    groups = {}
    for case, browser in zip(cases, js):
        assert case["url"].startswith("https://") and case["fetched"]
        try:
            plan = translate(target_for(case["target"]), [case["input"]], reviewed=True)
            output, code, community = plan.output, plan.error_code, plan.community
        except BridgeError as exc:
            output, code, community = "", exc.code, ""
        assert [output, code, community] == [*browser[:2], browser[7] if len(browser)>7 else ""], case
        assert not (community and output)
        assert output or code
        status = "rendered" if output else "community" if community else "blocked"
        totals[status] += 1
        groups.setdefault(case["kind"], Counter())[status] += 1
    assert set(groups) == {"tutorial", "Dockerfile", "forum"}
    for name, counts in [*groups.items(), ("fresh", totals)]:
        n = sum(counts.values())
        print(f"{name} {counts['rendered']}/{n} ({counts['rendered']/n:.2%}) rendered, {counts['community']} AUR, {counts['blocked']} blocked")


def v2():
    cases = [json.loads(line) for line in (ROOT/"tests/corpus/v2.jsonl").read_text(encoding="utf8").splitlines()]
    assert len(cases) == len({c["input"] for c in cases}) == 300
    assert Counter(c["kind"] for c in cases) == {"CI":120,"docs":90,"Q&A":90}
    assert sum(c["expected_output"]=="REFUSE" for c in cases)<=90
    assert sum(c["target"]!="arch" for c in cases)>=75
    for split in ("dev","held","extended-dev","extended-held","independent","fresh"):
        previous = [json.loads(line) for line in (ROOT/f"tests/corpus/{split}.jsonl").read_text(encoding="utf8").splitlines()]
        for key in ("input","url"):
            assert {r.get(key) for r in previous}.isdisjoint(c[key] for c in cases)
    return score_labels(cases)


def v3():
    from urllib.parse import urlsplit
    root = ROOT / "tests/corpus"
    cases = [json.loads(s) for s in (root / "v3.jsonl").read_text(encoding="utf8").splitlines()]
    assert len(cases) == len({c["input"] for c in cases}) == len({c["url"] for c in cases}) == 100
    assert sum(c["target"] in {"fedora-44","tumbleweed","debian-13","alpine-3.25"} for c in cases) >= 40
    hosts = {urlsplit(c["url"]).hostname for c in cases}
    assert hosts == {"superuser.com","stackoverflow.com","serverfault.com"}
    for path in root.glob("*.jsonl"):
        if path.stem == "v3":
            continue
        previous = [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
        assert hosts.isdisjoint(urlsplit(r.get("url","")).hostname for r in previous)
        assert {r.get("input") for r in previous}.isdisjoint(c["input"] for c in cases)
    return score_labels(cases)


def score_labels(cases):
    inputs = [(c["input"],c["target"],True) for c in cases]
    js = json.loads(subprocess.check_output(["node", str(ROOT/"distrobridge-web/engine.cjs")],input=json.dumps(inputs).encode()))
    assert len(js)==len(cases)
    groups = {}
    # A warning by itself cannot make a different command acceptable.
    # Keep outputs distinct from exact matches and never replace a frozen label.
    for number, (case, browser) in enumerate(zip(cases,js),1):
        try:
            p = translate(target_for(case["target"]), [case["input"]], reviewed=True)
            output, code = p.output, p.error_code
            cautions = p.messages["warn"]
        except BridgeError as exc:
            output, code, cautions = "", exc.code, []
        assert [output,code]==browser[:2], (case,output,code,browser)
        if output:
            if output==case["expected_output"]:
                status="exact"
            else:
                status="warned difference" if cautions and browser[6] else "silent"
        elif case["expected_output"]=="REFUSE":
            status="correct refusal" if code==case["error_code"] else "different diagnostic"
        else:
            status="wrong refusal"
        if status not in ("exact","correct refusal"):
            print(number,status,case["input"],"->",output or code, cautions[:1])
        for group in ("all",case["kind"],case["target"]):
            groups.setdefault(group,Counter())[status]+=1
    for group, counts in groups.items():
        n = sum(counts.values())
        print(group,n," ".join(f"{key} {counts[key]} ({counts[key]/n:.2%})" for key in
              ["exact","warned difference","correct refusal","different diagnostic","wrong refusal","silent"]))
    return not groups["all"]["silent"]


if __name__=="__main__":
    if sys.argv[1:] in (["v3"],["v3","--report"]):
        raise SystemExit(int(not v3()))
    if "v2" in sys.argv[1:]:
        raise SystemExit(int(not v2()))
    if sys.argv[1:] in (["--fresh"],["fresh"],["--report"],["fresh","--report"],["--report","fresh"],["--fresh","--report"]):
        fresh()
        raise SystemExit(0)
    if sys.argv[1:]==["--independent"]:
        raise SystemExit(int(not run("independent")))
    splits = ["dev","held","extended-dev","extended-held"]
    if len(sys.argv)==1:
        subsets=[{json.loads(line)["input"] for line in (ROOT/f"tests/corpus/{s}.jsonl").read_text(encoding="utf8").splitlines()} for s in splits]
        assert sum(map(len,subsets)) == len(set.union(*subsets)), "Input overlap between splits"
        assert len(set.union(*subsets))>=300, "At least 300 distinct inputs required"
        assert sum(len((ROOT/f"tests/corpus/{s}.jsonl").read_text(encoding="utf8").splitlines()) for s in ("dev","held"))>=300
    raise SystemExit(int(not all([run(s) for s in sys.argv[1:] or splits])))
