"""Safe, preview-only grammar. No subprocess, file expansion or shell evaluation."""
from __future__ import annotations
from dataclasses import dataclass, field
import re
from .host import BridgeError, RULES


def fail(code: str, token: str) -> None:
    raise BridgeError(f"{RULES['errors'][code]}: {token}", code)


@dataclass
class Segment:
    source: str
    action: str
    names: list[str] = field(default_factory=list)
    options: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    before: str = ""
    refresh_first: bool = False


def tokenize(line: str) -> list[str]:
    line = re.sub(r"\\\r?\n", "", line)
    result = []
    word = ""
    quote = ""
    index = 0
    while index < len(line):
        c = line[index]
        index += 1
        if c in "\r\n":
            fail("UNSUPPORTED_SYNTAX", "multiple lines need backslash continuations")
        if c in "$\x60\\<>()":
            fail("UNSUPPORTED_SYNTAX", {"<":"redirect or heredoc", ">":"redirect", "$":"variable or substitution", "\x60":"backtick", "\\":"escape"}.get(c, "subshell") + " " + c)
        if quote:
            if c == quote:
                quote = ""
            else:
                word += c
        elif c in "'\"":
            if result and result[-1] in ("-o","--option") and word.endswith("="):
                fail("NO_EQUIVALENT", result[-1]+" "+RULES["refuseFlags"]["apt"]["-o"])
            if word or line[index:index+1] == c:
                fail("UNSUPPORTED_SYNTAX", "embedded or empty quotes")
            quote = c
        elif c in ";&|" or c.isspace():
            if word:
                result.append(word)
                word = ""
            if c == ";":
                result.append(c)
            elif c in "&|":
                if line[index:index+1] != c:
                    fail("UNSUPPORTED_SYNTAX", "pipe |" if c == "|" else "background &")
                index += 1
                result.append(c+c)
        else:
            word += c
    if quote:
        fail("UNSUPPORTED_SYNTAX", "unclosed quote " + quote)
    return result + ([word] if word else [])


