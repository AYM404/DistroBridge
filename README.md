<p align="center"><img src="assets/logo.svg" width="124" alt="Two packages linked by a bridge"></p>
<h1 align="center">DistroBridge</h1>
<p align="center">Translate Linux package commands and see which installed apps you can take to another distribution.</p>

<p align="center">
  <a href="https://github.com/AYM404/DistroBridge/actions/workflows/distrobridge-tests.yml"><img src="https://github.com/AYM404/DistroBridge/actions/workflows/distrobridge-tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/browser-offline-087965" alt="Offline browser app">
  <img src="https://img.shields.io/badge/CLI-Python%203.10%2B-306998" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/license-MIT%20or%20Apache--2.0-364859" alt="MIT or Apache 2.0">
  <a href="https://origintech.live/products/distrobridge" target="_blank" rel="noopener noreferrer"><img src="docs/origin-tech.svg" alt="DistroBridge — featured on Origin Tech" width="200" height="44"></a>
  <a href="https://opensourcealternative.dev/"><img src="https://opensourcealternative.dev/badges/listed.svg" alt="Open Source Alternative submission"></a>&nbsp;(approval pending)
</p>
<p align="center"><a href="https://aym404.github.io/DistroBridge/">Open translator</a> · <a href="https://aym404.github.io/DistroBridge/inventory/"><strong>Open System Inventory</strong></a> · <a href="https://github.com/AYM404/DistroBridge/releases/latest/download/DistroBridge.zip">Download ZIP</a> · <a href="docs/USAGE.md">Docs</a> · <a href="CHANGELOG.md">Changelog</a></p>

[![DistroBridge in dark mode importing a Debian inventory, selecting three apps available on Arch Linux and exporting a portable profile](assets/inventory-demo.gif)](https://aym404.github.io/DistroBridge/inventory/)

## System Inventory

Check which packages have a match on your next Linux distribution. The scanner reads local package records without sudo. Your browser processes the file locally.

1. [Download DistroBridge.zip](https://github.com/AYM404/DistroBridge/releases/latest/download/DistroBridge.zip) and extract it.
2. From the extracted folder on Linux, run the command below with Python 3.10 or newer.
3. [Open System Inventory](https://aym404.github.io/DistroBridge/inventory/), choose **Open inventory** and select `inventory.json`.
4. Pick a destination, review the matches and choose **Export profile** to save the apps you want.

```sh
python3 dist/distrobridge.pyz scan --export inventory.json
```

**Try it without scanning.** Download the [five-package example](examples/inventory.json) using GitHub’s **Download raw file** button. Select Arch Linux to see why three of five entries can move. A catalog match means DistroBridge recognizes the package. A destination match means it can preview an install there.

[View a still image](screens/inventory.png) · [Scanner options and privacy](docs/USAGE.md#system-inventory) · [Verification report](docs/INVENTORY.md)

## Package translator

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

### Translate a command

Open the [live translator](https://aym404.github.io/DistroBridge/) or double-click `DistroBridge.html` in the extracted ZIP. Paste a package command, choose your destination and review the preview.

### Which one do I use?

| Goal | Start here |
| --- | --- |
| Translate one command | [Open the demo](https://aym404.github.io/DistroBridge/) |
| Review installed software | [Open System Inventory](https://aym404.github.io/DistroBridge/inventory/) |
| Compare packages without internet access | Open the downloaded HTML |
| Move an installed app list to another Linux machine | [Use the CLI](docs/USAGE.md) |

### For power users

From the extracted release directory, preview a preset with Python 3.10 or later.

```sh
python3 dist/distrobridge.pyz restore terminal --target arch
```

To install the CLI with pipx, run `pipx install .` from the source directory.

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
