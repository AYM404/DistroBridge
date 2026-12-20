# Review of the 95 refusals

The [355 original inputs](../tests/corpus/independent.jsonl) and target distributions are unchanged. Of the 95 previous refusals, 84 target Arch and 11 target Ubuntu. We checked repository names and candidate providers in disposable x86-64 containers on 2026-12-19 UTC. We installed and exercised all three new translations. We did not execute the 95 inputs as scripts. Repository queries and AUR records alone do not prove functionality.

## Three native installs

| Case | Source checked | Arch command tested | Evidence and boundaries |
| --- | --- | --- | --- |
| 20 | Ubuntu 22.04, Mono 6.8 and NuGet 2.8.7 | `pacman -S --needed mono nuget` | Arch Mono 6.12 compiled and ran a C# probe. NuGet 6.11.1 printed help. Ubuntu's older NuGet help hung with redirected output and passed in a pseudo-terminal. Package feeds and optional Mono services were not tested. |
| 105 | Ubuntu 24.04, Open vSwitch 3.3.9 with DPDK 23.11.7 | `pacman -S --needed openvswitch` | Arch ovs-vswitchd 4.0.1 reported DPDK 25.11.3. Checked library linkage and the dpdk_initialized schema field. No live switching, device binding or huge page configuration was tested. |
| 179 | Ubuntu 26.04, qemu-utils-hwe 10.2.1 | `pacman -S --needed qemu-img` | Both packages supplied qemu-img, qemu-io, qemu-nbd and qemu-storage-daemon. All four returned versions. Created and checked a small qcow2 image on both sides. Arch 11.1.4 follows its own release cycle. No Ubuntu HWE policy or optional block drivers are implied. |