def parse_segment(words: list[str], manager: str, before: str, reviewed: bool) -> Segment:
    notes = []
    if words and words[0].lower() in ("sudo", "doas"):
        wrapper = words.pop(0)
        notes.append(wrapper + " omitted. Administrative privileges may be required.")
        while words and words[0].startswith("-"):
            option = words.pop(0)
            if option in RULES["wrapperValues"]:
                if not words or not re.fullmatch(r"[\w.-]+", words[0]):
                    fail("INVALID_ARGUMENT", option + " needs a user or group")
                words.pop(0)
            elif option not in RULES["wrapperOptions"]:
                fail("UNKNOWN_FLAG", option)
    if not words:
        fail("INVALID_ARGUMENT", "missing command after " + (before or "prompt"))
    binary = words.pop(0).lower()
    head=binary+" "+(words[0] if words else "")
    if head in RULES["sourceNotes"]:
        notes.append(RULES["sourceNotes"][head])
    source = RULES["aliases"].get(binary, binary)
    if binary=="rm":
        if len(words)==2 and words[0]=="-rf" and words[1] in RULES["cleanupPaths"]:
            if words[1] == "/var/lib/apt/lists/*":
                if reviewed or not before or manager != "apk":
                    note = RULES["notes"].get("index-"+manager, RULES["notes"]["index-other"])
                    return Segment("apt", "index-clean", notes=[note], before=before)
                # Legacy strict-mode cache chain retained for frozen regression callers.
                notes.append(RULES["notes"]["index-clean"])
            return Segment(RULES["cleanupPaths"][words[1]],"clean-cache",notes=notes,before=before)
        fail("UNKNOWN_MANAGER","rm (only documented cache directories are recognized)")
    for family, forms in RULES["direct"].items():
        heads = {k.split(maxsplit=1)[1] if " " in k else "": v
                 for k,v in forms.items() if k.split()[0]==binary}
        if not heads:
            continue
        if binary == "xbps-install" and any(x in ("-y", "--yes") for x in words):
            words = [x for x in words if x not in ("-y", "--yes")]
            notes.append("Automatic confirmation omitted. Review prompts at the destination.")
        if words and words[0] in heads:
            action = heads[words.pop(0)]
        elif "" in heads:
            action = heads[""]
        else:
            fail("UNKNOWN_FLAG" if words and words[0].startswith("-") else "UNKNOWN_OPERATION",
                 binary+" "+(words[0] if words else "(missing operation)"))
        native = {v.lower():k for k,v in RULES["extra"][family].items()}
        for arg in words:
            if arg.lower() not in native:
                hint = RULES["installHints"].get(arg.lower(), "") if manager=="apt" else ""
                fail("UNKNOWN_FLAG" if arg.startswith("-") else "UNKNOWN_PACKAGE", (arg+" "+hint).strip())
        return Segment(family, action, [native[x.lower()] for x in words], notes=notes, before=before)
    if source not in RULES["verbs"]:
        if binary not in RULES["recognised"]:
            fail("UNKNOWN_MANAGER",binary)
        fail("UNSUPPORTED_MANAGER",
             binary + (". This is not a system package manager" if binary in ("pip","pip3","npm","gem","yarn","cargo") else "") + ". Use APT, DNF, Pacman, Zypper or APK.")
    verbs = RULES["verbs"][source]
    pair = " ".join(words[:2]).lower()
    if source == "dnf" and pair in RULES["groupForms"]:
        words[:2] = [RULES["groupForms"][pair]]
    elif len(words)>=2 and pair in verbs:
        words[:2] = [pair]
    seg = Segment(source, "", notes=notes, before=before)
    flags = []
    for word in words:
        key = word if source == "pacman" else word.lower()
        if not seg.action and key in verbs:
            if (binary == "apt-cache" and key not in ("show","search")) or (binary == "apt-get" and key in ("show","search","list")):
                fail("UNKNOWN_OPERATION", binary + " " + word)
            seg.action = verbs[key]
        elif word in RULES["refuseFlags"].get(source,{}):
            reason = RULES["refuseFlags"][source][word]
            if source=="apt" and word in ("-f","--fix-broken") and manager=="pacman":
                reason = RULES["notes"]["repair"]
            fail("NO_EQUIVALENT",word+" "+reason)
        elif word in RULES["flags"][source]:
            flags.append(word)
        elif word.startswith("-"):
            hint = RULES["flagHints"].get(word,"") if source=="apt" else ""
            if "--snapshot" in words and word=="--update" and source=="apt":
                hint = RULES["flagHints"]["--snapshot"]
            fail("UNKNOWN_FLAG", (word+" "+hint).strip())
        elif not seg.action:
            fail("UNKNOWN_OPERATION", binary + " " + word)
        elif source=="apk" and seg.action=="remove" and re.match(r"\.[A-Za-z]",word):
            fail("NO_EQUIVALENT",word+" "+RULES["notes"]["apk-virtual"])
        elif seg.action=="group-remove":
            if manager!="dnf" or word.lower() not in RULES["groupNames"] or seg.names:
                fail("NO_EQUIVALENT",binary+" group remove "+word+". "+RULES["notes"]["groupOnly"])
            seg.names.append("development-tools")
        elif source=="apt" and word.endswith(":i386"):
            fail("NO_EQUIVALENT", word+" "+RULES["notes"]["multiarch"])
        elif "*" in word:
            fail("INVALID_ARGUMENT",word+" "+RULES["notes"]["wildcard"])
        elif word.startswith(("/", "./", "../")) or word.endswith((".deb",".rpm",".apk",".pkg.tar.zst")):
            fail("LOCAL_FILE", word)
        elif re.search(r"[=<>]|-\d+\.\d", word) and word.lower() not in RULES.get("literalVersions", []):
            vendor = next((url for key,url in RULES["vendors"].items() if word.startswith((key+"=",key+"-"))), "")
            fail("VERSION_PIN",word+(" "+RULES["notes"]["versionVendor"]+" "+vendor if vendor else ""))
        elif word.startswith("@") or " " in word or seg.action == "group-install":
            if source != "dnf" or word.lower() not in RULES["groupNames"] or seg.action not in ("install","group-install"):
                fail("GROUP", word)
            seg.action = "group-install"
            seg.names.append("build-essential")
        elif not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9+._-]{0,126}", word):
            fail("INVALID_ARGUMENT", word)
        else:
            seg.names.append(word.lower())
    if not seg.action:
        fail("UNKNOWN_OPERATION", binary + " needs an operation")
    if seg.action=="group-remove":
        if not seg.names:
            fail("NO_EQUIVALENT",RULES["notes"]["groupOnly"])
        seg.names.clear()
    if source=="apk" and seg.action=="update" and seg.names:
        fail("NO_EQUIVALENT", RULES["notes"]["apk-upgrade"])
    if source=="apt":
        if "--purge" in flags:
            if seg.action=="remove":
                seg.action="purge"
            elif seg.action=="install" and reviewed:
                notes.extend([RULES["notes"]["purge-install"], RULES["notes"]["purge-scope"]])
            elif seg.action!="purge":
                fail("UNKNOWN_FLAG","--purge")
        if "--auto-remove" in flags or "--autoremove" in flags:
            if seg.action not in ("remove","purge"):
                fail("NO_EQUIVALENT",RULES["notes"]["removalOnly"])
            seg.action="recursive-remove" if seg.action=="purge" else "remove-deps"
        flags=[x for x in flags if x not in ("--purge","--auto-remove","--autoremove")]
    for word in flags:
        flag = RULES["flags"][source][word]
        if flag.get("action", seg.action) != seg.action:
            fail("UNKNOWN_FLAG", word)
        if "replace" in flag:
            seg.action = flag["replace"]
            continue
        if "managers" in flag and manager not in flag["managers"]:
            fail("NO_EQUIVALENT", word+" requires matching refresh or upgrade behavior.")
        if source=="apk" and word=="--no-network" and manager!="apk":
            notes.append(RULES["notes"]["offline-remove"])
            continue
        if source=="apk" and word in ("--upgrade","--update","-U") and manager=="apt":
            seg.refresh_first |= word!="--upgrade"
            notes.append("Verify the APT install policy. "+flag["note"])
            continue
        warning = flag.get("warnings", {}).get(manager)
        if warning:
            notes.append(RULES["notes"][warning])
        option = flag.get("emit",{}).get(manager)
        if option and option not in seg.options:
            seg.options.append(option)
        notes.append(word + (" mapped to " + option if option else " omitted. " + flag["note"]))
    if seg.action == "unsafe":
        fail("UNSAFE_REFRESH", "pacman -Sy")
    if seg.action=="reinstall" and manager=="pacman":
        notes.append(RULES["notes"]["arch-reinstall"])
    if seg.action=="clean-cache" and manager=="pacman":
        notes.append(RULES["notes"]["pacman-cache"])
    if seg.action=="bare-list":
        fail("NO_EQUIVALENT", RULES["notes"][seg.action])
    if seg.action == "group-install":
        if len(seg.names) != 1:
            fail("GROUP", "use one development group")
        seg.source = "apt"
    return seg


