#!/usr/bin/env bash
# vibe-linux-installer: runs the official Mistral Vibe desktop application natively
# on Linux, rebuilt locally from the official signed Windows installer.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly ROOT
readonly PREFIX="${VIBE_PREFIX:-${HOME}/.local/opt/vibe}"
readonly BIN_DIR="${HOME}/.local/bin"
readonly APPS_DIR="${HOME}/.local/share/applications"
readonly ICONS_DIR="${HOME}/.local/share/icons/hicolor"
readonly USER_DATA="${HOME}/.config/le-chat-desktop"
readonly PUBLISHER="Mistral AI SAS"
readonly PY_VERSION="3.12"
readonly VERIFY_DEPS=(--with asn1crypto==1.5.1 --with cryptography==46.0.3)
readonly ICON_SIZES=(16 24 32 48 64 72 96 128 256)
WORK=""

# ── Messages (eo, fr, en, es) ────────────────────────────────────────────────
declare -A MSG=()
load_messages() {
  local lang="${LC_ALL:-${LC_MESSAGES:-${LANG:-eo}}}"
  lang="${lang%%_*}"; lang="${lang%%.*}"
  [[ -f "${ROOT}/assets/i18n/${lang}.txt" ]] || lang="eo"
  local key value
  while IFS='=' read -r key value; do
    [[ -n "${key}" ]] && MSG["${key}"]="${value}"
  done < "${ROOT}/assets/i18n/${lang}.txt"
}
t() { printf '%s' "${MSG[$1]:-$1}"; }
step() { printf '\033[36m›\033[0m %s\n' "$(t "$1")${2:+ $2}"; }
ok() { printf '\033[32m✓\033[0m %s\n' "$(t "$1")${2:+ $2}"; }
die() { printf '\033[31m✕\033[0m %s\n' "$(t "$1")${2:+ $2}" >&2; exit 1; }

cleanup() {
  local code=$?
  [[ -n "${WORK}" && -d "${WORK}" ]] && rm -rf -- "${WORK}"
  [[ -d "${PREFIX}.new" ]] && rm -rf -- "${PREFIX}.new"
  exit "${code}"
}

require() {
  local tool
  for tool in "$@"; do
    command -v "${tool}" >/dev/null 2>&1 || { t missing_dep_hint; echo; die missing_dep "${tool}"; }
  done
}

guard_prefix() {
  case "${PREFIX}" in
    "" | "/" | "${HOME}" | "${HOME}/") die unknown_command "VIBE_PREFIX=${PREFIX}" ;;
  esac
}

py() { uv run --quiet --no-project --python "${PY_VERSION}" "$@"; }

# ── Installation steps ───────────────────────────────────────────────────────
verify_installer() {
  step verifying
  local out
  out="$(py "${VERIFY_DEPS[@]}" python -I "${ROOT}/scripts/lib/verify_authenticode.py" \
    --root "${ROOT}/assets/trust/microsoft-identity-verification-root-2020.crt" \
    --organization "${PUBLISHER}" "$1")" || die verify_fail
  ok verified "${out#OK: }"
}

extract_app() {
  step extracting
  # shellcheck disable=SC2016  # literal NSIS directory name, not a variable
  7z x -y -o"${WORK}/nsis" "$1" '$PLUGINSDIR/app-64.7z' >/dev/null
  7z x -y -o"${WORK}/win" "${WORK}/nsis/\$PLUGINSDIR/app-64.7z" >/dev/null
  py python -I "${ROOT}/scripts/lib/asar_extract.py" \
    "${WORK}/win/resources/app.asar" "${WORK}/app"
}

electron_version() {
  grep -aoE 'Electron/[0-9]+\.[0-9]+\.[0-9]+' "${WORK}/win/Vibe.exe" | head -n 1 | cut -d/ -f2
}

server_version() {
  local info
  info="$(find "${WORK}/win/resources/bin/vibe-app-server/_internal" -maxdepth 1 \
    -name 'mistral_vibe-*.dist-info' -print -quit)"
  [[ -n "${info}" ]] || die file_missing "mistral_vibe-*.dist-info"
  basename "${info}" .dist-info | cut -d- -f2
}

install_natives() {
  local version="$1" natives="${ROOT}/assets/natives/electron-$1-linux-x64"
  if [[ ! -d "${natives}" ]]; then
    step natives_build "${version}"
    "${ROOT}/scripts/build-natives.sh" "${WORK}/app" "${version}" "${WORK}/natives"
    natives="${WORK}/natives"
  else
    step natives_prebuilt "(${version})"
  fi
  local mods="${WORK}/app/node_modules"
  rm -rf -- "${mods}/node-pty" "${mods}/native-keymap"
  cp -a "${natives}/node-pty" "${natives}/native-keymap" "${mods}/"
  mkdir -p "${mods}/@koromix" "${mods}/keyspy/build"
  cp -a "${natives}/@koromix/koffi-linux-x64" "${mods}/@koromix/"
  install -m 0755 "${natives}/keyspy-build/X11KeyServer" "${mods}/keyspy/build/X11KeyServer"
}

fetch_electron() {
  local version="$1" base="https://github.com/electron/electron/releases/download/v$1"
  local zip="electron-v${version}-linux-x64.zip"
  step downloading_electron "${version}"
  curl -fsSL --proto '=https' -o "${WORK}/${zip}" "${base}/${zip}"
  curl -fsSL --proto '=https' -o "${WORK}/SHASUMS256.txt" "${base}/SHASUMS256.txt"
  local want got
  want="$(grep " \*${zip}\$" "${WORK}/SHASUMS256.txt" | cut -d' ' -f1)"
  got="$(sha256sum "${WORK}/${zip}" | cut -d' ' -f1)"
  [[ -n "${want}" && "${want}" == "${got}" ]] || die checksum_fail "${zip}"
  mkdir -p "${PREFIX}.new/electron"
  unzip -q "${WORK}/${zip}" -d "${PREFIX}.new/electron"
  mv "${PREFIX}.new/electron/electron" "${PREFIX}.new/electron/vibe"
  rm -f "${PREFIX}.new/electron/resources/default_app.asar"
}

