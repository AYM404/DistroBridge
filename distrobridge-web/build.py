"""Build the offline page from the original DistroBridge Python project."""
import base64
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root))
from distrobridge.core import CATALOG, VARIANTS, COMMANDS, VERBS, REVERSE, RULES
from distrobridge.host import TARGETS, RELEASES, SNAPSHOTS
from distrobridge.inventory import CONFIG
from distrobridge.profiles import PRESETS

# Store names once. Equal spellings share a five-bit mask; aliases are deltas.
families = list(REVERSE)
index = {key:i for i,key in enumerate(CATALOG)}
rows = []
for key,names in CATALOG.items():
    mask=sum(1<<i for i,m in enumerate(families) if names.get(m)==key)
    delta=[item for i,m in enumerate(families) if m in names and names[m]!=key for item in (i,names[m])]
    rows.append([key,mask,*delta])
releases = {}
for key,v in RELEASES.items():
    overrides = {app:name for app,name in v["overrides"].items() if CATALOG[app].get(v["manager"])!=name}
    releases[key] = dict(checked=v["checked"],overrides=overrides,missing=sorted(index[x] for x in v["missing"]))
aliases = {m:{k:app for k,app in mapping.items() if k != CATALOG[app].get(m)}
           for m,mapping in REVERSE.items()}
# Use the shipped Debian installation ranking. Unranked packages follow alphabetically.
rank = {name: i for i, name in enumerate(SNAPSHOTS["top"])}
order = sorted(CATALOG, key=lambda app: (rank.get(CATALOG[app].get("apt"), len(rank)), app))
data = dict(rows=rows, popularity=[index[app] for app in order], variants=VARIANTS, reverse=aliases, targets=TARGETS, presets=PRESETS,
            rules=RULES,releases=releases,matched=[index[x] for x in SNAPSHOTS["nameMatches"]])
data["stores"] = CONFIG["stores"]
data["ambiguous"] = CONFIG["ambiguous"]
data["inventoryAliases"] = CONFIG["aliases"]
data["inventorySchema"] = json.loads((root / "distrobridge/inventory.schema.json").read_text(encoding="utf8"))
page = (here / "page.html").read_text(encoding="utf8")
for font in ("inter", "jetbrains-mono"):
    path = here / "fonts" / font
    encoded = base64.b64encode((path / f"{font}-latin-wght-normal.woff2").read_bytes()).decode()
    page = page.replace(f"__{font}__", encoded)
    page += "\n<!--\n" + (path / "LICENSE").read_text(encoding="utf8").replace("--","- -") + "\n-->"
page = page.replace("__DATA__", json.dumps(data,separators=(',',':')).replace("<", "\\u003c"))
page = page.replace("__CSS__", (here / "style.css").read_text(encoding="utf8"))
for script in ("planner", "inventory", "guide", "art", "app"):
    page = page.replace(f"__{script}__", (here / f"{script}.js").read_text(encoding="utf8"))
script_body = page.split("<script>", 1)[1].split("</script>", 1)[0]
digest = base64.b64encode(hashlib.sha256(script_body.encode()).digest()).decode()
page = page.replace("__SCRIPT_HASH__", digest)
(root / "DistroBridge.html").write_text(page, encoding="utf8")
print(f"Built DistroBridge.html with {len(CATALOG)} portable apps and {len(TARGETS)} targets.")