def parse(tokens: list[str], manager: str, reviewed: bool = False) -> list[Segment]:
    if tokens[:1] == ["--"]:
        tokens = tokens[1:]
    if len(" ".join(tokens)) > 8192:
        fail("LIMIT", "8192 characters")
    if len(tokens) == 1:
        tokens = tokenize(tokens[0].strip())
    if tokens and tokens[0].lower()=="run":
        tokens=tokens[1:]
    parts = []
    words = []
    before = ""
    for word in [*tokens, ""]:
        if word in ("&&",";","||",""):
            parts.append(parse_segment(words, manager, before, reviewed))
            words, before = [], word
        else:
            words.append(word)
    if sum(len(p.names) for p in parts) > 512:
        fail("LIMIT", "512 packages")
    merged = []
    for seg in parts:
        if (manager in RULES["refreshIncluded"] and merged and merged[-1].action=="refresh"
                and seg.before=="&&" and seg.action in ("update","full") and merged[-1].before!="||"):
            previous=merged.pop()
            seg.before=previous.before
            seg.notes=previous.notes+seg.notes
        if manager == "pacman" and merged and merged[-1].action == "refresh" and seg.action == "install" and seg.before in ("&&",";"):
            if merged[-1].before=="||":
                fail("NO_EQUIVALENT","conditional refresh after || cannot be merged safely")
            prev = merged.pop()
            seg.action = "upgrade-install"
            seg.before = prev.before
            seg.notes = prev.notes + seg.notes
        merged.append(seg)
    return merged
