# Arch community build review

## Build follow-up on 2026-12-20 UTC

All 13 previously incomplete rows now have checked local builds. Together with 26 earlier rows this gives 39 of 42 with successful package checks. The three prior timeouts remain separate. None of these count toward native coverage or establish a complete migration.

The 13 previously incomplete rows use eight package bases. Some rows share an archive. Each build ran in a disposable Arch x86-64 container based on the image recorded below. We staged dependencies, sources and module caches before running the builds as an unprivileged user without network access or Linux capabilities. We checked archive identity and payloads separately from the probes listed here.

| Original row | Arch package | Evidence and limits |
| --- | --- | --- |
| 16 | `heroku-cli` | Built 11.14.0-1. The extracted CLI printed heroku/11.14.0 with Node 26.15.1 offline. No account or deployment test. |
| 22 | `mysql-clients` | Split build 26.10.0.1-2. The extracted mysql, mysqladmin and mysqldump clients reported their versions. |
| 23, 77 | `mysql` | Full 26.10.0.1-2 build resumed from cached objects. The packaged server initialized a temporary database in a fresh offline container. The packaged client connected via Unix socket, reported version 26.10.0 with networking disabled, created a table, wrote and read back 42, then shut down the server cleanly. |
| 24, 191 | `libmysqlclient` | Split build 26.10.0.1-2. Compiled and ran a C client against the packaged headers and library. The library reported 26.10.0. |
| 68 | `bacula-console`, `bacula-fd`, `bacula-dir-postgresql`, `bacula-sd` | Patched 15.0.3-1. All four plus bacula-common and bacula-dir passed archive checks. See the linkage caveat below. |
| 69 | `bacula-client` | Patched 15.0.3-2. Both bacula-fd and bconsole resolved their shared libraries including libssl.so.3. No backup job. |
| 123 | `nagios`, `nagios-nrpe-plugin` | Built Nagios 4.5.15 and patched the 4.0.3-1 plugin. The extracted check_nrpe linked to libssl.so.4 and printed version 4.0.3. No remote checks. |
| 125 | `telegraf` | Built 1.41.0-1. The packaged binary loaded its configuration and emitted a CPU metric in test mode. No output service used. |
| 174 | `cpu-checker-bzr` | Built r41-5. The packaged kvm-ok was executable and passed a shell syntax check. No KVM or BIOS test. |
| 239, 240 | `docker-model-plugin` | Built 1.2.8-1. Six Go test packages passed in the CLI subtree. The packaged binary returned version 1.2.8 through docker-cli-plugin-metadata. No model or daemon test. |

### Build inputs and changes

The ZIP includes local recipe patches for review under `tools/aur/`. It contains no Arch package binaries. These changes apply only to the tested revisions. Check the SHA-256 of the original PKGBUILD before applying a diff with `patch -p0` in a disposable recipe directory. Stop if the original differs. Review dependencies, signatures and conflicts before use.

| Original PKGBUILD | SHA-256 | Local recipe changes |
| --- | --- | --- |
| bacula | `79e09a492b36aabce066a1ffd2b2e9a8482604d5ee72e1a8b33ea514eb3b410b` | [Bacula](../tools/aur/bacula.patch) selects Arch openssl-3 headers and libraries. |
| bacula-client | `56744981d73474d2042a6b3f938871d4adcbbc3ee1250a399a0456316ae36cd0` | [Client](../tools/aur/bacula-client.patch) also selects readline in place of the failing conio backend. |
| nagios-nrpe-plugin | `905781755897f31064e20d091d45746caa2222078d30e9eaef411cc7c644ac5f` | [Plugin](../tools/aur/nagios-nrpe-plugin.patch) guards legacy ENGINE calls on OpenSSL 4 and builds the client plugin only. The staged Nagios dependency needs a nagios user and group. |
| mysql | `30045df8158fb812a9c854d0eecdb803f4c302a44988facbb1fb839f4a06c04c` | [Client and library](../tools/aur/mysql.patch) build first. Restore the original PKGBUILD and apply the separate [server diff](../tools/aur/mysql-server.patch) to reuse the existing src/build directory with `makepkg -ef`. |

