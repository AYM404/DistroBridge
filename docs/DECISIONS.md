# Release decisions

Keep Python for the existing CLI and JavaScript for the offline page. Rust handles optional build-time catalog checks and is unnecessary on the receiving machine.

Separate preview-only profiles from host detection. Prefer a clear refusal to an invented package command. Give template or edition choices when the operating system alone cannot identify a package manager.

Keep the original profile format and split oversized CLI exports into independent files. Check the aggregate inventory during the Linux smoke test.

## Preview decisions

- The fix list asks for verified mappings and also expects the same packages to be absent. Verified names take priority. An unmapped source uses not_in_catalog. Only an explicit missing entry from a saved index triggers absent_from_snapshot. Vendor links require user action. VirtualBox DKMS and Microsoft's font installer are distribution packaging cases, so they have their own guidance.
- The CLI translate command and browser request reviewed previews. The Python and JS APIs default to strict behavior because the original contract and tests reject lossy purge conversions and irrelevant --purge flags. Use `translate(..., reviewed=True)` or `plan(line, target, false, true)` for the public preview policy. No approximation was added to local execution.
- [Pacman](https://man.archlinux.org/man/pacman.8.en) -Rn suppresses backup creation. [APT](https://manpages.debian.org/trixie/apt/apt-get.8.en.html) purge can clear residual files. Pacman -Rs and [Zypper](https://manpages.opensuse.org/Tumbleweed/zypper/zypper.8.en.html) --clean-deps differ from APT's global cleanup. Warn on these preview pairs. Do not substitute a global autoremove for a named removal in other managers.
- Preserve the tested Docker cleanup idiom with an explicit index metadata warning. A package cache cleanup cannot guarantee removal of APT lists. Partial cache cleaning compares installed packages on Arch and download availability on APT.
- Refuse arbitrary -o configuration overrides, even with inline quotes. They may change transaction behavior. Refuse wildcard removals and named cross-manager APK upgrades instead of expanding them or upgrading the system. The [DNF group](https://dnf5.readthedocs.io/en/latest/commands/group.8.html) preview supports the development group. Group removal stays in DNF.
- [Arch Writer](https://archlinux.org/packages/extra/x86_64/libreoffice-fresh/files/), Git GUI, Mono development tools and PostgreSQL extensions use wider install providers. Do not infer reverse removals from these bundles. Check exact package contents, especially optional tools. No Tomcat 7 compatibility is assumed.
- The v2 labels were frozen before evaluation. The review adds two scope warnings after that initial run. Keep the first run and final result separate. See [the evaluation notes](CORPUS.md#independent-v2).

## Removal and simulation

[Pacman -Rn](https://man.archlinux.org/man/pacman.8) suppresses creation of .pacsave backups. [APT purge](https://manpages.debian.org/bookworm/apt/apt-get.8.en.html) can remove residual package configuration even after removal. Preserve -Rn and -Rs within Pacman. Refuse cross-family purge and recursive removal where the same effects cannot be promised. The combined -Rns form remains explicitly refused for compatibility with the safety constraint.

APT repair, simulation and only-upgrade flags are refused explicitly. Dropping any could turn a simulation into a transaction or add a package that was supposed to be already installed. Docker cache paths are exact allowlisted idioms. Cache cleanup can affect different metadata on different managers. No generic file deletion translation is available.

## Repository boundaries

Do not replace Redis with Valkey, MySQL with MariaDB or a requested JDK 17 or 21 with the Fedora 44 default. These require an application compatibility decision. APT repository helpers have no direct equivalent here. Generating locales requires a user choice of languages. These refusals name the missing capability. The design preserves the five primary manager families, narrow additional vocabularies and offline preview model.

## Size and notices

On the same Windows build, the single page went from 724,365 to 338,526 bytes (53.3% smaller). The original 481,560-byte data block included 140,165 bytes of catalog entries, 133,613 of reverse lookups and 143,699 of release data. Deduplicating these structures avoids external files. Before freezing, the review also found that plain install notes obscured meaningful differences. Source-specific messages now explain Void sync, forced Pacman refresh and possible loss of Firefox extended support.

## Package review

- Apply verified install providers only to the reviewed manager and target release. A shared runtime, bundled program or development package does not imply safe removal, an equivalent service configuration or a matching ABI.
- Keep the original v3 inputs, expectations and refusal codes frozen. Report the new score as a reviewed result. The first run remains in [CORPUS.md](CORPUS.md#v3-separate-evaluation).
- Keep community builds behind the existing refusal. Offline dependency staging and local recipe changes can produce a working archive even when the published build fails. Include the tested diffs and original recipe hashes in the [build notes](AUR-BUILDS.md) so readers can inspect those differences. The planner never applies them.

## Earlier preview decisions

- The CLI and browser translator use reviewed previews. The frozen low-level strict API still rejects install with purge and retains the historical chained Alpine cache approximation. Avoid using that legacy chain for real cleanup. The public paths refuse it. Both versions reject unrecognized deletion paths.
- [APT](https://manpages.debian.org/trixie/apt/apt-get.8.en.html) applies purge to removed packages. Preserve the install action and explain the omitted flag. Keep the legacy raw note for API compatibility, displaying only the longer explanation. Use a single vendor template with a separate link. Browser text is rendered with DOM text nodes.
- The literal APT lists cleanup has a separate action. [Pacman](https://man.archlinux.org/man/pacman.8.en) with two clean switches can delete the entire package cache. [APK](https://man.archlinux.org/man/apk-cache.8.en) cleans package archives. Neither is an index-only operation. Block these targets and any mixed public chain containing that step.
- [DNF5](https://dnf5.readthedocs.io/en/latest/commands/clean.8.html) can delete repository metadata. [Zypper](https://manpages.opensuse.org/Tumbleweed/zypper/zypper.8.en.html) distinguishes parsed metadata from raw metadata and packages. Preview only the metadata option. Recent APT distclean preserves signed Release files. Warn about this difference and the version requirement.
- [Release routes](V2-GAPS.md) are directional. Never infer removal from an install. Only the same-name Tor package has an explicit Arch removal route. Recognize the literal libusb development package alongside snapshot names without allowing user-supplied pins. [Tk is optional for Arch Python](https://archlinux.org/packages/core/x86_64/python/). Include it for IDLE and score the warning separately. [Fedora cross compilers](https://packages.fedoraproject.org/pkgs/cross-gcc/gcc-aarch64-linux-gnu/) support kernel builds only. Preserve both refusals.
- V2 is a reviewed regression sample. V3 uses new source domains and self-authored labels. Its first score and final score are reported separately. Archive checks for third-party builds cannot establish full migration equivalence or count toward native coverage.
- Fedora 44 case 169 failed a real compiler probe with the labelled mingw64-nsis package. RPM identified mingw32-nsis as the owner of the missing default x86 stub. That package compiled a minimal installer alone. We changed the provider and preserved the frozen label, costing one exact match. This test did not run the Windows installer.