- [APT's HTTPS transport](https://packages.ubuntu.com/noble/apt-transport-https) is transitional. We synchronized Arch through HTTPS and confirmed Pacman's curl dependency. A mixed APT install reports the omission. An isolated request remains blocked. [NuGet on Arch](https://archlinux.org/packages/extra/any/nuget/) includes a Mono dependency.
- [Ubuntu's DPDK package](https://documentation.ubuntu.com/server/how-to/networking/dpdk-with-open-vswitch/) uses a separate daemon. [Arch Open vSwitch](https://archlinux.org/packages/extra/x86_64/openvswitch/) bundles support. [Enabling DPDK](https://docs.openvswitch.org/en/latest/intro/install/dpdk/) is a separate configuration step.
- Compare [Ubuntu's HWE package](https://packages.ubuntu.com/resolute/qemu-utils-hwe), [Ubuntu's lifecycle](https://ubuntu.com/os/docs/latest/how-to/virtualization/vm-tooling/virt-hwe/) and the [Arch file list](https://archlinux.org/packages/extra/x86_64/qemu-img/files/).
- The [review overlay](../tests/corpus/review-3.2.jsonl) adds exact commands and required warnings. The [full comparison](../DistroBridge-coverage.csv) lists every input and its actual preview. All 260 previous outputs and all 42 community previews stayed identical.

## Fifty retained refusals without a complete alternative

See [per-input reasons](KNOWN-UNSUPPORTED.md). No partial command contributes to coverage.

| Cases | Decision |
| --- | --- |
| 6, 56, 62, 84, 87, 91, 155, 199, 204, 315, 327 | APT repository helpers, automatic upgrades, distro-specific archives, installers and task selection need their original distribution. A working HTTPS transport cannot replace PPA tooling. |
| 42, 177 | Arch installation and Ubuntu virtualization stack selectors manage distribution-specific components. |
| 49, 50, 109 | Hardware, kernel and driver requirements matter. An unversioned driver can select an incompatible stack. |
| 63, 78, 124, 189, 190 | No verified native build of the requested utility or full suite in the target repositories. A gem or project build changes the installer and trust model. |
| 79 | The Arch XtraBackup binary reported 9.7.2. Ubuntu 24.04 offered 8.0.35. The database series is unknown. No database backup or restore was attempted. |
| 127, 129, 154, 168, 202, 207 | Different service versions, certificate provisioning, system configuration or guest setup. Related tools cannot reproduce all requested components. |
| 156, 157, 158, 160, 161 | A rolling Arch repository cannot preserve an Ubuntu snapshot date. |
| 159, 229, 299 | A full system upgrade changes the scope of a refresh. Trust bypasses and install-only-if-already-present requirements cannot be dropped. |
| 225, 249 | Ubuntu 24.04 yq is the jq wrapper, unlike Alpine’s Go implementation. The enabled Ubuntu repositories offered no awscli candidate. |
| 248 | The input misspells build-essential. The browser offers a correction and waits for the user to choose it. |
| 265, 266, 281, 282, 292, 303 | Vendor provisioning, FIPS requirements, retired Docker plugins or service entitlements have no verified native replacement. |
| 333, 334, 340 | LSB interfaces, Yum utilities and a musl compatibility layer cannot be substituted with partial equivalents on Ubuntu. |
| 351, 352 | Void tools and pinned builds have no verified Ubuntu 24.04 package set. Building them from source changes the operation. |

## Forty-two community previews

The Arch container queried the [AUR metadata API](https://aur.archlinux.org/rpc/) for all 45 distinct community package names below. They had version records and no out-of-date marker at lookup time. We checked the seven native names against Arch's package database. We did not build, install or run community recipes. Review each build script, dependency and publisher before use.

For case 22, Arch's percona-server-clients provided mysql, mysqladmin and mysqldump reporting 9.7.4. For cases 24 and 191, a C probe using mysql.h and mysql_config linked to libmariadb.so.3 and returned client version 3.4.12. Neither experiment proves Oracle client compatibility. These remain manual choices.

| Source case | Input | AUR record and version or native component |
| --- | --- | --- |
| [4](https://github.com/actions/runner-images/blob/main/images/ubuntu-slim/scripts/build/install-git.sh#L24) | `apt-get install git-ftp` | [git-ftp](https://aur.archlinux.org/packages/git-ftp) 1.6.0-1 |
| [11](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-dotnetcore-sdk.sh#L32) | `apt-get install --no-install-recommends libicu70` | [icu70](https://aur.archlinux.org/packages/icu70) 70.1-3 |
| [12](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-dotnetcore-sdk.sh#L36) | `apt-get install --no-install-recommends libicu74` | [icu74](https://aur.archlinux.org/packages/icu74) 74.2-11 |
| [16](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-heroku.sh#L17) | `apt-get install heroku` | [heroku-cli](https://aur.archlinux.org/packages/heroku-cli) 11.14.0-1 |
| [19](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-microsoft-edge.sh#L20) | `apt-get install --no-install-recommends microsoft-edge-stable` | [microsoft-edge-stable-bin](https://aur.archlinux.org/packages/microsoft-edge-stable-bin) 159.0.4402.70-1 |
| [21](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-mssql-tools.sh#L10) | `apt-get install mssql-tools unixodbc-dev` | [mssql-tools](https://aur.archlinux.org/packages/mssql-tools) 18.6.2.1-1, unixodbc (native) |
| [22](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-mysql.sh#L18) | `apt-get install mysql-client` | [mysql-clients](https://aur.archlinux.org/packages/mysql-clients) 26.10.0.1-2 |
| [23](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-mysql.sh#L21) | `apt-get install mysql-server` | [mysql](https://aur.archlinux.org/packages/mysql) 26.10.0.1-2 |
| [24](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-mysql.sh#L24) | `apt-get install libmysqlclient-dev` | [libmysqlclient](https://aur.archlinux.org/packages/libmysqlclient) 26.10.0.1-2 |
| [26](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-php.sh#L84) | `apt-get install --no-install-recommends php-pear` | [php-pear](https://aur.archlinux.org/packages/php-pear) 1:1.10.26-2 |
| [33](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-sqlpackage.sh#L17) | `apt-get install --no-install-recommends libssl1.1` | [openssl-1.1](https://aur.archlinux.org/packages/openssl-1.1) 1.1.1.w-15 |
| [46](https://github.com/canonical/ubuntu-desktop-documentation/blob/main/docs/how-to/create-a-bootable-usb-stick.md#L92) | `sudo apt install usb-creator-gtk` | [usb-creator](https://aur.archlinux.org/packages/usb-creator) 0.4.1-1 |
| [54](https://github.com/canonical/ubuntu-desktop-documentation/blob/main/docs/how-to/log-in-using-a-smart-card.md#L596) | `sudo apt install pamtester` | [pamtester](https://aur.archlinux.org/packages/pamtester) 0.1.2-4 |
| [68](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/backups/install-bacula.md#L77) | `sudo apt install bacula` | [bacula-console](https://aur.archlinux.org/packages/bacula-console) 15.0.3-1, [bacula-fd](https://aur.archlinux.org/packages/bacula-fd) 15.0.3-1, [bacula-dir-postgresql](https://aur.archlinux.org/packages/bacula-dir-postgresql) 15.0.3-1, [bacula-sd](https://aur.archlinux.org/packages/bacula-sd) 15.0.3-1 |
| [69](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/backups/install-bacula.md#L867) | `sudo apt install bacula-fd` | [bacula-client](https://aur.archlinux.org/packages/bacula-client) 15.0.3-2 |
| [77](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/databases/install-mysql.md#L32) | `sudo apt install mysql-server` | [mysql](https://aur.archlinux.org/packages/mysql) 26.10.0.1-2 |
| [81](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/databases/install-mysql.md#L421) | `sudo apt install mysqltuner` | [mysqltuner](https://aur.archlinux.org/packages/mysqltuner) 2.9.4-1 |
| [88](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/graphics/gpu-virtualization-with-qemu-kvm.md#L195) | `sudo apt install unzip default-jre tomcat9 liblog4j2-java libslf4j-java` | unzip (native), jre-openjdk (native), tomcat9 (native), [log4j](https://aur.archlinux.org/packages/log4j) 2.26.1-1, [slf4j](https://aur.archlinux.org/packages/slf4j) 2.0.17-1 |
| [89](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/high-availability/install-drbd.md#L32) | `sudo apt install drbd-utils` | [drbd-utils-git](https://aur.archlinux.org/packages/drbd-utils-git) 9.31.0-1 |
| [98](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/kerberos/kerberos-with-openldap-backend.md#L88) | `sudo apt install schema2ldif` | [schema2ldif](https://aur.archlinux.org/packages/schema2ldif) 1.3-2 |
| [123](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/observability/install-nagios.md#L40) | `sudo apt install nagios4 nagios-nrpe-plugin` | [nagios](https://aur.archlinux.org/packages/nagios) 4.5.15-1, [nagios-nrpe-plugin](https://aur.archlinux.org/packages/nagios-nrpe-plugin) 4.0.3-1 |
| [125](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/observability/set-up-your-lma-stack.md#L85) | `apt install telegraf` | [telegraf](https://aur.archlinux.org/packages/telegraf) 1.41.0-1 |
| [126](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/observability/set-up-your-lma-stack.md#L190) | `apt install snapd` | [snapd](https://aur.archlinux.org/packages/snapd) 2.78-1 |
| [132](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/openldap/users-and-groups.md#L38) | `sudo apt install ldapscripts` | [ldapscripts](https://aur.archlinux.org/packages/ldapscripts) 2.0.8-1 |
| [134](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/samba/member-server-in-an-ad-domain.md#L42) | `sudo apt install realmd samba` | [realmd](https://aur.archlinux.org/packages/realmd) 0.17.1-2, samba (native) |
| [138](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/samba/openldap-backend-legacy.md#L42) | `sudo apt install samba smbldap-tools` | samba (native), [smbldap-tools](https://aur.archlinux.org/packages/smbldap-tools) 0.9.11-4 |
| [147](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/security/install-openvpn.md#L581) | `sudo apt install networkd-dispatcher` | [networkd-dispatcher](https://aur.archlinux.org/packages/networkd-dispatcher) 2.2.4-0 |
| [163](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/sssd/with-active-directory.md#L48) | `sudo apt install sssd-ad sssd-tools realmd adcli` | sssd (native), [realmd](https://aur.archlinux.org/packages/realmd) 0.17.1-2, [adcli](https://aur.archlinux.org/packages/adcli) 0.9.3.1.r1.g9c31bb0-1 |
| [172](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/virtualisation/libvirt.md#L566) | `apt install libhugetlbfs-bin` | [libhugetlbfs](https://aur.archlinux.org/packages/libhugetlbfs) 2.24-1 |
| [173](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/virtualisation/multipass.md#L42) | `sudo apt install snapd` | [snapd](https://aur.archlinux.org/packages/snapd) 2.78-1 |
| [174](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/virtualisation/qemu.md#L44) | `sudo apt install cpu-checker` | [cpu-checker-bzr](https://aur.archlinux.org/packages/cpu-checker-bzr) r41-5 |
| [191](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/web-services/install-ruby-on-rails.md#L61) | `sudo apt install libmysqlclient-dev` | [libmysqlclient](https://aur.archlinux.org/packages/libmysqlclient) 26.10.0.1-2 |
| [192](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/how-to/web-services/use-apache2-modules.md#L36) | `sudo apt install libapache2-mod-wsgi-py3` | [mod_wsgi](https://aur.archlinux.org/packages/mod_wsgi) 6.0.2-1 |
| [196](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/reference/other-tools/terminal-multiplexers.md#L311) | `sudo apt install tmux-plugin-manager` | [tmux-plugin-manager](https://aur.archlinux.org/packages/tmux-plugin-manager) 3.1.0-1 |
| [198](https://github.com/canonical/ubuntu-server-documentation/blob/main/docs/reference/other-tools/terminal-multiplexers.md#L369) | `sudo apt install byobu` | [byobu](https://aur.archlinux.org/packages/byobu) 7.25-1 |
| [235](https://github.com/docker/docs/blob/main/content/get-docker/sandboxes.md#L43) | `sudo apt install docker-sbx` | [docker-sbx-bin](https://aur.archlinux.org/packages/docker-sbx-bin) 0.57.0-1 |
| [239](https://github.com/docker/docs/blob/main/content/manuals/ai/model-runner/examples.md#L82) | `sudo apt-get install -y docker-model-plugin` | [docker-model-plugin](https://aur.archlinux.org/packages/docker-model-plugin) 1.2.8-1 |
| [240](https://github.com/docker/docs/blob/main/content/manuals/ai/model-runner/get-started.md#L44) | `sudo apt-get install docker-model-plugin` | [docker-model-plugin](https://aur.archlinux.org/packages/docker-model-plugin) 1.2.8-1 |
| [286](https://github.com/docker/docs/blob/main/content/manuals/engine/security/rootless/_index.md#L97) | `sudo apt-get install -y docker-ce-rootless-extras` | [docker-rootless-extras](https://aur.archlinux.org/packages/docker-rootless-extras) 29.10.2-1 |
| [307](https://github.com/microsoft/vscode-dev-containers/blob/main/.devcontainer/install.sh#L11) | `apt-get -y install code code-insiders` | [visual-studio-code-bin](https://aur.archlinux.org/packages/visual-studio-code-bin) 1.151.1-1, [visual-studio-code-insiders-bin](https://aur.archlinux.org/packages/visual-studio-code-insiders-bin) 1797639372-1 |
| [318](https://github.com/microsoft/vscode-dev-containers/blob/main/containers/dotnet-mssql/.devcontainer/mssql/installSQLtools.sh#L8) | `apt-get -y install unixodbc-dev msodbcsql17 libunwind8 mssql-tools` | unixodbc (native), [msodbcsql17](https://aur.archlinux.org/packages/msodbcsql17) 17.11.1.1-1, [msodbcsql](https://aur.archlinux.org/packages/msodbcsql) 18.7.1.1-1, libunwind (native), [mssql-tools](https://aur.archlinux.org/packages/mssql-tools) 18.6.2.1-1 |
| [320](https://github.com/microsoft/vscode-dev-containers/blob/main/containers/javascript-node-mongo/.devcontainer/Dockerfile#L12) | `apt-get install -y mongodb-database-tools` | [mongodb-tools-bin](https://aur.archlinux.org/packages/mongodb-tools-bin) 100.18.0-1 |

## Reproduce the Arch installs

Run the [fixed smoke test](../tools/arch-mapping-smoke.sh) from the project root with Docker. Use a disposable container. The manual Actions job also runs it. The script contains literal reviewed commands. It never executes planner output.

```sh
docker run --rm -v "$PWD/tools/arch-mapping-smoke.sh:/smoke.sh:ro" archlinux:base bash /smoke.sh
```

These are the repository digests used locally. The upstream repositories can change independently of the images.

```text
archlinux:base  sha256:41533ff3bb032b592d715e3b9cb77853bb2135778af096eb618cec6e80eac08c
ubuntu:22.04    sha256:f8094bc50f643efc04935a4bc01e4050c7e117cfaefc6653c8215aa876f7762f
ubuntu:24.04    sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18
ubuntu:26.04    sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd
```
