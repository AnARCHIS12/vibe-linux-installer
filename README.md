# vibe-linux-installer

<p align="center"><img src="docs/assets/logo.svg" alt="vibe-linux-installer" width="112"></p>

Funkciigu la oficialan labortablan aplikaĵon Mistral Vibe denaske en Linukso, sen Wine.
Unu komando rekonstruas la aplikaĵon loke el la oficiala subskribita Windows-instalilo.

<p align="center">
  <img src="docs/assets/badges/status.svg" alt="statuso: beta">
  <img src="docs/assets/badges/version.svg" alt="versio 0.1.0">
  <img src="docs/assets/badges/license.svg" alt="licenco GPL-3.0+">
  <img src="docs/assets/badges/platform.svg" alt="platformo Linux x86_64">
</p>

**Esperanto** · [Français](docs/i18n/README.fr.md) · [English](docs/i18n/README.en.md) · [Español](docs/i18n/README.es.md)

> Neoficiala projekto, sen ajna ligo kun Mistral AI. Ĉi tiu deponejo enhavas neniun dosieron de Mistral: la aplikaĵo estas ĉerpita sur via komputilo el la instalilo, kiun vi mem elŝutis.

## Rapida starto

1. Elŝutu la oficialan instalilon `vibe-X.Y.Z-setup.exe` de la retejo de Mistral.
2. Lanĉu:

```bash
git clone https://codeberg.org/ASR2026/vibe-linux-installer.git && cd vibe-linux-installer && ./scripts/install.sh install ~/Elŝutoj/vibe-1.3.0-setup.exe
```

Nenio estas kompilenda, kaj neniu administranta pasvorto estas petata.

## Kion faras la instalilo

| Paŝo | Detalo |
|---|---|
| Kontrolo de la subskribo | Authenticode-subskribo kontrolita senkonekte: dosiera kontrolsumo, CMS-subskribo, ĉeno ĝis la radiko de Microsoft kaj eldonanto «Mistral AI SAS». Ajna alia dosiero estas rifuzata. |
| Malpakado | La oficiala aplikaĵo (`app.asar`) estas ĉerpita el via instalilo. |
| Liberaj moduloj | `node-pty`, `native-keymap`, `koffi` kaj `X11KeyServer`, antaŭkompilitaj por Linukso (MIT). |
| Electron | Oficiala versio por Linukso, elŝutita el GitHub kaj kontrolita per SHA-256. |
| Servilo | Oficiala pakaĵo `mistral-vibe` (Apache-2.0) el PyPI, en aparta Python-medio. |
| Labortablo | Lanĉilo `~/.local/bin/vibe`, menuero, piktogramo kaj ligiloj `lechat://` por la konektiĝo. |

## Ĝisdatigo kaj malinstalado

```bash
./scripts/install.sh update ~/Elŝutoj/vibe-X.Y.Z-setup.exe
```

```bash
./scripts/install.sh uninstall
```

```bash
./scripts/install.sh status
```

`uninstall --purge` ankaŭ forigas viajn datumojn en `~/.config/le-chat-desktop`.

## Bezonataj iloj

| Distribuo | Komando |
|---|---|
| Fedora | `sudo dnf install 7zip unzip icoutils uv` |
| Debian, Ubuntu | `sudo apt install 7zip unzip icoutils` kaj [uv](https://docs.astral.sh/uv/) |
| Arch | `sudo pacman -S 7zip unzip icoutils uv` |

`icoutils` estas nedeviga: ĝi servas nur por ĉerpi la piktogramon.

## Kongrueco

| Medio | Stato |
|---|---|
| Fedora 45, x86_64, Wayland (COSMIC) | testita |
| Aliaj distribuoj x86_64 kun glibc | atendata, ne testita |
| ARM64 | ne subtenata |
| Globalaj klavkombinoj (diktado) | nur sub X11 |

## Agordo

| Variablo | Defaŭlte | Rolo |
|---|---|---|
| `VIBE_PREFIX` | `~/.local/opt/vibe` | Instala dosierujo |

## Arbo

```
scripts/install.sh               instalilo (install, update, uninstall, status)
scripts/build-natives.sh         rekompilado de la moduloj por alia versio de Electron
scripts/lib/verify_authenticode.py  kontrolo de la subskribo
scripts/lib/asar_extract.py      ĉerpado de app.asar sen Node.js
assets/natives/                  antaŭkompilitaj liberaj moduloj
assets/trust/                    radika atestilo de Microsoft (publika)
assets/i18n/                     mesaĝoj en 4 lingvoj
templates/                       lanĉilo, menuero kaj servila envolvilo
```

## Kontribui

Problemoj kaj plibonigoj estas bonvenaj per la deponejo. Antaŭ ĉiu kontribuo: `shellcheck`, `ruff` kaj `mypy --strict`.

## Licenco

La skriptoj de ĉi tiu deponejo estas sub [GPL-3.0-or-later](LICENSE). La aplikaĵo Vibe kaj ĝia logotipo apartenas al Mistral AI kaj ne estas redistribuataj ĉi tie.
