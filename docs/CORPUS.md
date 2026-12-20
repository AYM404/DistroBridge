# Command comparison report

## prior Arch review

See [build results for all 42 community previews](AUR-BUILDS.md). The 50 cases without a complete alternative retain their [documented refusals](REVIEW-95.md). The native score is unchanged.

## initial review

Of 95 previously refused commands, three more produced verified native install previews. That brings direct coverage to **263/355 (74.08%)**. The 92 refusals include 42 AUR alternatives and 50 cases without a complete alternative. [Review of all 95 cases](REVIEW-95.md) includes source and destination checks, image digests and limitations.

## Independent v2

The [300 labels](../tests/corpus/v2.jsonl) were recorded locally in `108643710f7c6b5f10e55753ab811d6dca476e46` at `2026-12-20T01:30:39+05:30`. The set includes 120 Dockerfile or CI commands, 90 tutorial or documentation commands and 90 Unix & Linux Q&A commands. Each input has a source link, destination, manual Codex label and date. No input or URL repeats one from the earlier suites. The labels are independent of planner output, but the same implementer selected and labeled them. This is a convenience sample, not a third-party audit.

The local evaluation history predates this public repository. The original local commit IDs are recorded for provenance only. CI checks the frozen label files by SHA-256.

We extracted single package operations from public GitHub repositories and Unix & Linux posts, stripping prompts and CI wrappers. We favored short commands and checked candidate targets against saved package indexes. The set contains 74 expected refusals (24.67%). 182 commands target distributions outside Arch. Some different inputs test the same package. No sample command was executed.

**First evaluation** produced 160 exact commands, 71 correct refusals, 64 wrong refusals, three different refusal codes and **two unflagged output differences**. That last count missed the zero target. The [review file](../tests/corpus/review.jsonl) records all 69 differences without changing any expected answer.

