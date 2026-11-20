#!/usr/bin/env bash
# Rebuilds the free-software native modules used by Vibe for Linux x64.
# Usage: build-natives.sh <extracted app dir> <electron version> <output dir>
# Needs: node, npm, a C/C++ toolchain, make, python3, and the libxkbfile, libX11
# and libXi development headers.
set -euo pipefail

readonly APP="$1" ELECTRON="$2" OUT="$3"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly ROOT

module_version() {
  node -p "require('${APP}/node_modules/$1/package.json').version"
}

build_node_modules() {
  local build="$1"
  (cd "${build}" && npm init -y >/dev/null)
  (cd "${build}" && npm install --no-audit --no-fund --ignore-scripts \
    "node-pty@$(module_version node-pty)" \
    "native-keymap@$(module_version native-keymap)" \
    "koffi@$(module_version koffi)" \
    "keyspy@$(module_version keyspy)" \
    "@electron/rebuild@4")
  (cd "${build}" && npx --no-install electron-rebuild --version "${ELECTRON}" \
    --module-dir . --only node-pty,native-keymap --force)
}

build_key_server() {
  local build="$1"
  g++ -O2 -Wall -o "${build}/X11KeyServer" \
    "${build}/node_modules/keyspy/native/X11KeyServer/main.cpp" -lX11 -lXi
}

collect() {
  local build="$1" mods="$1/node_modules"
  mkdir -p "${OUT}/@koromix" "${OUT}/keyspy-build"
  cp -a "${mods}/node-pty" "${mods}/native-keymap" "${OUT}/"
  cp -a "${mods}/@koromix/koffi-linux-x64" "${OUT}/@koromix/"
  install -m 0755 "${build}/X11KeyServer" "${OUT}/keyspy-build/X11KeyServer"
  cp "${mods}/keyspy/LICENSE" "${OUT}/keyspy-build/LICENSE"
  rm -rf "${OUT}/node-pty/prebuilds" "${OUT}/node-pty/deps" "${OUT}/node-pty/src" \
    "${OUT}/node-pty/scripts" "${OUT}/node-pty/third_party" \
    "${OUT}/node-pty/build/Release/obj.target" "${OUT}/node-pty/build/Release/.deps" \
    "${OUT}/native-keymap/build/Release/obj.target" "${OUT}/native-keymap/build/Release/.deps" \
    "${OUT}/native-keymap/deps" "${OUT}/native-keymap/src"
  # Build intermediates embed local paths: keep only the compiled .node files.
  local mod
  for mod in node-pty native-keymap; do
    find "${OUT}/${mod}/build" -mindepth 1 -maxdepth 1 ! -name Release -exec rm -rf {} +
    find "${OUT}/${mod}/build/Release" -mindepth 1 ! -name '*.node' -exec rm -rf {} +
  done
  find "${OUT}" -name '*.mk' -delete
}

main() {
  local build
  build="$(mktemp -d)"
  trap 'rm -rf -- "${build}"' EXIT
  build_node_modules "${build}"
  build_key_server "${build}"
  rm -rf -- "${OUT}"
  collect "${build}"
  printf '✓ natives for Electron %s built in %s (%s)\n' "${ELECTRON}" "${OUT}" "${ROOT##*/}"
}

main "$@"
