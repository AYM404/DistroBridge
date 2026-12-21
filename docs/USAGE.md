# Using DistroBridge

## System inventory

Use Python 3.10 or newer on Linux. From this checkout, run `pipx install .` to install the CLI, or use `python3 -B -m distrobridge` in place of `distrobridge` below. For the standalone CLI, run `python3 tools/build.py` and use `python3 dist/distrobridge.pyz`. Rebuild the matching page with `python3 distrobridge-web/build.py`.

```sh
distrobridge detect --json
distrobridge scan --help
distrobridge scan
distrobridge scan --all
distrobridge scan --target arch
distrobridge scan --target fedora --profile apps.json --select git
distrobridge scan --apps-only
distrobridge scan --manager flatpak
distrobridge scan --json
distrobridge scan --export inventory.json
distrobridge scan --export inventory.csv
```

Run as a normal user. The dashboard shows up to 20 rows. JSON and file exports include all records in the selected scope. Use a new filename for each export. CSV contains package rows only. Import the [inventory JSON format](../distrobridge/inventory.schema.json) to include system facts, warnings and checked sources. A successful source can be empty. Check warnings even on success. If all sources are unavailable, scan returns 1.

| Source | Local evidence | Installation reason |
| --- | --- | --- |
| apt | Installed DPKG records and APT automatic marks | Manual or dependency when the marks query succeeds |
| pacman | Installed package information | Explicit or dependency when recorded |
| dnf | Installed RPMs, isolated repoquery or local DNF5 state | User is manual. Strong and weak dependencies are dependencies. Group and external reasons remain unknown. |
| zypper | Installed RPMs and isolated XML package queries, or libzypp automatic marks | Explicit and automatic when available. An absent automatic mark alone proves nothing. |
| rpm | RPM database on image-based systems | Unknown, only identical native names in both DNF and Zypper catalog columns can map |
| apk | Installed database and world constraints | Direct world entries are manual, others unknown |
| flatpak | Local application IDs, excluding runtimes | Unknown |
| snap | Installed snaps, excluding publisher data | Unknown |

By default the scanner checks the detected native source plus Flatpak and Snap. Use `--manager` for one source. A source describes the inventory database and does not prove repository origin. Categories use reviewed portable IDs and package metadata. The apps-only filter keeps classified tools and Flatpak applications outside known dependencies. It cannot identify every application. The full scan retains unclassified and unmapped packages.

### Destination and classification

The terminal shows records and unique IDs separately. A recognized package can have no install mapping for Arch, for example Debian’s base-files. With `scan --target arch`, the dashboard counts records with a nonempty, unblocked restore preview. A mapping is subject to the same package and release caveats as a normal preview. The CLI refuses incompatible `--select` entries. The target never changes inventory JSON or CSV. Use the human-readable command to see the count.

`--apps-only` uses a curated tool and application list, Flatpak app evidence and DPKG section metadata. The full scan also includes dependencies, libraries, system components and unknowns. A manual mark alone does not imply an app. Terminal details include available Flatpak branches and installation scopes and Snap revision, channel and status. Disabled revisions are excluded from inventory rows. Identical source, name, version and architecture records share one row. Store details stay out of version-1 inventory files.

### Review and export

1. Open `DistroBridge.html` and choose **Inventory**. Use **Open inventory** to choose a CLI inventory JSON file. A restore profile is a different format.
2. Choose a destination to clear incompatible selections and disable their checkboxes. Any destination keeps the catalog-only workflow. Sort by package name or source. Search names and categories. Filter by source or choose **Unmapped** to see records requiring manual research. Missing catalog entries cannot be selected. **Select matching apps** includes every filtered page. Selection follows portable IDs across sources.
3. Export the profile. If multiple parts appear, download each. Every part is an independent version-1 profile with up to 512 apps and 64 KiB. **Clear inventory** removes the current report and selection.
4. Preview each part with `distrobridge restore apps.json --target arch`. A local restore without a target can change packages. Use `--dry-run` when reviewing local changes.

Alternatively, after confirming the portable IDs in a scan, use `distrobridge scan --profile apps.json --select git firefox`. The command checks installed software again. It refuses IDs absent from the scan.

The browser accepts up to 16 MiB and 50,000 records. For a large report, scan individual managers. Treat exported inventory files as private. They reveal installed software and system details.