- Case 34 returned [golang-go](https://packages.debian.org/trixie/golang-go) instead of [golang](https://packages.debian.org/trixie/golang). The compiler is available, but the broader development package includes more components.
- Case 74 returned [Arch libatomic](https://archlinux.org/packages/core/x86_64/libatomic/files/), which directly provides libatomic.so.1. The expected gcc-libs was broader.

**Post-review evaluation** added specific scope warnings in both planners. No command or label changed. The two differing commands are acceptable with those warnings for the compiler and runtime use cases only. They remain outside the exact count. The result now has zero silent mismatches on this reviewed set.

In initial, case 204 also differs from the original label. A mixed APT install of apt-transport-https and curl now previews `pacman -S --needed curl` with a warning that Pacman already supports HTTPS. The original label remains REFUSE. The table counts this as a warned difference, outside exact agreement.

### initial baseline

| Group | Cases | Exact output | Warned difference | Correct refusal | Different code | Wrong refusal | Silent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 300 | 160 (53.33%) | 3 (1.00%) | 70 (23.33%) | 3 (1%) | 64 (21.33%) | 0 |
| CI and Dockerfiles | 120 | 60 | 2 | 34 | 2 | 22 | 0 |
| Docs | 90 | 46 | 1 | 19 | 0 | 24 | 0 |
| Q&A | 90 | 54 | 0 | 17 | 1 | 18 | 0 |
| Arch | 118 | 62 | 2 | 27 | 2 | 25 | 0 |
| Debian 13 | 91 | 58 | 1 | 18 | 0 | 14 | 0 |
| Fedora 44 | 63 | 27 | 0 | 15 | 0 | 21 | 0 |
| Alpine 3.25 | 18 | 8 | 0 | 7 | 1 | 2 | 0 |
| Tumbleweed | 10 | 5 | 0 | 3 | 0 | 2 | 0 |

### prior results on the same labels

| Group | Cases | Exact output | Warned difference | Correct refusal | Different code | Wrong refusal | Silent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 300 | 220 (73.33%) | 5 | 70 | 3 | 2 (0.67%) | 0 |
| CI and Dockerfiles | 120 | 80 | 2 | 34 | 2 | 2 | 0 |
| Docs | 90 | 68 | 3 | 19 | 0 | 0 | 0 |
| Q&A | 90 | 72 | 0 | 17 | 1 | 0 | 0 |
| Arch | 118 | 86 | 3 | 27 | 2 | 0 | 0 |
| Debian 13 | 91 | 72 | 1 | 18 | 0 | 0 | 0 |
| Fedora 44 | 63 | 45 (71.43%) | 1 | 15 | 0 | 2 (3.17%) | 0 |
| Alpine 3.25 | 18 | 10 | 0 | 7 | 1 | 0 | 0 |
| Tumbleweed | 10 | 7 | 0 | 3 | 0 | 0 | 0 |

The [64 previous gaps](V2-GAPS.md) informed development. Of those, 60 now match exactly, two provide warned alternatives (NSIS and IDLE), and two remain blocked. Fedora previously had 42.86% exact output and 33.33% wrong refusals.

Run `python3 tools/benchmark.py v2 --report` after rebuilding the page. Percentages use all cases in each row. Exact output requires string equality. Correct refusals require the expected code. Different code means both refused for different reasons. A wrong refusal blocks a labeled translation. The runner counts a different output as silent if either planner lacks a warning. A warned difference still needs individual review.

## V3 separate evaluation

The implementer selected and manually labelled [100 commands](../tests/corpus/v3.jsonl) from Server Fault (43), Super User (31) and Stack Overflow (26) via Stack Exchange's public API. Short command lines from high-vote question bodies were selected after stripping prompts and excluding previous inputs. Each row links to its source. A post-collection check found all 100 command strings in the downloaded question bodies. All three domains are new to these corpora. The [runner](../tools/benchmark.py) checks unique inputs and URLs, overlap with earlier inputs, and source domains. These are self-labelled convenience samples with 38 expected refusals. No independent reviewer or real execution validated the labels.

The labels-only commit was `474a4c97481089470885f0664a147fc2b07a2afa` at `2026-12-20T11:46:09+05:30`. The first run followed that commit and preceded v2 fixes. V3 was held aside during the previous review. Later we reviewed the misses and changed the rules, so the last result measures regression performance. CI checks both frozen label files with `sha256sum --check v2.sha256 v3.sha256` from `tests/corpus`. Rerun with `python3 tools/benchmark.py v3 --report`.

| Run | N | Exact output | Warned difference | Correct refusal | Different code | Wrong refusal | Silent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First run | 100 | 31 | 0 | 18 | 20 | 31 | 0 |
| prior | 100 | 32 | 0 | 18 | 20 | 30 | 0 |
| Reviewed | 100 | 62 | 0 | 18 | 20 | 0 | 0 |
| Fedora 44 | 34 | 26 | 0 | 5 | 3 | 0 | 0 |
| Debian 13 | 44 | 34 | 0 | 5 | 5 | 0 | 0 |
| Tumbleweed | 8 | 1 | 0 | 4 | 3 | 0 | 0 |
| Alpine 3.25 | 14 | 1 | 0 | 4 | 9 | 0 | 0 |

Exact outputs exclude every refusal. A zero silent count only measures disagreement with these labels. It cannot prove an output works on every system.

### Target package checks on 2026-12-20 UTC

All 30 target package checks passed in disposable x86-64 Docker containers. We first requested the target packages in groups by release. We then repeated the 13 Fedora and 15 Debian requests in separate containers with refreshed indexes. Each of those 28 checks exited zero. Tumbleweed and Alpine each had one request. Packages already present in a base image could satisfy an install.

The table records checks on providers, files, versions or small functional probes. The PHP module loading checks used the grouped install. Individual PHP module checks verified the extension files and configuration. We did not execute arbitrary forum text, test full service deployments or repeat the prior update matrix. The [Arch review](AUR-BUILDS.md) covers a separate set.

| Target | Former wrong refusals | Image ID (SHA-256) |
| --- | ---: | --- |
| fedora:44 | 13 | `6e30e4af8c68a6f52124e211a25334562455e368db32f53ac4cdf361a75b3b26` |
| debian:trixie-slim | 15 | `f1952adcbdce8c2687d152ce5685ae0e541bdbd73963e8a255f8f629ebf71b23` |
| opensuse/tumbleweed:latest | 1 | `449ba8d32dc0cca4b2d640114cbdec2b1348555e0a18a2e3413562aa6c912fbd` |
| alpine:3.25 | 1 | `846446f1570e732233d3026bfa80b922f2b2dee4a2bc9f0bf57825171ef9bd49` |

| V3 line | Source | Preview | Target evidence and scope |
| ---: | --- | --- | --- |
| [3](https://serverfault.com/questions/1090134/docker-health-check-for-disk-space-not-working-as-intended) | `apk add --no-cache dnsmasq supervisor curl` | `dnf install dnsmasq supervisor curl` | Installed dnsmasq and supervisor alongside curl. Checked supervisord and curl. |
| [8](https://serverfault.com/questions/409639/nfs-with-encrypted-ubuntu-home-directory) | `apt-get install nfs-common nfs-kernel-server` | `dnf install nfs-utils` | Both names resolve to nfs-utils. Found mount.nfs, showmount, rpc.nfsd and exportfs. |
| [10](https://serverfault.com/questions/633394/php-configure-not-finding-ldap-header-libraries) | `apt-get install libldb-dev` | `dnf install libldb-devel` | libldb-devel supplies samba-4.0/ldb.h. LDAP itself needs separate headers. |
| [13](https://serverfault.com/questions/77300/tools-to-install-after-a-minimal-linux-install) | `apt-get install pv screen ccze` | `dnf install pv screen ccze` | Found pv, screen and ccze. |
| [15](https://stackoverflow.com/questions/70601439/organization-has-enabled-or-enforced-saml-sso-to-access-remote-this-repositor) | `apk add --no-cache librdkafka-dev` | `dnf install librdkafka-devel` | librdkafka-devel supplies librdkafka/rdkafka.h. |
| [16](https://stackoverflow.com/questions/57982945/how-to-apt-get-install-in-a-github-actions-workflow) | `apt-get install libxml2-utils` | `dnf install libxml2` | RPM identified libxml2 as owner of xmllint and xmlcatalog. Parsed a minimal XML document. |
| [20](https://stackoverflow.com/questions/10359437/sendmail-how-to-configure-sendmail-on-ubuntu) | `sudo apt-get install sendmail` | `dnf install sendmail` | Located sendmail. No mail sent. |
| [22](https://stackoverflow.com/questions/16607003/qmake-could-not-find-a-qt-installation-of) | `sudo apt-get install qt5-qmake` | `dnf install qt5-qtbase-devel` | qmake-qt5 reported Qt 5.15.18. |
| [25](https://superuser.com/questions/1663950/alpine-hangs-when-trying-to-mount-nfs) | `apk add nfs-utils` | `dnf install nfs-utils` | Found the NFS client and server utilities. No mounts attempted. |
| [28](https://superuser.com/questions/845987/how-do-i-upgrade-vagrant-to-the-latest-version-in-ubuntu) | `sudo apt-get install vagrant` | `dnf install vagrant` | Vagrant reported 2.3.4. No VM started. |
| [29](https://superuser.com/questions/1325862/gnupg2-suddenly-throwing-error-building-skey-array-no-such-file-or-directory) | `apt-get install -y zip gnupg2` | `dnf install zip gnupg2` | Located zip and gpg. Fedora already had gnupg2. |
| [31](https://superuser.com/questions/261643/cant-install-guest-additions-using-virtualbox-ubuntu-guest-os-win7-host-os) | `sudo apt-get install dkms` | `dnf install dkms` | DKMS reported 3.5.1. No kernel module built. |
| [32](https://superuser.com/questions/603392/how-to-remove-gnome-3-and-all-its-dependencies-from-a-debian-wheezy-netinst) | `sudo apt-get install lightdm` | `dnf install lightdm` | LightDM reported 1.33.1. No display session started. |
| [38](https://serverfault.com/questions/1114638/ansible-you-need-to-install-jmespath-prior-to-running-json-query-filter-bu) | `dnf install python3-jmespath` | `apt-get install python3-jmespath` | Imported jmespath and evaluated a small query. |
| [44](https://serverfault.com/questions/1145455/the-requested-apache-plugin-does-not-appear-to-be-installed) | `dnf install certbot python3-certbot-apache` | `apt-get install certbot python3-certbot-apache` | Imported certbot_apache and enumerated the Apache plugin. No certificate requested. |
| [47](https://serverfault.com/questions/1078718/btrfs-on-rhel8-compiling-kernel-module-or-making-userspace-tools-work) | `sudo dnf install asciidoc xmlto source-highlight` | `apt-get install asciidoc xmlto source-highlight` | Located asciidoc, xmlto and source-highlight. |
| [50](https://serverfault.com/questions/1168848/installing-opendmarc-on-centos-9) | `dnf install opendmarc` | `apt-get install opendmarc` | Located opendmarc. No mail service started. |
| [53](https://serverfault.com/questions/344793/install-xvfb-via-yum-yum-repository-for-xvfb) | `yum install Xvfb` | `apt-get install xvfb` | Located Xvfb and checked help output. |
| [56](https://serverfault.com/questions/206633/failed-to-instal-apc-via-pecl-install-apc) | `yum install php-devel httpd-devel` | `apt-get install php-dev apache2-dev` | Checked phpize and the apxs include directory. |
| [60](https://serverfault.com/questions/616430/why-isnt-systemctl-starting-redis-server-on-centos-7) | `yum install redis` | `apt-get install redis-server` | Checked redis-server version. No data migration. |
| [63](https://stackoverflow.com/questions/49497815/trouble-setting-up-screen-sharing-on-fedora-27-desktop) | `sudo dnf install tigervnc-server` | `apt-get install tigervnc-standalone-server` | Located Xtigervnc for standalone virtual desktops. |
| [65](https://stackoverflow.com/questions/7052875/setting-up-ftp-on-amazon-cloud-server) | `yum install vsftpd` | `apt-get install vsftpd` | Located vsftpd. No FTP service started. |
| [67](https://stackoverflow.com/questions/10389988/missing-separate-debuginfos-use-debuginfo-install-glibc-2-12-1-47-el6-2-9-i686) | `yum install glibc` | `apt-get install libc6` | Checked libc6 package status and ldd version. No cross-architecture support implied. |
| [68](https://stackoverflow.com/questions/21926202/libevent-not-found-error-in-tmux) | `yum install libevent` | `apt-get install libevent-2.1-7t64` | Found the libevent runtime through ldconfig. Development headers need a separate package. |
| [69](https://stackoverflow.com/questions/10278561/how-to-install-php-mbstring-on-centos-6-2) | `sudo yum install php-mbstring` | `apt-get install php-mbstring` | PHP loaded mbstring. |
| [70](https://stackoverflow.com/questions/22594582/how-to-enable-soap-on-centos) | `yum install php-soap` | `apt-get install php-soap` | PHP loaded soap. |
| [71](https://stackoverflow.com/questions/14679990/how-do-i-install-php-intl-extension-on-centos) | `yum install php-intl` | `apt-get install php-intl` | PHP loaded intl. |
| [74](https://superuser.com/questions/1764198/ddclient-is-not-able-to-open-files-owned-by-ddclient) | `sudo dnf install ddclient` | `apt-get install ddclient` | Located ddclient. No DNS records changed. |
| [86](https://superuser.com/questions/900703/cant-start-biberbiblatex-compiler-although-it-is-successful-installed-fedor) | `sudo yum install biber` | `zypper install texlive-biber` | Installed texlive-biber. Biber reported 2.21. |
| [90](https://stackoverflow.com/questions/49839028/how-to-upgrade-docker-compose-to-latest-version) | `sudo apt install docker-compose` | `apk add docker-cli-compose` | Docker Compose reported 5.8.1 via the Docker CLI plugin. No daemon started. |

## Regression sets

- [Original 355](../DistroBridge-coverage.csv) produced 263 direct previews (74.08%), 42 AUR alternatives and 50 blocked cases. Run `python3 tools/benchmark.py --independent`.
- [Follow-up 175](../DistroBridge-fresh.csv) rose from 44 to 70 direct previews (40.00%) after fixes, with one AUR alternative and 104 blocked. Run `python3 tools/benchmark.py fresh --report`. This set now measures regression coverage.
- All 570 internal expectations matched. See [the Fedora option correction](#internal-regressions). The strict low-level planning API preserves earlier refusal tests. The fresh and v2 reports exercise the public preview mode.
- `test_container_previews` checks terminal restore, tree removal and update plans for all five distributions. See [container tests](#container-tests) for the separate live transactions.

## Baseline coverage (historical)

| Sample | Commands | Native previews | Coverage | AUR review only | Blocked |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Previously reviewed inputs](../DistroBridge-coverage.csv) | 355 | 260 | 73.24% | 42 | 53 |
| [Fresh inputs](../DistroBridge-fresh.csv) | 175 | 44 | 25.14% | 1 | 130 |
| ↳ Dockerfiles | 31 | 15 | 48.39% | 0 | 16 |
| ↳ Tutorials and documentation | 48 | 16 | 33.33% | 0 | 32 |
| ↳ Ask Ubuntu posts | 96 | 13 | 13.54% | 1 | 82 |

Coverage is the share of inputs that produced a complete native command. AUR alternatives need manual review and count separately. The [known unsupported list](KNOWN-UNSUPPORTED.md) gives each remaining input, destination, source and reason. No command from either dataset was executed.

### Fresh sample method

- We froze command translation and package mappings before collecting the new examples. We adjusted notice text and display rules separately. We made no mapping changes in response to this sample.
- The [input file](../tests/corpus/fresh.jsonl) records source type, URL, retrieval date and target. Sources include [Docker CLI builds](https://github.com/docker/cli), [WSL tutorials](https://github.com/MicrosoftDocs/WSL), [Homebrew](https://github.com/Homebrew/brew) and the first two 100-question pages of an [Ask Ubuntu search](https://api.stackexchange.com/2.3/search/advanced?site=askubuntu&q=apt%20install&filter=withbody&pagesize=100&sort=votes). GitHub links include the commit and line number.
- We took individual package-manager lines from Dockerfiles, documentation and forum code blocks, stripping prompts, RUN wrappers and trailing command separators. We excluded obvious placeholder names, unfinished examples and a code string. We removed duplicates within the sample and overlaps with previous inputs after normalizing whitespace, case, leading sudo, apt-get and common -y forms.
- APT inputs target Arch. Other managers target Ubuntu 24.04. The sample includes obsolete software, version pins, repair options and forum troubleshooting attempts. The older sample focused on installs. The difference between the two scores cannot measure a change in performance over time.
- The fresh run checks that Python and JavaScript agree on command, diagnostic code and community preview. There were zero disagreements. No independent answer key exists for these 175 cases. Agreement alone cannot establish accuracy. Future fixes against this set make it a regression set.

Run `python3 distrobridge-web/build.py`, then `python3 tools/benchmark.py --fresh` and `python3 tools/benchmark.py --independent`. Run `python3 tools/coverage_report.py` to regenerate both CSV files and the unsupported list. The four regression splits matched 570 of 570 expectations in initial.

## Container tests

### prior operations on 2026-12-20 UTC

Docker 29.1.3 under WSL, x86-64. Each [smoke run](../tools/container-smoke.sh) used a disposable container and read-only source mounts with `SMOKE_UPDATE=1`. All five Python restores, tree installs, removal checks and update invocations passed. Each terminal restore found all eight tools without a skip. An update exit of zero can mean the system was current. Alpine restored the original BusyBox applet. The Git and Python versions below were checked after the update. The other tool versions were printed during the install checks.

| Image | Exit | Git / Python | pip / virtualenv / tree | Local image ID (SHA-256) |
| --- | ---: | --- | --- | --- |
| debian:trixie-slim | 0 | 2.47.3 / 3.13.5 | 25.1.1 / 20.31.2 / 2.2.1 | `f1952adcbdce8c2687d152ce5685ae0e541bdbd73963e8a255f8f629ebf71b23` |
| fedora:44 | 0 | 2.56.1 / 3.14.11 | 26.0.1 / 20.35.4 / 2.2.1 | `6e30e4af8c68a6f52124e211a25334562455e368db32f53ac4cdf361a75b3b26` |
| archlinux:base | 0 | 2.56.1 / 3.14.10 | 26.3.1 / 21.14.7 / 2.3.2 | `815bb91015ca087e17529cb5346f89da5cf5d5cbce7d556acc2f0f2c0245ebf9` |
| opensuse/tumbleweed:latest | 0 | 2.56.1 / 3.13.18 | 26.2.2 / 21.15.1 / 2.3.2 | `449ba8d32dc0cca4b2d640114cbdec2b1348555e0a18a2e3413562aa6c912fbd` |
| alpine:3.23 | 0 | 2.52.1 / 3.12.16 | 25.1.1 / 20.32.0 / 2.2.1 | `164b5c6a230f645862b6123e07cf0a67f2f03371696aa82a12ccf3589e87c016` |

The operation matrix preceded the final NSIS provider correction and blocked-message wording adjustments. Neither affects the preset, tree or update actions. The final provider passed its own Fedora compile test. Both final planners agreed on v2 and v3 under Windows and inside a network-disabled Arch container. WSL ran all 80 Python tests. The Windows suite skips one POSIX test.

The smoke image for Alpine is 3.23. The v2 package snapshot is 3.25. In three additional disposable containers, `apt-get distclean` on Debian 13 retained InRelease files, `dnf clean metadata` on Fedora 44 removed metadata with zero errors and `zypper clean --metadata` on Tumbleweed succeeded. The Arch and Alpine refusals were checked in both planners. We did not run destructive cache deletion to test those refusals.

### Historical container operations

On 2026-12-19 UTC the local x86-64 Docker matrix ran under Ubuntu on WSL2. Each disposable container used live repositories and read-only mounts for the application and [test script](../tools/container-smoke.sh). The table covers local runs with `SMOKE_UPDATE=1`. Image tags and repositories can change.

| Image | Restore Python | Install tree | Remove tree | Restore terminal | Update | Git / Python after update |
| --- | --- | --- | --- | --- | --- | --- |
| debian:trixie-slim (13) | Pass | Pass | Pass | 8/8 | Pass, current | 2.47.3 / 3.13.5 |
| fedora:44 | Pass | Pass | Pass | 8/8 | Pass, upgraded | 2.56.1 / 3.14.11 |
| archlinux:base | Pass | Pass | Pass | 8/8 | Pass, current | 2.56.1 / 3.14.10 |
| opensuse/tumbleweed:latest | Pass | Pass | Pass | 8/8 | Pass, upgraded | 2.56.1 / 3.13.18 |
| alpine:3.23 | Pass | Pass | Pass¹ | 8/8 | Pass, upgraded | 2.52.1 / 3.12.16 |

- Each pass requires a zero exit from the local CLI. Python restore checks Git, Python, pip, virtualenv and SQLite. Terminal restore checks zsh, tmux, Neovim, ripgrep, fd, fzf, bat and htop via `command -v`. Debian used `fdfind` and `batcat`. Only unmapped packages can be skipped, with an explicit reason.
- Removal clears the shell command cache before checking the old path and looking up `tree` again. ¹ Alpine already supplied `/usr/bin/tree -> /bin/busybox`. We verified ownership by the standalone package after installation, then verified its absence from APK and restoration of that exact symlink after removal.
- Updates run the planner's native commands and check Git and Python again. Debian had zero pending upgrades. Arch had already synchronized during Python bootstrap with `pacman -Syu`.
- Tumbleweed used Python 3.14.11 for pip and virtualenv. Its default `python3` was 3.13.18. Both `zypper remove` and `zypper dup` asked `Continue? [y/n/v/...? shows all options] (y):` under `LC_ALL=C`. An immediate reply once stalled during installation. A short delay before answering this specific prompt let the full rerun finish. The distribution upgrade included replacing libcurl-mini4 with libcurl4.
- The [Actions matrix](../.github/workflows/distrobridge-tests.yml) omits the update step on pushes and pull requests. Manual dispatch enables it. A separate local Alpine run without the variable passed and printed the update skip. Hosted CI was not run here.

<details>
<summary>Docker repository digests for the five images</summary>

```text
debian@sha256:353279db7fe205451ab3aaf24621c31ce51c344b72fc8a1e9e8003dc03833747
fedora@sha256:15da97ed9aa94dd3d92c3925eb89520f6c80e07ea7ee24cba848d1f8b6912b3e
archlinux@sha256:41533ff3bb032b592d715e3b9cb77853bb2135778af096eb618cec6e80eac08c
opensuse/tumbleweed@sha256:cf6bcd75955f9f310bf193b534b9a89cb9a6111a0c61a0d64822293d237e2caa
alpine@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2
```

</details>

## Internal regressions

The Fedora case for `apt install --no-install-recommends git` now requires `dnf install --setopt=install_weak_deps=False git`. [APT](https://manpages.debian.org/trixie/apt/apt-get.8.en.html) omits Recommends. [DNF](https://man7.org/linux/man-pages/man5/dnf.conf.5.html) disables both Recommends and Supplements. Both planners now warn about that difference. Only this development expectation changed during the review.

The initial baseline scored 139/140 and 57/58 on the extended sets. Revision `ef79f95` corrected three references separately from engine changes. The [Ubuntu archive](https://archive.ubuntu.com/ubuntu/dists/noble/main/binary-amd64/) lists xz-utils and the [Alpine index](https://dl-cdn.alpinelinux.org/alpine/v3.25/main/x86_64/) lists pkgconf as a pkg-config provider. The exact Docker APT lists cleanup now requires a translated cache cleanup, in the original specification. No other expectations changed.

Each line in the four tests/corpus/*.jsonl files has input, target, notes and exactly one of expected_output or expected_error_code. Expected commands use exact spacing, option order and LF separators. Errors require the specified code. A wrong nonempty command without notes counts as silent. The reason check rejects absent or generic diagnostics. It does not evaluate prose quality. Disagreement compares output and error code. A split below 95%, any silent error, missing reason or disagreement fails the runner. The 406,065 broader comparisons are consistency checks, not an independent accuracy measurement.

Cases are adapted from the issue list, documented install instructions, container commands, CI snippets and hand-composed forum-style variants. Some inputs have three destinations. There are 570 cases covering 362 distinct inputs. They include adapted examples and synthetic variants, so these numbers do not measure performance on an independent sample of user traffic. All identical inputs stay in one split. The held cases were reserved from rule development, but share command families and packages with the dev cases. This is an internal regression suite. Write expectations independently, cite the relevant command reference, and keep new failures in dev. Do not copy planner output to set expectations.

## References

- [APT](https://manpages.debian.org/stable/apt/apt-get.8.en.html)
- [DNF5](https://dnf5.readthedocs.io/en/latest/commands/index.html)
- [Pacman](https://man.archlinux.org/man/pacman.8.en)
- [Zypper](https://en.opensuse.org/SDB:Zypper_usage)
- [APK](https://wiki.alpinelinux.org/wiki/Alpine_Package_Keeper)
- [Docker build practices](https://docs.docker.com/build/building/best-practices/)
- [Docker buildpack curl](https://raw.githubusercontent.com/docker-library/buildpack-deps/master/debian/bookworm/curl/Dockerfile)
- [Docker buildpack source tools](https://raw.githubusercontent.com/docker-library/buildpack-deps/master/debian/bookworm/scm/Dockerfile)
- [GitHub Actions runner image](https://raw.githubusercontent.com/actions/runner/main/images/Dockerfile)
- [Git](https://git-scm.com/downloads/linux)
- [ripgrep](https://github.com/BurntSushi/ripgrep)
- [fd](https://github.com/sharkdp/fd)
- [fzf](https://github.com/junegunn/fzf)
- [tmux](https://github.com/tmux/tmux/wiki/Installing)
- [Neovim](https://github.com/neovim/neovim/blob/master/INSTALL.md)
- [htop](https://github.com/htop-dev/htop)
- [GitHub CLI](https://github.com/cli/cli/blob/trunk/docs/install_linux.md)
- [Ansible distributions](https://docs.ansible.com/ansible/latest/installation_guide/installation_distros.html)
- [Hugo Linux installs](https://gohugo.io/installation/linux/)
- [Fish](https://fishshell.com/)
- [Zsh setup](https://github.com/ohmyzsh/ohmyzsh/wiki/Installing-ZSH)
