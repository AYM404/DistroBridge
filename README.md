<p align="center"><img src="assets/logo.svg" width="124" alt="Two packages linked by a bridge"></p>
<h1 align="center">DistroBridge</h1>
<p align="center">Translate package commands, compare Linux distributions and take your app list with you.</p>

<p align="center">
  <a href="https://github.com/AYM404/DistroBridge/actions/workflows/distrobridge-tests.yml"><img src="https://github.com/AYM404/DistroBridge/actions/workflows/distrobridge-tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/browser-offline-087965" alt="Offline browser app">
  <img src="https://img.shields.io/badge/CLI-Python%203.10%2B-306998" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/license-MIT%20or%20Apache--2.0-364859" alt="MIT or Apache 2.0">
</p>
<p align="center"><a href="https://aym404.github.io/DistroBridge/">Live demo</a> · <a href="https://github.com/AYM404/DistroBridge/releases/latest/download/DistroBridge.zip">Download ZIP</a> · <a href="docs/USAGE.md">Docs</a> · <a href="CHANGELOG.md">Changelog</a></p>

![Dark mode demo showing an APT install command translated for Arch, Fedora and Alpine, followed by a side-by-side comparison of all five package managers](assets/demo.gif)

## Why DistroBridge?

- See how package names change when you switch distributions.
- Compare commands before copying them. The browser never runs a command.
- Get a reason when the destination lacks a safe equivalent.
- Use the same translation rules in a browser or a terminal.

For example, the same request for Git and pip uses different package names on Arch and Fedora.

```text
Ubuntu   apt install -y git python3-pip
Arch     pacman -S --needed git python-pip
Fedora   dnf install git python3-pip
```

## Quick start

1. [Download the latest release](https://github.com/AYM404/DistroBridge/releases/latest) and extract `DistroBridge.zip`.
2. Open `DistroBridge.html` in your browser. No installation required.
3. Paste a package command, choose your destination and review the preview.

### Which one do I use?

| Goal | Start here |
| --- | --- |
| Translate one command | [Open the demo](https://aym404.github.io/DistroBridge/) |
| Compare packages without internet access | Open the downloaded HTML |
| Move an installed app list to another Linux machine | [Use the CLI](docs/USAGE.md) |

### For power users

From the extracted release directory, preview a preset with Python 3.10 or later.

```sh
python3 dist/distrobridge.pyz restore terminal --target arch
```

To install the CLI with pipx, run `pipx install .` from the source directory.

### Scan a Linux system

Run the local CLI as your regular user. Open the matching HTML file, choose **Inventory → Open inventory** and select the exported JSON. Review the unmapped entries before exporting a portable profile.

```sh
distrobridge detect --json
distrobridge scan --target arch --export inventory.json
```

**Recognized** means a package has a catalog ID. **Portable** means the selected destination has an install preview for that ID. Choose a destination in Inventory to limit your profile. The JSON file stays reusable across destinations.

The browser cannot scan your computer directly. See [inventory usage](docs/USAGE.md#system-inventory) for sources, limits and privacy.

## Features

| Tool | What you can do |
| --- | --- |
| Translate | Compare install, removal and maintenance commands. |
| Catalog | Search 2,158 portable entries and build a package list. |
| Inventory | Inspect installed software locally and export selected catalog matches. |
| Presets | Start with a collection such as terminal tools. |
| Guide | Compare tasks and distribution notes across 87 target entries, including editions and templates. |
| Profiles | Export a list on one machine and preview the restore on another. |
| CLI | Check local inventory, inspect plans and work with profile files. |

| Manager | Example targets |
| --- | --- |
| APT | Debian, Ubuntu, Linux Mint |
| DNF | Fedora, Rocky Linux, AlmaLinux |
| Pacman | Arch Linux, Manjaro, EndeavourOS |
| Zypper | openSUSE Leap and Tumbleweed |
| APK | Alpine Linux, postmarketOS |

Some guide entries explain manual steps or host restrictions. Package availability depends on the release and enabled repositories.

<p align="center">
  <img src="screens/translator.png" width="41%" alt="Translator with a native package preview">
  <img src="screens/guide.png" width="41%" alt="Guide to equivalent package manager commands">
  <img src="screens/mobile-catalog.png" width="13%" alt="Mobile catalog with package selection">
</p>

## CLI examples

Run these from the release directory. Comments show selected output lines.

```sh
python3 dist/distrobridge.pyz translate --to fedora -- "apt install -y git python3-pip"
# dnf install git python3-pip

python3 dist/distrobridge.pyz restore terminal --target arch
# pacman -S --needed zsh tmux neovim ripgrep fd fzf bat htop

python3 dist/distrobridge.pyz translate --to arch -- "apt install google-chrome-stable"
# `google-chrome-stable` is a vendor package. Check the publisher's install page for your distribution.

python3 dist/distrobridge.pyz translate --to arch -- "RUN apt-get install -y git"
# pacman -S --needed git
```

## How it works

```mermaid
flowchart LR
    Input --> Parser --> Rules["Shared commands.json"]
    Rules --> JS["Browser planner"]
    Rules --> Python["Python planner"]
    JS --> Result["Preview and warnings"]
    Python --> Result
```

[The parity check](distrobridge-web/check.py) compares the two planners on the same inputs.

## Safety and privacy

The downloaded HTML works offline without telemetry. It never executes pasted commands. Review output before using it and remove sensitive data before sharing profiles or links.

CLI translation is a preview. A local restore can install packages. Use `--dry-run` to inspect a local restore without applying it.

## Documentation

- [Usage](docs/USAGE.md) · [Distributions](docs/DISTRIBUTIONS.md) · [Rules](docs/RULES.md)
- [Test evidence](docs/CORPUS.md) · [Unsupported cases](docs/KNOWN-UNSUPPORTED.md) · [Limitations](docs/LIMITATIONS.md)
- [Arch build notes](docs/AUR-BUILDS.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

## Contributing and credits

[Report a wrong translation](https://github.com/AYM404/DistroBridge/issues/new?template=wrong_translation.yml&labels=translation) with a minimal example and a link to the official package documentation. Report sensitive issues [privately](SECURITY.md).

Choose the [MIT](LICENSE) or [Apache 2.0](LICENSE-APACHE) license. Inter and JetBrains Mono retain their [font licenses](distrobridge-web/fonts).
