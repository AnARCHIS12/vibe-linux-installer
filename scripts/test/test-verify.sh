#!/usr/bin/env bash
# Signature verifier regression test. Usage: test-verify.sh <official vibe-X.Y.Z-setup.exe>
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly ROOT EXE="$1"
work="$(mktemp -d)"
trap 'rm -rf -- "${work}"' EXIT
verify() {
  uv run --quiet --no-project --python 3.12 --with asn1crypto==1.5.1 --with cryptography==46.0.3 \
    python -I "${ROOT}/scripts/lib/verify_authenticode.py" \
    --root "${ROOT}/assets/trust/microsoft-identity-verification-root-2020.crt" \
    --organization "${2:-Mistral AI SAS}" "$1" >/dev/null 2>&1
}
expect() { if [[ "$1" == "$2" ]]; then printf '✓ %s\n' "$3"; else printf '✕ %s\n' "$3"; exit 1; fi; }
verify "${EXE}" && r=0 || r=1; expect "${r}" 0 "genuine installer accepted"
cp "${EXE}" "${work}/t.exe"
printf 'X' | dd of="${work}/t.exe" bs=1 seek=5000000 conv=notrunc status=none
verify "${work}/t.exe" && r=0 || r=1; expect "${r}" 1 "tampered installer rejected"
verify "${EXE}" "Someone Else" && r=0 || r=1; expect "${r}" 1 "wrong publisher rejected"
verify "${ROOT}/LICENSE" && r=0 || r=1; expect "${r}" 1 "non-PE file rejected"
