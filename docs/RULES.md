# DistroBridge translation rules

The Python CLI reads distrobridge/rules/commands.json through importlib.resources. The browser builder copies the same rules, native lookup tables, release overrides and presets into the standalone page. The parser and renderer are implemented in each language. Cross-runtime tests check command strings and error codes.

- managers and distros define display names, package systems, context notes and optional inspection commands. Only the original five backends are candidates for native CLI execution. Preview destinations never grant permission to execute.
- aliases and verbs convert source spelling to an action. Pacman options preserve case. wrapperOptions and wrapperValues describe privilege wrappers.
- flags have a kind and a note. The optional action limits placement. replace changes the operation. emit maps to one validated target flag. Never evaluate input as a shell command.
- commands lists ordered, trusted argv prefixes for each manager. requiresNames and noArgs enforce cardinality. limits suppresses unsupported distribution operations. notes explains changes. errors contains diagnostic labels.
- bundles maps a component to a package with a wider effect. Only installation, merged installation and details are supported for these components. aliasPackages resolves ambiguous native names. extra contains narrow preview tables. direct identifies the additional source forms that can be parsed.
- variants.json covers distribution overrides. versions.json resolves @ cells against particular repository releases. The compiled catalog retains those concrete names for the five default columns. releases.json records sources, generation time, the popularity list, inferred entries, unavailable names and overrides for eight index snapshots. A snapshot validates spelling only.

## Provider verification

