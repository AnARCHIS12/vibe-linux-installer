# vibe-linux-installer

<p align="center"><img src="../assets/logo.svg" alt="vibe-linux-installer" width="112"></p>

Faites tourner l'application de bureau officielle Mistral Vibe nativement sous Linux, sans Wine.
Une seule commande reconstruit l'application en local à partir de l'installateur Windows officiel signé.

<p align="center">
  <img src="../assets/badges/status.svg" alt="statut : bêta">
  <img src="../assets/badges/version.svg" alt="version 0.1.0">
  <img src="../assets/badges/license.svg" alt="licence GPL-3.0+">
  <img src="../assets/badges/platform.svg" alt="plateforme Linux x86_64">
</p>

[Esperanto](../../README.md) · **Français** · [English](README.en.md) · [Español](README.es.md)

> Projet non officiel, sans lien avec Mistral AI. Ce dépôt ne contient aucun fichier de Mistral : l'application est extraite sur votre ordinateur depuis l'installateur que vous avez téléchargé vous-même.

## Démarrage rapide

1. Téléchargez l'installateur officiel `vibe-X.Y.Z-setup.exe` sur le site de Mistral.
2. Lancez :

```bash
git clone https://codeberg.org/ASR2026/vibe-linux-installer.git && cd vibe-linux-installer && ./scripts/install.sh install ~/Téléchargements/vibe-1.3.0-setup.exe
```

Rien à compiler, aucun mot de passe administrateur demandé.

## Ce que fait l'installateur

| Étape | Détail |
|---|---|
| Vérification de la signature | Signature Authenticode vérifiée hors ligne : empreinte du fichier, signature CMS, chaîne jusqu'à la racine Microsoft et éditeur « Mistral AI SAS ». Tout autre fichier est refusé. |
| Extraction | L'application officielle (`app.asar`) est extraite de votre installateur. |
| Modules libres | `node-pty`, `native-keymap`, `koffi` et `X11KeyServer`, précompilés pour Linux (MIT). |
| Electron | Version officielle pour Linux, téléchargée depuis GitHub et vérifiée par SHA-256. |
| Serveur | Paquet officiel `mistral-vibe` (Apache-2.0) depuis PyPI, dans un environnement Python dédié. |
| Bureau | Lanceur `~/.local/bin/vibe`, entrée de menu, icône et liens `lechat://` pour la connexion. |

## Mise à jour et désinstallation

```bash
./scripts/install.sh update ~/Téléchargements/vibe-X.Y.Z-setup.exe
```

```bash
./scripts/install.sh uninstall
```

```bash
./scripts/install.sh status
```

`uninstall --purge` supprime aussi vos données dans `~/.config/le-chat-desktop`.

## Outils requis

| Distribution | Commande |
|---|---|
| Fedora | `sudo dnf install 7zip unzip icoutils uv` |
| Debian, Ubuntu | `sudo apt install 7zip unzip icoutils` et [uv](https://docs.astral.sh/uv/) |
| Arch | `sudo pacman -S 7zip unzip icoutils uv` |

`icoutils` est facultatif : il sert seulement à extraire l'icône.

## Compatibilité

| Environnement | État |
|---|---|
| Fedora 45, x86_64, Wayland (COSMIC) | testé |
| Autres distributions x86_64 avec glibc | attendu, non testé |
| ARM64 | non pris en charge |
| Raccourcis clavier globaux (dictée) | sous X11 uniquement |

## Configuration

| Variable | Par défaut | Rôle |
|---|---|---|
| `VIBE_PREFIX` | `~/.local/opt/vibe` | Dossier d'installation |

## Arborescence

```
scripts/install.sh               installateur (install, update, uninstall, status)
scripts/build-natives.sh         recompilation des modules pour une autre version d'Electron
scripts/lib/verify_authenticode.py  vérification de la signature
scripts/lib/asar_extract.py      extraction de app.asar sans Node.js
assets/natives/                  modules libres précompilés
assets/trust/                    certificat racine Microsoft (public)
assets/i18n/                     messages en 4 langues
templates/                       lanceur, entrée de menu et enveloppe du serveur
```

## Contribuer

Signalements et améliorations bienvenus via le dépôt. Avant toute contribution : `shellcheck`, `ruff` et `mypy --strict`.

## Licence

Les scripts de ce dépôt sont sous [GPL-3.0-or-later](../../LICENSE). L'application Vibe et son logo appartiennent à Mistral AI et ne sont pas redistribués ici.
