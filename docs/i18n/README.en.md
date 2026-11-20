# vibe-linux-installer

<p align="center"><img src="../assets/logo.svg" alt="vibe-linux-installer" width="112"></p>

Run the official Mistral Vibe desktop application natively on Linux, without Wine.
One command rebuilds the application locally from the official signed Windows installer.

<p align="center">
  <img src="../assets/badges/status.svg" alt="status: beta">
  <img src="../assets/badges/version.svg" alt="version 0.1.0">
  <img src="../assets/badges/license.svg" alt="license GPL-3.0+">
  <img src="../assets/badges/platform.svg" alt="platform Linux x86_64">
</p>

[Esperanto](../../README.md) · [Français](README.fr.md) · **English** · [Español](README.es.md)

> Unofficial project, not affiliated with Mistral AI. This repository contains no Mistral files: the application is extracted on your computer from the installer you downloaded yourself.

## Quickstart

1. Download the official `vibe-X.Y.Z-setup.exe` installer from the Mistral website.
2. Run:

```bash
git clone https://codeberg.org/ASR2026/vibe-linux-installer.git && cd vibe-linux-installer && ./scripts/install.sh install ~/Downloads/vibe-1.3.0-setup.exe
```

Nothing to compile, no administrator password requested.

## What the installer does

| Step | Detail |
|---|---|
| Signature check | Authenticode signature verified offline: file digest, CMS signature, chain up to the Microsoft root and publisher "Mistral AI SAS". Any other file is rejected. |
| Extraction | The official application (`app.asar`) is extracted from your installer. |
| Free-software modules | `node-pty`, `native-keymap`, `koffi` and `X11KeyServer`, prebuilt for Linux (MIT). |
| Electron | Official Linux build, downloaded from GitHub and verified with SHA-256. |
| Server | Official `mistral-vibe` package (Apache-2.0) from PyPI, in a dedicated Python environment. |
| Desktop | `~/.local/bin/vibe` launcher, menu entry, icon and `lechat://` links for sign-in. |

## Update and uninstall

```bash
./scripts/install.sh update ~/Downloads/vibe-X.Y.Z-setup.exe
```

```bash
./scripts/install.sh uninstall
```

```bash
./scripts/install.sh status
```

`uninstall --purge` also removes your data in `~/.config/le-chat-desktop`.

## Required tools

| Distribution | Command |
|---|---|
| Fedora | `sudo dnf install 7zip unzip icoutils uv` |
| Debian, Ubuntu | `sudo apt install 7zip unzip icoutils` and [uv](https://docs.astral.sh/uv/) |
| Arch | `sudo pacman -S 7zip unzip icoutils uv` |

`icoutils` is optional: it is only used to extract the icon.

## Compatibility

| Environment | Status |
|---|---|
| Fedora 45, x86_64, Wayland (COSMIC) | tested |
| Other x86_64 distributions with glibc | expected, not tested |
| ARM64 | not supported |
| Global keyboard shortcuts (dictation) | X11 only |

## Configuration

| Variable | Default | Role |
|---|---|---|
| `VIBE_PREFIX` | `~/.local/opt/vibe` | Installation directory |

## Layout

```
scripts/install.sh               installer (install, update, uninstall, status)
scripts/build-natives.sh         rebuilds the modules for another Electron version
scripts/lib/verify_authenticode.py  signature verification
scripts/lib/asar_extract.py      app.asar extraction without Node.js
assets/natives/                  prebuilt free-software modules
assets/trust/                    Microsoft root certificate (public)
assets/i18n/                     messages in 4 languages
templates/                       launcher, menu entry and server wrapper
```

## Contributing

Issues and improvements are welcome through the repository. Before contributing: `shellcheck`, `ruff` and `mypy --strict`.

## License

The scripts in this repository are under [GPL-3.0-or-later](../../LICENSE). The Vibe application and its logo belong to Mistral AI and are not redistributed here.
