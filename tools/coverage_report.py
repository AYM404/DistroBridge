"""Export the public-example comparison without executing commands."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from distrobridge.core import translate
from distrobridge.host import target_for, BridgeError, RULES


def report(path, split="independent"):
    blocked = []
    with path.open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Case","Input","Destination","Baseline result" if split=="independent" else "Source type","status","preview","Community preview only","Review notes","Source URL","Fetched"])
        for i, line in enumerate((ROOT/f"tests/corpus/{split}.jsonl").read_text(encoding="utf8").splitlines(),1):
            case = json.loads(line)
            output = alternative = ""
            try:
                result = translate(target_for(case["target"]),[case["input"]],reviewed=True)
                output, alternative = result.output, result.community
                notes = list(result.messages["warn"])
                if alternative:
                    notes.append(RULES["aurNote"])
                else:
                    notes.extend(f"{entry.requested} - {entry.issue}" for entry in result.unresolved)
            except BridgeError as exc:
                notes = [str(exc)]
            status = "AUR review" if alternative else "Blocked"
            if output:
                status = "Preview" if split == "fresh" else (
                    "Original translation" if "expected_output" in case else "New translation")
            if status == "Blocked":
                reason = " ".join(notes).replace("|", " / ").replace("\n"," ")
                blocked.append(f'| [{i}]({case["url"]}) | {case["target"]} | `{case["input"]}` | {reason} |')
            writer.writerow([i,case["input"],case["target"],case.get("expected_output") or case.get("expected_error_code",case.get("kind")),
                             status,output,alternative," | ".join(dict.fromkeys(notes)),case["url"],case["fetched"]])
    return blocked


if __name__ == "__main__":
    docs = ROOT / "docs"
    if (docs / "distrobridge").is_dir():
        docs /= "distrobridge"
    lines = ["# Known unsupported commands", "",
             "These cases produced neither a native command nor a community alternative. "
             "The case numbers link to the sources. Some examples are historical or invalid. "
             "See the two CSV files for all results, including review-only alternatives."]
    for split, title, filename in [("independent", "Original sample", "DistroBridge-coverage.csv"),
                                   ("fresh", "Fresh sample", "DistroBridge-fresh.csv")]:
        blocked = report(ROOT / filename, split)
        lines += ["", f"## {title} ({len(blocked)})", "", "| Case | Target | Input | Reason |",
                  "| --- | --- | --- | --- |", *blocked]
    (docs / "KNOWN-UNSUPPORTED.md").write_text("\n".join(lines)+"\n", encoding="utf8")
