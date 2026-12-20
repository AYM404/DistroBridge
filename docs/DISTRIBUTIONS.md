# Distribution guide

Use the listed ID after `translate --to` or choose the display name in Guide. For example, open `#/guide?target=gentoo&q=install`. The table also includes template and edition choices. All package names outside the verified release snapshots need local checking.

| Name | Target | Preview | Notes |
|---|---|---|---|
| AlmaLinux | `almalinux` | DNF | Check the major release and enabled AlmaLinux repositories before using a Fedora name. |
| Alpine Linux | `alpine` | APK | Alpine uses musl and OpenRC. Keep main and community on the same branch. |
| antiX | `antix` | APT | Use Debian packages from the configured antiX sources. Check the init system before managing services. |
| Arch Linux | `arch` | Pacman | Keep the entire rolling system in sync. Never refresh the database alone before installing a package. |
| ArchLabs | `archlabs` | Pacman | Check the status of the ArchLabs repositories and signing keys before any upgrade. |
| ArcoLinux | `arcolinux` | Pacman | Check the status of legacy ArcoLinux repositories before installing from Arch. |
| Artix Linux | `artix` | Pacman | Choose packages for the installed init system. Arch service units may require replacements. |
| AV Linux | `avlinux` | APT | Keep the audio kernel and multimedia packages aligned with the installed MX or Debian base. |
| BackBox | `backbox` | APT | Check the Ubuntu base release and BackBox sources for the requested package. |
| Bazzite | `bazzite` | Homebrew | Use Homebrew for a user CLI and Flatpak for desktop applications. These previews do not modify the host image. |
| Bodhi Linux | `bodhi` | APT | Check whether this edition uses an Ubuntu or a Debian base. |
| CachyOS | `cachyos` | Pacman | Use configured CachyOS repositories and a full upgrade before switching optimized packages. |
| CentOS Stream | `centos` | DNF | Stream package versions can differ from RHEL and Fedora. Check enabled repositories. |
| Clear Linux | `clear-linux` | Platform guidance | The project was discontinued. Inspect installed bundles for migration. No supported live package transaction is assumed. Inspect with `swupd bundle-list`. |
| Deepin | `deepin` | APT | Check the Deepin release repository. Desktop packages may have Deepin-specific names. |
| Debian | `debian` | APT | Select Debian 12 or 13 to check a package against a release snapshot. |
| Devuan | `devuan` | APT | Use Devuan repositories and check compatibility with the installed non-systemd init system. |
| elementary OS | `elementary` | APT | Check Ubuntu base packages separately from Flatpak applications in AppCenter. |
| EndeavourOS | `endeavouros` | Pacman | Check EndeavourOS repositories before looking for a community build. |
| Fedora | `fedora` | DNF | For Fedora Workstation or Server. Select Silverblue or CoreOS for image-based editions. |
| Fedora CoreOS | `fedora-coreos` | rpm-ostree | Prefer declarative provisioning and containers. A layered RPM changes the next deployment and usually requires a reboot. Inspect with `rpm-ostree status`. |
| Fedora Silverblue | `silverblue` | rpm-ostree | Prefer Flatpak or Toolbx for apps. Layering RPMs changes a deployment and usually needs a reboot. Inspect with `rpm-ostree status`. |
| Flatcar Container Linux | `flatcar` | Platform guidance | Use a container or provision a system extension. Inspect the operating system image before choosing an extension. Inspect with `cat /etc/os-release`. |
| Garuda Linux | `garuda` | Pacman | Review distribution upgrade guidance and snapshots before a full rolling upgrade. |
| Gentoo | `gentoo` | Portage | Check package atoms, USE flags and slots. Portage can build packages locally. |
| KDE neon | `neon` | APT | Use the Ubuntu base release for package names. Check neon upgrade guidance for Plasma. |
| Kali Linux | `kali` | APT | Use Kali repositories. Check package candidates against the installed rolling snapshot. |
| Kubuntu | `kubuntu` | APT | Use the Ubuntu base release. KDE applications can also come from Discover. |
| Linux Lite | `linuxlite` | APT | Check the Ubuntu release and Lite sources before installing. |
| Linux Mint | `linuxmint` | APT | Mint and LMDE have different base releases. Verify Ubuntu or Debian names in the configured repositories. |
| Lubuntu | `lubuntu` | APT | Use the Ubuntu release and check the LXQt package selection. |
| Mageia | `mageia` | URPMI | Check the configured media and enabled repositories before installing an RPM. |
| Manjaro | `manjaro` | Pacman | Manjaro has its own branches. Do not mix them with Arch repositories. |
| MX Linux | `mx` | APT | Check the MX and Debian sources. Verify whether this session uses SysVinit or systemd. |
| NixOS | `nixos` | Nix profile | This is a user profile preview using flakes. Declare system packages in configuration.nix for a reproducible host. |
| Nobara | `nobara` | DNF | Use Nobara’s supported updater for a full system upgrade. Package names can differ from Fedora. |
| openSUSE Leap | `opensuse-leap` | Zypper | Use the enabled Leap repositories. A distribution migration is a separate step. |
| openSUSE Tumbleweed | `tumbleweed` | Zypper | Use a distribution upgrade to align the system with the rolling snapshot. |
| Oracle Linux | `ol` | DNF | Review Oracle Linux release channels, module streams and kernel choices. |
| Parrot OS | `parrot` | APT | Use the configured Parrot repositories and the distribution updater for full upgrades. |
| PCLinuxOS | `pclinuxos` | APT-RPM | APT here manages RPMs. Do not use Debian archives or Debian-specific package names. |
| Peppermint OS | `peppermint` | APT | Confirm the Debian or Devuan edition before choosing services. |
| Pop!_OS | `pop` | APT | Check the Ubuntu base and System76 repositories before replacing desktop or driver packages. |
| postmarketOS | `postmarketos` | APK | Check the postmarketOS branch and device architecture before using Alpine names. |
| Puppy Linux | `puppy` | Platform guidance | Choose the Puppy Package Manager for your build. The compatible upstream distribution depends on the Puppy edition. Inspect with `cat /etc/DISTRO_SPECS`. |
| PureOS | `pureos` | APT | Check availability in the free software repositories for your PureOS release. |
| Qubes OS | `qubes` | Platform guidance | Choose the Debian or Fedora template target and work inside that template. Do not install application packages in dom0. Inspect with `cat /etc/os-release`. |
| Raspberry Pi OS | `raspbian` | APT | Verify ARM architecture and Raspberry Pi repositories. The x86 index cannot validate this device. |
| Red Hat Enterprise Linux (RHEL) | `rhel` | DNF | Check major version, entitlements and module streams. Fedora names are hints only. |
| Rocky Linux | `rocky` | DNF | Check matching major version repositories and optional channels. |
| Slackware | `slackware` | slackpkg | Set an appropriate mirror first. Review dependencies separately and check each package match. |
| Slax | `slax` | Platform guidance | Choose the Debian or Slackware edition below. Verify persistence before making changes. Inspect with `cat /etc/os-release`. |
| Solus | `solus` | eopkg | Use the Solus repository and check that eopkg is available on your edition. |
| SteamOS | `steamos` | Flatpak | Use Desktop Mode with Flathub configured for supported desktop apps. Host pacman changes may be lost on update. Inspect with `flatpak remotes`. |
| SUSE Linux Enterprise Server (SLES) | `sles` | Zypper | Verify product registration, service pack and enabled modules. |
| Tails | `tails` | APT | Use Additional Software with Persistent Storage if appropriate. Installing packages may affect privacy or disappear on restart. |
| Talos Linux | `talos` | Platform guidance | Talos has no interactive package shell. Inspect the cluster from a configured administrator workstation and provision extensions with a compatible image. Inspect with `talosctl version`. |
| Tiny Core Linux | `tinycore` | Tiny Core extensions | Check extension names for your architecture. The install operation also adds an OnBoot entry. |
| Trisquel | `trisquel` | APT | Check the free software archive. Proprietary packages may be absent. |
| Ubuntu | `ubuntu` | APT | Select an Ubuntu release to check names. Some desktop packages transition to Snap. |
| Ubuntu Budgie | `ubuntu-budgie` | APT | Use the Ubuntu release and check the Budgie desktop packages. |
| Ubuntu MATE | `ubuntu-mate` | APT | Use the Ubuntu base and check MATE package availability. |
| Ubuntu Studio | `ubuntu-studio` | APT | Check the Ubuntu Studio release before changing the audio or low-latency stack. |
| Vanilla OS | `vanilla` | Flatpak | Use Flatpak for desktop apps. For CLI tools select the actual VSO or Apx subsystem distribution instead of changing the host. Inspect with `flatpak remotes`. |
| Void Linux | `void` | XBPS | Check the libc variant and architecture before installing. A full upgrade may require a second pass after updating XBPS. |
| Whonix | `whonix` | APT | Check whether this is the Workstation or Gateway. Review privacy implications before adding packages. |
| Xubuntu | `xubuntu` | APT | Use the Ubuntu base and check Xfce-specific package availability. |
| Zorin OS | `zorin` | APT | Check the installed Ubuntu base. Software may also offer Flatpak and Snap versions. |
| Qubes OS · Debian template | `qubes-debian` | APT | Run in the Debian template only. Never use this application preview in dom0. |
| Qubes OS · Fedora template | `qubes-fedora` | DNF | Run in the Fedora template only. Never use this application preview in dom0. |
| Slax · Debian edition | `slax-debian` | APT | Confirm the edition and persistent storage first. |
| Slax · Slackware edition | `slax-slackware` | slackpkg | Check the mirror and persistent storage for this Slax edition. |
| RHEL 9 | `rhel-9` | DNF | Check major version, entitlements and module streams. Fedora names are hints only. |

Additional references include [Void](https://docs.voidlinux.org/xbps/index.html), [Gentoo](https://wiki.gentoo.org/wiki/Handbook:AMD64/Working/Portage), [Solus](https://help.getsol.us/docs/user/package-management/basics/), [Nix profiles](https://nix.dev/manual/nix/2.19/command-ref/new-cli/nix3-profile-install), [Qubes templates](https://www.qubes-os.org/doc/how-to-install-software/), [Bazzite](https://docs.bazzite.gg/Installing_and_Managing_Software/Homebrew/), [Flatcar](https://www.flatcar.org/docs), [Vanilla OS](https://docs.vanillaos.org/handbook/en/install-and-manage-applications), [SteamOS](https://help.steampowered.com/en/faqs/view/671A-4453-E8D2-323C), [Mageia](https://blog.mageia.org/en/2020/08/28/news-from-our-package-manager-urpmi/) and [Tiny Core](https://wiki.tinycorelinux.net/doku.php?id=wiki%3Atce-load).