install_server() {
  step installing_server "$1"
  uv venv --quiet --python "${PY_VERSION}" "${PREFIX}.new/server-venv"
  uv pip install --quiet --python "${PREFIX}.new/server-venv/bin/python" "mistral-vibe==$1"
}

assemble_resources() {
  step installing_files
  local res="${PREFIX}.new/electron/resources" win="${WORK}/win/resources"
  mv "${WORK}/app" "${res}/app"
  cp -a "${win}/app-update.yml" "${win}/RELEASE_NOTES.md" "${win}/plugins" "${res}/"
  cp -a "${win}"/tray* "${res}/"
  mkdir -p "${res}/bin/vibe-app-server"
  sed "s|@PREFIX@|${PREFIX}|g" "${ROOT}/templates/vibe-app-server.in" \
    > "${res}/bin/vibe-app-server/vibe-app-server"
  chmod 0755 "${res}/bin/vibe-app-server/vibe-app-server"
}

swap_prefix() {
  printf '%s\n' "$1" > "${PREFIX}.new/VERSION"
  rm -rf -- "${PREFIX}"
  mv "${PREFIX}.new" "${PREFIX}"
}

# ── Desktop integration ──────────────────────────────────────────────────────
install_icons() {
  local tmp="${WORK}/icons" size png
  mkdir -p "${tmp}"
  if command -v wrestool >/dev/null && command -v icotool >/dev/null; then
    wrestool -x -t 14 "${WORK}/win/Vibe.exe" -o "${tmp}/vibe.ico"
    icotool -x "${tmp}/vibe.ico" -o "${tmp}"
  fi
  for size in "${ICON_SIZES[@]}"; do
    png="$(find "${tmp}" -name "*_${size}x${size}x32.png" -print -quit)"
    [[ -n "${png}" ]] || continue
    mkdir -p "${ICONS_DIR}/${size}x${size}/apps"
    install -m 0644 "${png}" "${ICONS_DIR}/${size}x${size}/apps/mistral-vibe.png"
  done
}

install_desktop() {
  step desktop_integration
  mkdir -p "${BIN_DIR}" "${APPS_DIR}"
  sed "s|@PREFIX@|${PREFIX}|g" "${ROOT}/templates/vibe-launcher.in" > "${BIN_DIR}/vibe"
  chmod 0755 "${BIN_DIR}/vibe"
  sed "s|@BIN@|${BIN_DIR}/vibe|g" "${ROOT}/templates/mistral-vibe.desktop.in" \
    > "${APPS_DIR}/mistral-vibe.desktop"
  install_icons
  if command -v desktop-file-validate >/dev/null; then
    desktop-file-validate "${APPS_DIR}/mistral-vibe.desktop"
  fi
  if command -v update-desktop-database >/dev/null; then
    update-desktop-database "${APPS_DIR}"
  fi
  if command -v xdg-mime >/dev/null; then
    mkdir -p "${XDG_CONFIG_HOME:-${HOME}/.config}"
    xdg-mime default mistral-vibe.desktop x-scheme-handler/lechat
  fi
}

remove_desktop() {
  local size
  rm -f -- "${BIN_DIR}/vibe" "${APPS_DIR}/mistral-vibe.desktop"
  for size in "${ICON_SIZES[@]}"; do
    rm -f -- "${ICONS_DIR}/${size}x${size}/apps/mistral-vibe.png"
  done
  if command -v update-desktop-database >/dev/null; then
    update-desktop-database "${APPS_DIR}"
  fi
}

# ── Commands ─────────────────────────────────────────────────────────────────
cmd_install() {
  [[ $# -ge 1 ]] || die need_exe
  [[ -f "$1" ]] || die file_missing "$1"
  require curl 7z unzip uv sha256sum grep sed
  guard_prefix
  local exe electron server
  exe="$(realpath "$1")"
  WORK="$(mktemp -d)"
  verify_installer "${exe}"
  extract_app "${exe}"
  electron="$(electron_version)"
  server="$(server_version)"
  step electron_version "${electron}"
  install_natives "${electron}"
  rm -rf -- "${PREFIX}.new"
  fetch_electron "${electron}"
  install_server "${server}"
  assemble_resources
  install_desktop
  swap_prefix "$(basename "${exe}")"
  ok "done"
  printf '  %s %s\n' "$(t launch_hint)" "vibe"
}

cmd_uninstall() {
  guard_prefix
  step uninstalling
  remove_desktop
  rm -rf -- "${PREFIX}"
  if [[ "${1:-}" == "--purge" ]]; then
    rm -rf -- "${USER_DATA}"
  else
    printf '  %s %s\n' "$(t user_data_kept)" "${USER_DATA}"
  fi
  ok uninstalled
}

cmd_status() {
  if [[ -f "${PREFIX}/VERSION" ]]; then
    ok status_installed "$(cat "${PREFIX}/VERSION")"
  else
    step not_installed
  fi
}

main() {
  load_messages
  trap cleanup EXIT
  local command="${1:-}"
  [[ $# -gt 0 ]] && shift
  case "${command}" in
    install | update) cmd_install "$@" ;;
    uninstall) cmd_uninstall "$@" ;;
    status) cmd_status ;;
    "" | -h | --help) t usage; echo ;;
    *) t usage; echo; die unknown_command "${command}" ;;
  esac
}

main "$@"
