# System inventory verification · 3.5.0

## Scope and findings

The baseline was the local Phase 1 implementation at 84cf677. Before changes, 104 Linux Python tests and 15 Node tests passed. Additional regression tests exposed missing behavior.

- Catalog matches were counted independently of the destination. Both interfaces now check individual IDs with their existing restore planners. A changed destination clears incompatible selections. The CLI rejects incompatible profile requests. A successful preview does not prove installability, publisher trust or compatibility between a set of packages.
- A small category list excluded GCC, Clang, Node.js, nginx, Zsh and pip. The filter already included VS Code and Docker Engine. The list now uses portable IDs, plus Flatpak application and Debian editor-section evidence. CLI summaries distinguish tools, desktop apps, system components, libraries and unknowns. These are estimates. Unclassified entries stay in full inventories.
- A translation alias could turn ambiguous package names into confident inventory matches. These names now stay unmapped, including when importing an older recognized record. Native names are preserved. The [Debian vim-nox package](https://packages.debian.org/trixie/vim-nox) maps to Vim with a build warning. The scanner uses the existing Flatpak ID table plus individual entries such as [Kate](https://flathub.org/apps/org.kde.kate). The [OBS Snap](https://snapcraft.io/obs-studio) is unofficial. Matching an ID is not publisher verification.
- RPM records alone lack install reasons. Signing keys are skipped. Additional evidence comes from [DNF5 repoquery](https://dnf5.readthedocs.io/en/latest/commands/repoquery.8.html), [DNF4 query tags](https://github.com/rpm-software-management/dnf/blob/master/dnf/cli/commands/repoquery.py), [DNF5 state](https://dnf5.readthedocs.io/en/latest/misc/system-state.7.html) or [Zypper filters](https://manpages.opensuse.org/Tumbleweed/zypper/zypper.8.en.html). The fallback for libzypp reads positive entries from AutoInstalled. A missing entry cannot confirm manual installation. DNF5 state version 1.0 uses packages and groups together. Conflicting query records, group-only, external or missing evidence remain unknown.
- Python previously flushed buffered output after the consumer exited. A real pipe to head returned 120. The CLI now handles the closed pipe and preserves an already completed command’s failure status. The retest returned 0.
- Duplicate, ambiguous and malformed records, forged matches, formula-like CSV values, sensitive metadata and disabled Snap revisions have regression coverage. Exports use version-1 schemas. The offline importer checks input bounds and mappings and renders text. Identical duplicates merge and conflicting duplicates are rejected.

## Real Linux scans

Ubuntu ran as an ordinary WSL user. Other checks used official Linux image layers, unpacked into disposable directories with Bubblewrap, isolated networking, a read-only root, a temporary scratch filesystem and a borrowed Python interpreter. These tested the native package tools and databases, without installing software or booting desktop sessions. IDs below are image configuration SHA-256 prefixes. Timing is median wall time for three scans. Counts are observations on these systems, not general accuracy estimates.

| System | Image ID | Recognized / records | Manual / dependency / unknown | Scan ms |
| --- | --- | ---: | ---: | ---: |
| Ubuntu 26.04 | WSL | 708 / 1062 | 29 / 1033 / 0 | 1904 |
| Debian 13 | f1952adcbdce | 78 / 78 | 0 / 78 / 0 | 40 |
| Arch 20261213.0.638843 | 815bb91015ca | 43 / 137 | 1 / 136 / 0 | 36 |
| Fedora 44 | 6e30e4af8c68 | 23 / 146 | 21 / 125 / 0 | 129 |
| openSUSE Leap 16.0 | 1e1538ed1f1f | 54 / 115 | 0 / 88 / 27 | 143 |
| Tumbleweed 20261220 | 0aeab3b2489e | 54 / 118 | 0 / 90 / 28 | 118 |
| Alpine 3.23.8 | 164b5c6a230f | 1 / 16 | 6 / 0 / 10 | 1.3 |

Each check covered identity, manager, architecture, presence of versioned native rows, reason values, JSON round-trip, CSV row count and private file permissions. These are smoke checks, not independent verification of each record. Timeouts, permission denial and missing tools were simulated. Fedora exercised DNF5 state and the SUSE images exercised automatic marks. DNF4 and isolated manager query parsing have fixture coverage only.

### Comparable Ubuntu measurements

| Recognized subset | Before | After |
| --- | ---: | ---: |
| All records | 708/1062 (66.7%) | 708/1062 (66.7%) |
| Explicit marks | 23/29 (79.3%) | 23/29 (79.3%) |
| Apps-only filter | 3/3 | 6/6 |
| Dependency or library | 686/1034 (66.3%) | 686/1034 (66.3%) |

Only 142 records had Arch restore previews. The 354 unmatched entries in the baseline comprised 201 dependency libraries, 147 other dependencies and six uncategorized manual marks. The filter’s denominator changed. It cannot measure application recall. The historical 1,398-package Debian system was unavailable.

| Measurement | Baseline | Updated |
| --- | ---: | ---: |
| Median scan / JSON / CSV ms | 1821 / 3.48 / 5.67 | 1904 / 2.65 / 6.07 |
| Scanner subprocesses | 3 | 3 |
| Python peak RSS KiB | 30736 | 32696 |
| Offline Edge, 5000 rows, import / search / reset and filter ms | 153 / 16 / 34 | 205 / 23 / 57 |

Browser timings are single runs including automation overhead, with 30 visible records per page. The results show variation, not a demonstrated speedup.

## Verification and remaining gaps

- Linux passed 126 Python tests. Windows passed 123 with three POSIX skips. Node passed 16 tests. The browser exercise included both themes, 1360, 390 and 320 px widths, keyboard selection, source and match filters, sorting, pagination, download, empty and malformed inputs, duplicate handling, axe checks and unexpected request and console error checks.
- The two planners agreed on 187,746 inventory eligibility decisions and 406,065 translation cases. All 570 labeled regression cases passed. The independent suite matched 355 expected outcomes, including 92 refusals. The separate fresh sample rendered 70 of 175. The v2 and v3 reports recorded zero silent cases, with two v2 wrong refusals and none in v3. These translation scores do not measure inventory accuracy.
- The Linux Snap service returned an empty list. There were no installed Snap apps or Flatpak installation available for end-to-end verification. Branches, revisions, scopes, duplicate records and disabled status used synthetic data. Real populated stores and DNF4 require follow-up. Optional discovery of unmanaged software remains deferred to avoid guessing from filenames.
- Suitable for branch testing. Hold general release until CI and tests with populated stores and DNF4 are reviewed. No OS migration or automatic restore was added.

## Reproduce

From the source directory, use a regular Linux account. The inventory check writes disposable export files. The catalog validator can use an existing index cache. Browser tests require Playwright, axe-core and Edge locally or Chromium with CI set.

```sh
python3 -B -m unittest discover -s tests
python3 -B tools/inventory_check.py
python3 -B tools/build.py
python3 -B distrobridge-web/build.py
node --test distrobridge-web/planner.test.cjs
node distrobridge-web/browser.mjs
python3 -B distrobridge-web/check.py
python3 -B tools/invariants.py
python3 -B tools/fuzz.py
python3 -B tools/benchmark.py --independent
python3 -B tools/benchmark.py --fresh
python3 -B tools/benchmark.py v2 --report
python3 -B tools/benchmark.py v3 --report
python3 -B tools/validate_catalog.py --cache /path/to/indexes
python3 -B dist/distrobridge.pyz scan --target arch
```

The inventory CI matrix uses Docker with a read-only root and a non-root user. It is separate from the existing package transaction tests. See [usage](USAGE.md) and [security](../SECURITY.md) before sharing diagnostic information.