The audit now checks 188 installation mappings, 84 file paths and 45 AUR names. [Ubuntu's debug index](https://ddebs.ubuntu.com/dists/noble/main/binary-amd64/) identifies xserver-xorg-core-dbgsym. [Arch extra-debug](https://geo.mirror.pkgbuild.com/extra-debug/os/x86_64/) identifies xorg-server-debug as detached symbols for xorg-server. The symbols must match the target binary's build.

The [SQL tools recipe](https://aur.archlinux.org/packages/mssql-tools) depends on [Driver 18](https://aur.archlinux.org/packages/msodbcsql). [Driver 17](https://aur.archlinux.org/packages/msodbcsql17) declares a generic provider. The combined review option names both drivers explicitly to preserve the application requirement and avoid resolving the tools dependency to the older driver. Check the host, registrations, licensing and TLS settings before any transaction. This is a recipe review only.

For manual steps, the Void templates for [vmdfmt](https://github.com/void-linux/void-packages/blob/master/srcpkgs/vmdfmt/template), [mdBook legacy](https://github.com/void-linux/void-packages/blob/master/srcpkgs/mdBook-legacy/template) and [linkcheck](https://github.com/void-linux/void-packages/blob/master/srcpkgs/mdbook-linkcheck/template) supply the versions and binary naming. [Go yq](https://github.com/mikefarah/yq) and [Ubuntu yq](https://packages.ubuntu.com/noble/yq) have different interfaces. The NVIDIA 535 server name in the reviewed [Jammy updates index](https://archive.ubuntu.com/ubuntu/dists/jammy-updates/restricted/binary-amd64/) is transitional. Inspect the installed driver version directly.

## Historical verification

The audit covers 187 install mappings, 84 file checks and 43 distinct AUR entries. The [Ubuntu arch-install-scripts file list](https://packages.ubuntu.com/noble/all/arch-install-scripts/filelist) includes pacstrap, genfstab and arch-chroot. [DNF plugins](https://packages.ubuntu.com/noble/all/dnf-plugins-core/filelist) include config_manager and download. Fedora RPM metadata provides the dnf, dirmngr and procps names. Ubuntu ships [DNF 4](https://packages.ubuntu.com/noble/all/dnf/filelist), dirmngr and [procps](https://packages.ubuntu.com/noble/amd64/procps/filelist). Review DNF 5 differences. These packages manage RPM repositories separately from Ubuntu's APT database.

For the eight new AUR previews, the maintainer checked the AUR package metadata, outdated flags and relevant build recipes. [USB Creator](https://aur.archlinux.org/packages/usb-creator) includes GTK support. [Bacula](https://aur.archlinux.org/pkgbase/bacula) splits the console, file daemon, director and storage daemon. The preview assumes the first Ubuntu database alternative, PostgreSQL. The Java stack combines Arch Tomcat 9 and OpenJDK with [Log4j](https://aur.archlinux.org/packages/log4j) and [SLF4J](https://aur.archlinux.org/packages/slf4j). [DRBD](https://aur.archlinux.org/packages/drbd-utils-git) and [CPU Checker](https://aur.archlinux.org/packages/cpu-checker-bzr) use development checkouts. [Nagios](https://aur.archlinux.org/packages/nagios) and its [NRPE plugin](https://aur.archlinux.org/packages/nagios-nrpe-plugin) cover Nagios 4 monitoring, not the NRPE server. [libhugetlbfs 2.24](https://github.com/libhugetlbfs/libhugetlbfs/blob/2.24/Makefile.in) lists the five tools in [Ubuntu's file list](https://packages.ubuntu.com/noble/amd64/libhugetlbfs-bin/filelist). [Docker Sandboxes](https://aur.archlinux.org/packages/docker-sbx-bin) provides sbx. No build recipes were executed.

## Additional install providers

[installations.csv](../distrobridge/installations.csv) specifies 187 directional mappings. Each record includes the source manager and name, destination, complete ordered list of packages, review category and, when applicable, a file that proves the requested component is present. Duplicate package names are emitted once. These mappings are used for installation only. They cannot authorize removal of a larger provider.

The Arch routes apply to Arch and generic Pacman. Ubuntu routes apply to generic Ubuntu and Ubuntu 24.04 amd64. Do not assume they hold on another snapshot. New split packages, vendors, kernel requirements and services generate review notes. A separately displayed `paru -S` suggestion requires every unresolved Arch name to have a reviewed [AUR](https://aur.archlinux.org/) entry. It is never emitted as the primary install command. Check the build files and publisher before using [paru](https://github.com/Morganamilo/paru).

Run `python3 tools/verify_installations.py --cache shots/install-indexes` with Python 3.14+ and network access on a maintainer machine. Start with an empty directory for a fresh review. This reads metadata only. The 3.2 audit checked all 180 source and destination mappings, 84 package file paths and 30 AUR records. It does not verify that a package will install, or that software, services and third-party builds are trustworthy.

| Evidence | Sources |
|---|---|
| Names, descriptions, components and ABI | [Arch core](https://geo.mirror.pkgbuild.com/core/os/x86_64/), [extra](https://geo.mirror.pkgbuild.com/extra/os/x86_64/), [multilib](https://geo.mirror.pkgbuild.com/multilib/os/x86_64/), [core-debug](https://geo.mirror.pkgbuild.com/core-debug/os/x86_64/) |
| APT packages and aliases | [Ubuntu Noble](https://archive.ubuntu.com/ubuntu/dists/noble/), [Ubuntu Resolute](https://archive.ubuntu.com/ubuntu/dists/resolute/), [Debian Trixie](https://deb.debian.org/debian/dists/trixie/) |
| Other sources | [Fedora 44](https://dl.fedoraproject.org/pub/fedora/linux/releases/44/Everything/x86_64/os/repodata/), [Alpine 3.25](https://dl-cdn.alpinelinux.org/alpine/v3.25/), [Void x86-64](https://repo-default.voidlinux.org/current/) |
| External repositories | [Docker Ubuntu](https://download.docker.com/linux/ubuntu/dists/noble/stable/binary-amd64/), [Docker Fedora](https://download.docker.com/linux/fedora/43/x86_64/stable/), [Microsoft Ubuntu](https://packages.microsoft.com/ubuntu/24.04/prod/), [Microsoft RHEL](https://packages.microsoft.com/rhel/9/prod/), [Google](https://packages.cloud.google.com/apt/dists/cloud-sdk/), [NVIDIA](https://nvidia.github.io/libnvidia-container/stable/deb/amd64/), [Yarn](https://dl.yarnpkg.com/debian/dists/stable/) |

Manual cross-checks included [Ubuntu MinGW development files](https://packages.ubuntu.com/noble/all/mingw-w64-x86-64-dev/filelist), [Ansible collection files](https://packages.ubuntu.com/noble/amd64/ansible/filelist), and the [BIOS](https://packages.ubuntu.com/noble/amd64/grub-pc-bin/filelist) and [UEFI](https://packages.ubuntu.com/noble/amd64/grub-efi-amd64-bin/filelist) GRUB modules against Void archive file lists. No archive code was executed.

## Initial changes

The parser matches an executable and its operation together. Bare `xbps-install` installs, `xbps-install -S` installs with synchronization and `xbps-install -Su` upgrades. Removing requires a separate executable. Unknown verbs cannot borrow another executable's action. See [XBPS](https://man.voidlinux.org/xbps-install.1) and [Pacman](https://man.archlinux.org/man/pacman.8).

One logical command may start with Dockerfile `RUN` and use backslash-newline continuations. Only exact cache cleanup paths in `cleanupPaths` are recognized after `rm -rf`. These map to the target cache operation. Cache scope and offline availability can change. No arbitrary file deletion is translated. An adjacent refresh included in an upgrade is emitted once. Conditional fallback chains retain parentheses when necessary.

`severity` groups notes. Warnings cover destructive or changed behavior, known ambiguous names and version checks. Information explains omitted options. General checks are collapsed in the page. Run `translate --verbose` for all tiers in the CLI. The browser builds reverse lookups from a single name table, a five-bit presence mask for identical spellings and per-manager exceptions. Release differences use numeric row references.

## Verified mappings

The `verified` column of [curated.csv](../tools/curated.csv) records the exact release and reference for each addition. The following x86-64 checks were made on 2026-12-19. Bundled components are install suggestions only. Removing the parent to remove one component would affect other software.

| Debian input | Arch rolling | Fedora 44 base |
|---|---|---|
| libffi-dev | [libffi](https://archlinux.org/packages/core/x86_64/libffi/files/) (bundled) | unchanged |
| libxml2-dev | [libxml2](https://archlinux.org/packages/core/x86_64/libxml2/files/) (bundled) | unchanged |
| libsqlite3-dev | [sqlite](https://archlinux.org/packages/core/x86_64/sqlite/files/) (bundled) | unchanged |
| cargo | [rust](https://archlinux.org/packages/extra/x86_64/rust/files/) (bundled) | unchanged |
| g++ | [gcc](https://archlinux.org/packages/core/x86_64/gcc/files/) (bundled) | unchanged |
| libx11-dev | [libx11](https://archlinux.org/packages/extra/x86_64/libx11/files/) (bundled) | unchanged |
| libgtk-3-0 | [gtk3](https://archlinux.org/packages/extra/x86_64/gtk3/files/) | gtk3 |
| libnss3 | [nss](https://archlinux.org/packages/core/x86_64/nss/files/) | nss |
| python3-venv | unchanged | [python3](https://packages.fedoraproject.org/pkgs/python3.14/python3-libs/fedora-44.html) (bundled) |
| default-jdk | unchanged | java-25-openjdk-devel |
| gnupg | unchanged | gnupg2 |
| lsb-release | unchanged | lsb_release |
| vlc | unchanged | vlc |
| fonts-liberation | unchanged | liberation-sans-fonts, liberation-serif-fonts and liberation-mono-fonts |
| iproute2 | unchanged | iproute |

All Fedora entries use the [Fedora 44 Everything index](https://dl.fedoraproject.org/pub/fedora/linux/releases/44/Everything/x86_64/os/repodata/repomd.xml). The unversioned JDK follows the release default. A request for a specific unsupported JDK major version still fails. The three font families form an install set.

## Rebuild on a maintainer machine

Use Python 3.14 or later for Zstandard metadata. Choose an empty cache for fresh network checks. Inspect release names and branch numbers before adopting a new snapshot. Set BASE and URLs in the generator and validator together when a distribution changes.

```sh
python3 tools/build_catalog.py --cache shots/new-index
python3 tools/validate_catalog.py --cache shots/new-index
python3 tools/audit_catalog.py --cache shots/new-index
rustc --edition=2021 tools/audit.rs -o shots/audit
python3 tools/audit_catalog.py --cache shots/new-index --rust shots/audit
python3 distrobridge-web/build.py
python3 -m unittest discover -s tests
node --test distrobridge-web/planner.test.cjs
python3 distrobridge-web/check.py
```

The optional Rust program checks candidate names against an index using a hash set. Python handles downloads and supplies tab-separated index and gap records on stdin. Candidate generation uses exact names, names from adjacent families and common renames. It cannot discover all providers. Investigate every candidate before mapping it.

The generator uses [Debian popularity by installations](https://popcon.debian.org/by_inst). Arch file evidence comes from [OpenSSL](https://archlinux.org/packages/core/x86_64/openssl/files/), [Python](https://archlinux.org/packages/core/x86_64/python/files/), [PostgreSQL libraries](https://archlinux.org/packages/extra/x86_64/postgresql-libs/files/), [OpenSSH](https://archlinux.org/packages/core/x86_64/openssh/files/) and [Transmission](https://archlinux.org/packages/extra/x86_64/transmission-cli/files/).
