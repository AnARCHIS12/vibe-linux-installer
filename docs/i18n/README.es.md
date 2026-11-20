# vibe-linux-installer

<p align="center"><img src="../assets/logo.svg" alt="vibe-linux-installer" width="112"></p>

Ejecuta la aplicación de escritorio oficial Mistral Vibe de forma nativa en Linux, sin Wine.
Un solo comando reconstruye la aplicación en local a partir del instalador oficial firmado para Windows.

<p align="center">
  <img src="../assets/badges/status.svg" alt="estado: beta">
  <img src="../assets/badges/version.svg" alt="versión 0.1.0">
  <img src="../assets/badges/license.svg" alt="licencia GPL-3.0+">
  <img src="../assets/badges/platform.svg" alt="plataforma Linux x86_64">
</p>

[Esperanto](../../README.md) · [Français](README.fr.md) · [English](README.en.md) · **Español**

> Proyecto no oficial, sin relación con Mistral AI. Este repositorio no contiene ningún archivo de Mistral: la aplicación se extrae en tu ordenador a partir del instalador que tú mismo o tú misma descargaste.

## Inicio rápido

1. Descarga el instalador oficial `vibe-X.Y.Z-setup.exe` desde el sitio web de Mistral.
2. Ejecuta:

```bash
git clone https://codeberg.org/ASR2026/vibe-linux-installer.git && cd vibe-linux-installer && ./scripts/install.sh install ~/Descargas/vibe-1.3.0-setup.exe
```

Nada que compilar, no se pide contraseña de administración.

## Qué hace el instalador

| Paso | Detalle |
|---|---|
| Verificación de la firma | Firma Authenticode verificada sin conexión: huella del archivo, firma CMS, cadena hasta la raíz de Microsoft y editor «Mistral AI SAS». Cualquier otro archivo se rechaza. |
| Extracción | La aplicación oficial (`app.asar`) se extrae de tu instalador. |
| Módulos libres | `node-pty`, `native-keymap`, `koffi` y `X11KeyServer`, precompilados para Linux (MIT). |
| Electron | Versión oficial para Linux, descargada de GitHub y verificada con SHA-256. |
| Servidor | Paquete oficial `mistral-vibe` (Apache-2.0) de PyPI, en un entorno Python propio. |
| Escritorio | Lanzador `~/.local/bin/vibe`, entrada de menú, icono y enlaces `lechat://` para el inicio de sesión. |

## Actualización y desinstalación

```bash
./scripts/install.sh update ~/Descargas/vibe-X.Y.Z-setup.exe
```

```bash
./scripts/install.sh uninstall
```

```bash
./scripts/install.sh status
```

`uninstall --purge` también borra tus datos en `~/.config/le-chat-desktop`.

## Herramientas necesarias

| Distribución | Comando |
|---|---|
| Fedora | `sudo dnf install 7zip unzip icoutils uv` |
| Debian, Ubuntu | `sudo apt install 7zip unzip icoutils` y [uv](https://docs.astral.sh/uv/) |
| Arch | `sudo pacman -S 7zip unzip icoutils uv` |

`icoutils` es opcional: solo sirve para extraer el icono.

## Compatibilidad

| Entorno | Estado |
|---|---|
| Fedora 45, x86_64, Wayland (COSMIC) | probado |
| Otras distribuciones x86_64 con glibc | previsto, no probado |
| ARM64 | no compatible |
| Atajos de teclado globales (dictado) | solo con X11 |

## Configuración

| Variable | Por defecto | Función |
|---|---|---|
| `VIBE_PREFIX` | `~/.local/opt/vibe` | Carpeta de instalación |

## Estructura

```
scripts/install.sh               instalador (install, update, uninstall, status)
scripts/build-natives.sh         recompila los módulos para otra versión de Electron
scripts/lib/verify_authenticode.py  verificación de la firma
scripts/lib/asar_extract.py      extracción de app.asar sin Node.js
assets/natives/                  módulos libres precompilados
assets/trust/                    certificado raíz de Microsoft (público)
assets/i18n/                     mensajes en 4 idiomas
templates/                       lanzador, entrada de menú y envoltorio del servidor
```

## Contribuir

Los reportes y mejoras son bienvenidos a través del repositorio. Antes de contribuir: `shellcheck`, `ruff` y `mypy --strict`.

## Licencia

Los scripts de este repositorio están bajo [GPL-3.0-or-later](../../LICENSE). La aplicación Vibe y su logotipo pertenecen a Mistral AI y no se redistribuyen aquí.
