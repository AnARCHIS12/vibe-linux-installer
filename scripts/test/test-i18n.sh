#!/usr/bin/env bash
# Checks that the 4 message files share exactly the same keys, with no empty value.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly ROOT
reference="$(cut -d= -f1 "${ROOT}/assets/i18n/eo.txt" | sort)"
status=0
for lang in eo fr en es; do
  file="${ROOT}/assets/i18n/${lang}.txt"
  if [[ "$(cut -d= -f1 "${file}" | sort)" != "${reference}" ]]; then
    printf '✕ %s: keys differ from eo\n' "${lang}"; status=1
  fi
  if grep -qE '^[^=]+=\s*$' "${file}"; then
    printf '✕ %s: empty value\n' "${lang}"; status=1
  fi
done
[[ "${status}" -eq 0 ]] && printf '✓ i18n parity: %s keys in 4 languages\n' "$(wc -l <<< "${reference}")"
exit "${status}"