- Bacula's first all-archive wrapper exited 1 because the unrelated bacula-dir-mysql transition package has no usr/ payload. A separate archive and symbol check on the six relevant packages exited zero. The four binaries printed usage and returned 1 for `-?`. The PostgreSQL director loaded both OpenSSL 3 and 4 in its dependency tree. No TLS session or backup and restore operation was tested.
- MySQL builds use reduced optimization without LTO to fit the available resources. Review MariaDB conflicts and server upgrade requirements. The new database test did not exercise an existing database upgrade.
- CPU Checker required python-lazr-uri, python-wadllib, python-lazr-restfulclient and python-launchpadlib. We built these separately, staged their files and package metadata, checked out [upstream trunk](https://code.launchpad.net/~cpu-checker-dev/cpu-checker/trunk) at revision 41 and supplied the local branch for the failed `lp:cpu-checker` shortcut with `makepkg --holdver`.
- For the Go projects we populated the module cache from each release's module files before the offline build. For Heroku we staged the upstream v11.14.0 Git revision `847d18ef3731cabaa20cdf24b39f2ca64dc4104f` and prefetched npm dependencies without running lifecycle scripts. The build used the local cache in offline mode.

## Historical results

2026-12-20 UTC, x86-64. The [original 355](../DistroBridge-coverage.csv) contain **42 community previews**. These use 45 AUR package names from 40 package bases. Each base was attempted in a disposable Arch container. A shared base can supply several packages, and multiple commands can require the same artifact.

- **26/42** had an archive for every AUR component with successful build and archive checks and exit zero.
- **3/42** produced checked archives but the timeout wrapper returned 124. These stay separate. Both ICU builds reported successful tests. OpenSSL reported PASS across 159 test files and 2,666 tests. The three builds continued through packaging after the timeout signal. The check logs show the requested package identities and payloads, but the wrapper exit was nonzero.
- **13/42** lacked one or more required archives. None of these categories counts as a native translation.
- The remaining 50 blocked cases were reviewed against the [previous reasons](REVIEW-95.md) and the [per-case list](KNOWN-UNSUPPORTED.md). We found no additional complete, verified native replacements. We preserved driver series, snapshot dates, upgrade limits and trust restrictions by refusing to guess.

### Procedure and limits

The local Arch base image ID was `sha256:815bb91015ca087e17529cb5346f89da5cf5d5cbce7d556acc2f0f2c0245ebf9`. Build dependencies came from the Arch repositories or separate local community builds. Source archives and pinned recipe keys were staged ahead of the builds. Each unprivileged build used no network, dropped capabilities, no new privileges, resource limits and read-only input mounts. We did not disable signature verification. Recipe sources and repository packages can change.

For each archive, `makepkg --holdver --noconfirm` produced the package, `pacman -Qp` read the identity, and `bsdtar -tf` checked for .PKGINFO and a usr/ payload. A binary repack does not compile the upstream program. For SQL Server tools, realmd and Nagios NRPE we also rebuilt the community dependency and staged it with a private package database. We did not perform end-to-end installs of the 42 user commands, exercise services or test licensing. No binaries from these recipes are included in the ZIP.

Seven additional probes passed on freshly extracted archives inside network-disabled containers. Git FTP, mongodump and mongorestore printed versions. adcli and MySQLTuner printed help. The Byobu scripts and ldapadduser passed shell syntax checks. Pamtester was executable and its linkage check reported no missing libraries. These checks cover seven package names, including one MongoDB package with two binaries.

### Results by original row

The table shows only AUR components. See the linked CSV for companion repository packages. A missing version means the archive could not be checked.

| Case | AUR components and built versions | Result |
| ---: | --- | --- |
| 4 | `git-ftp 1.6.0-1` | Archive checks passed. |
| 11 | `icu70 70.1-3` | Archive checked, wrapper timeout (124). |
| 12 | `icu74 74.2-11` | Archive checked, wrapper timeout (124). |
| 16 | `heroku-cli` | npm dependency unavailable offline. |
| 19 | `microsoft-edge-stable-bin 159.0.4402.70-1` | Archive checks passed. |
| 21 | `mssql-tools 18.6.2.1-1` | Archive checks passed. |
| 22 | `mysql-clients` | Stopped after the time limit at 7% compilation. No tested MySQL archive. |
| 23 | `mysql` | Stopped after the time limit at 7% compilation. No tested MySQL archive. |
| 24 | `libmysqlclient` | Stopped after the time limit at 7% compilation. No tested MySQL archive. |
| 26 | `php-pear 1:1.10.26-2` | Archive checks passed. |
| 33 | `openssl-1.1 1.1.1.w-15` | Archive checked, wrapper timeout (124). |
| 46 | `usb-creator 0.4.1-1` | Archive checks passed. |
| 54 | `pamtester 0.1.2-4` | Archive checks passed. |
| 68 | `bacula-console` · `bacula-fd` · `bacula-dir-postgresql` · `bacula-sd` | C++ compilation failed on an OpenSSL X509_EXTENSION const conversion. |
| 69 | `bacula-client` | C++ compilation failed on an OpenSSL X509_EXTENSION const conversion. |
| 77 | `mysql` | Stopped after the time limit at 7% compilation. No tested MySQL archive. |
| 81 | `mysqltuner 2.9.4-1` | Archive checks passed. |
| 88 | `log4j 2.26.1-1` · `slf4j 2.0.17-1` | Archive checks passed. |
| 89 | `drbd-utils-git 9.31.0-1` | Archive checks passed. |
| 98 | `schema2ldif 1.3-2` | Archive checks passed. |
| 123 | `nagios 4.5.15-1` · `nagios-nrpe-plugin` | Compilation and linkage failed, including an unresolved ENGINE_load_builtin_engines. |
| 125 | `telegraf` | Go modules unavailable offline. |
| 126 | `snapd 2.78-1` | Archive checks passed. |
| 132 | `ldapscripts 2.0.8-1` | Archive checks passed. |
| 134 | `realmd 0.17.1-2` | Archive checks passed. |
| 138 | `smbldap-tools 0.9.11-4` | Archive checks passed. |
| 147 | `networkd-dispatcher 2.2.4-0` | Archive checks passed. |
| 163 | `realmd 0.17.1-2` · `adcli 0.9.3.1.r1.g9c31bb0-1` | Archive checks passed. |
| 172 | `libhugetlbfs 2.24-1` | Archive checks passed. |
| 173 | `snapd 2.78-1` | Archive checks passed. |
| 174 | `cpu-checker-bzr` | Missing python-launchpadlib after installing Breezy. |
| 191 | `libmysqlclient` | Stopped after the time limit at 7% compilation. No tested MySQL archive. |
| 192 | `mod_wsgi 6.0.2-1` | Archive checks passed. |
| 196 | `tmux-plugin-manager 3.1.0-1` | Archive checks passed. |
| 198 | `byobu 7.25-1` | Archive checks passed. |
| 235 | `docker-sbx-bin 0.57.0-1` | Archive checks passed. |
| 239 | `docker-model-plugin` | Go modules unavailable offline. |
| 240 | `docker-model-plugin` | Go modules unavailable offline. |
| 286 | `docker-rootless-extras 29.10.2-1` | Archive checks passed. |
| 307 | `visual-studio-code-bin 1.151.1-1` · `visual-studio-code-insiders-bin 1797639372-1` | Archive checks passed. |
| 318 | `msodbcsql17 17.11.1.1-1` · `msodbcsql 18.7.1.1-1` · `mssql-tools 18.6.2.1-1` | Archive checks passed. |
| 320 | `mongodb-tools-bin 100.18.0-1` | Archive checks passed. |