## Browser workflow

A portable name is a shared app identifier. For example, `pip` can become `python3-pip`, `python-pip` or `py3-pip`. Missing names block the command. Look up alternatives through the store links and check who publishes the software. The AUR contains community-maintained build recipes. DistroBridge never adds repositories or executes pasted commands.

The catalog opens with 98 popular apps and tools. Tick **Show all** to search every entry, including libraries. Popularity follows the [Debian installation ranking](https://popcon.debian.org/by_inst) for names in the bundled top 1,500. Remaining names follow alphabetically. This ranking reflects Debian installations, including dependencies. The app list is curated separately. Choose A–Z or Z–A for lexical sorting.

Use the destination picker in Catalog, Presets, Guide or My list. It updates the other views too. On small screens Catalog shows one target at a time and 12 apps per page. Click a preset's Customize row to select individual apps. Drag the handles in My list or use its move buttons. Export JSON before closing the tab. Import replaces the active list and offers Undo.

<img src="../screens/mobile-catalog.png" width="320" alt="Mobile catalog with target-specific names">

The browser keeps the last target, theme and 20 commands copied from Translate in local storage where available. Clear commands in History. Avoid secrets. A shared URL stores the input in its fragment. Anyone with the URL can read it. A local server URL works only on the same computer. For an offline copy, share the fragment and paste it into the source field. Opening an external search link sends the lookup term to that site.

Shell script export uses the resolved package names. Review it on the destination before running it. Removals and system upgrades stay commented out. A script assumes the appropriate package manager, repositories and permissions. The browser cannot inspect your host.

To serve the same page locally, run `python3 distrobridge-web/serve.py` and open [the local site](http://127.0.0.1:5180/). Use `python` on Windows. For static hosting, serve DistroBridge.html as the entry page.

## Command-line demo

Python 3.10+ and the standard library are enough. The wheel is also installable using `pipx install .` from the release folder. Substitute `python3 -m distrobridge` from source or `python3 dist/distrobridge.pyz` for the installed command.

```sh
python3 dist/distrobridge.pyz demo
python3 dist/distrobridge.pyz translate --to arch -- sudo apt install -y Git
python3 dist/distrobridge.pyz restore web --target fedora
python3 dist/distrobridge.pyz create wishlist.json git python3-pip fd-find
python3 dist/distrobridge.pyz restore wishlist.json --target arch --json
```

### Moving to a new Linux PC

On the source machine run `distrobridge detect`, `distrobridge doctor --offline`, then `distrobridge init` and choose export. An empty package selection exports all recognized installed packages, including dependencies. Use a fresh filename. Review the file and transfer it to the destination. Choose restore in the wizard to preview a destination. For a local plan use `distrobridge restore apps.json --dry-run`. Only when ready, `distrobridge restore apps.json` can apply the install locally.

Profiles store selections only. Versions, repositories, configuration, accounts, services and application data remain on the source machine. A profile is UTF-8 JSON up to 64 KiB with up to 512 package names. For example, `{"version":1,"source":"manual","apps":["git","pip","fd"]}`. Prefer portable names. An unrecognized app stays unresolved.

| Commands | Behavior |
| --- | --- |
| demo, catalog [term], presets | Compare five plans, look up native names or inspect a preset |
| init, create, export, restore | Guided preview, manual list, detected inventory or install plan |
| translate --to TARGET -- COMMAND | One native command, preview only |
| install, remove, search, refresh, update | Local operations by default. Use --target, --dry-run or --json to preview |
| detect, doctor | Identify the host and inspect tools. Doctor can contact a mirror unless --offline is set |
| completion bash, completion zsh, completion fish | Print a script for top-level command completion. Source it in the matching shell |

Local changes require a supported Linux host. The default confirmation is No. The CLI's own --yes bypasses its prompt. Native prompts may remain. Unresolved names block the plan unless --skip-unresolved is explicitly set for install or restore. A failed transaction can leave earlier changes in place. Direct install and remove support carefully validated literal names via native:NAME. Exit codes include 0 for success, 1 for failed diagnostics, 2 for invalid or blocked input, 3 for cancellation and 130 for interruption.

## Coverage and sources

### Distributions and commands

- The catalog includes 2,155 portable entries, including store-only and unmapped apps. The [distribution reference](DISTRIBUTIONS.md) explains the 68 distributions and 87 choices, including editions, aliases and releases.
- The main package families are [APT](https://manpages.debian.org/stable/apt/apt-get.8.en.html), [DNF](https://dnf5.readthedocs.io/en/latest/commands/index.html), [Pacman](https://man.archlinux.org/man/pacman.8.en), [Zypper](https://manpages.opensuse.org/Tumbleweed/zypper/zypper.8.en.html) and [APK](https://docs.alpinelinux.org/user-handbook/0.1a/Working/apk.html).
- Use the Guide contents or search the 300 tasks. Search Troubleshooting for package locks, missing executables, interpreter conflicts, repository errors and dependency previews. Other topics include [systemd](https://man.archlinux.org/man/systemctl.1.en), OpenRC and shared Linux tools. Translation is limited to supported package operations.
- Select a release to check names against an offline index. Open **General checks** for routine reminders. The CLI shows these with `--verbose`.

### Input and safety

- Paste one logical command. The parser handles Dockerfile RUN, backslash continuations, simple quotes, sudo and doas options, flags, yum and aptitude aliases, and chains joined with `&&`, `||` or `;`.
- An unsupported segment blocks the whole preview. Purge, autoremove, info, installed lists, reinstalls and group operations depend on the destination.
- APT update refreshes metadata. Arch blocks an isolated refresh to avoid a partial update. Refreshing and installing together requires a full upgrade. Tumbleweed uses dup.

### Release differences

- Ubuntu may use Snap for Firefox or Chromium. Debian uses [Firefox ESR](https://packages.debian.org/stable/firefox-esr).
- [Fedora ffmpeg-free](https://packages.fedoraproject.org/pkgs/ffmpeg/ffmpeg-free/) may omit codecs. Arch includes Python headers with the interpreter.
- The Tumbleweed Python preset installs 3.14 packages. Use `python3.14 -m pip` and `python3.14 -m virtualenv` if the system Python points elsewhere.
- See [VS Code](https://code.visualstudio.com/docs/setup/linux), [Flatpak](https://docs.flatpak.org/en/latest/using-flatpak.html) and [Snap](https://snapcraft.io/code) for separate installation sources.
- The x86-64 index snapshots check spelling. Check the package manager's proposed transaction for dependencies and repository availability.

Select a release under Translate to filter unavailable package names. Use Choose to compare distributions, Columns to customize the desktop table, and Guide to compare tasks. The page follows the OS theme until you choose one. Links such as `#/guide?q=install&target=void` support Back. Ctrl+Enter or Command+Enter copies a complete preview.

![Guide comparison](../screens/guide.png)

```sh
python3 dist/distrobridge.pyz translate --to arch -- "sudo apt update && sudo apt install git"
python3 dist/distrobridge.pyz translate --to ubuntu-24.04 --interactive -- dnf install git
python3 dist/distrobridge.pyz translate --to void --json -- apt install curl
```

The CLI prints a structured diagnostic for translation errors with --json. For large inventories transfer all numbered JSON parts and restore each separately. Each part is independently limited to 512 names and 64 KiB.


For the Arch package checks, see the [container results and reproduction steps](REVIEW-95.md#reproduce-the-arch-installs).

## Build and verify

```sh
python3 distrobridge-web/build.py
python3 tools/build.py
python3 -m unittest discover -s tests
node distrobridge-web/planner.test.cjs
python3 tools/invariants.py
python3 tools/fuzz.py
python3 tools/benchmark.py
python3 tools/benchmark.py --independent
python3 tools/benchmark.py fresh --report
python3 tools/benchmark.py v2 --report
python3 distrobridge-web/check.py
python3 tools/validate_catalog.py
```

Building the HTML and zipapp uses only Python. Parity checks also require Node 22+. Online index validation requires Python 3.14+ for Zstandard metadata. For browser tests use `npm install --no-save playwright axe-core` and `node distrobridge-web/browser.mjs` with Edge installed. Set CI=true to use Playwright Chromium after `npx playwright install chromium`. On Linux, `python3 tools/smoke_linux.py` reads the native inventory and previews a restore without applying it. See [contributing](../CONTRIBUTING.md) for release and catalog maintenance.

Licensed under MIT or Apache 2.0 at your option. The bundled fonts retain their own licenses.
