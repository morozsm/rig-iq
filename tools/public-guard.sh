#!/usr/bin/env bash
# public-guard.sh: refuse content that must not be published in the public rig-iq repository.
# Usage: tools/public-guard.sh            check staged files (pre-commit)
#        tools/public-guard.sh --all      check every tracked file (CI)
#        tools/public-guard.sh --range A..B  check files changed in a commit range (CI on push/PR)
set -euo pipefail
mode=staged; range=""
case "${1:-}" in --all) mode=all;; --range) mode=range; range="$2";; esac
case $mode in
  staged) files=$(git diff --cached --name-only --diff-filter=ACMR);;
  all)    files=$(git ls-files);;
  range)  files=$(git diff --name-only --diff-filter=ACMR "$range");;
esac
bad=0
# 1. forbidden paths
path_re='(^|/)(business|biz|confidential|private)/|^docs/reference/|^docs/order/|(^|/)\.env|\.(key|pem|p12|pfx)$|(^|/)(id_rsa|id_ed25519)'
pdf_ok='^kicad/[^/]+/output/[^/]+\.pdf$|^docs/reports/[^/]+\.pdf$'
while IFS= read -r f; do
  [ -z "$f" ] && continue
  if echo "$f" | grep -Eiq "$path_re"; then echo "public-guard: forbidden path: $f"; bad=1; fi
  if echo "$f" | grep -Eiq '\.pdf$' && ! echo "$f" | grep -Eq "$pdf_ok"; then
    echo "public-guard: third-party PDF not allowed (only our own kicad/*/output/*.pdf): $f"; bad=1; fi
done <<< "$files"
# 2. forbidden words in text files
word_re='gross margin|net margin|unit economics|cash ?flow|price ladder|retail price|suggested retail|sales forecast|маржа|маржин|себестоимость единицы|BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9-]{20,}|AKIA[0-9A-Z]{16}|xox[bp]-[A-Za-z0-9-]{10,}'
while IFS= read -r f; do
  [ -z "$f" ] || [ ! -f "$f" ] && continue
  [ "$f" = "tools/public-guard.sh" ] || [ "$f" = "AGENTS.md" ] && continue
  case "$f" in *.kicad_pcb|*.kicad_sch|*.step|*.stl|*.png|*.jpg|*.zip|*.pdf|*.gbr|*.drl) continue;; esac
  if [ "$mode" = staged ]; then hits=$(git show ":$f" 2>/dev/null | grep -EIin "$word_re" || true)
  else hits=$(grep -EIin "$word_re" "$f" || true); fi
  if [ "$mode" = staged ]; then hits2=$(git show ":$f" 2>/dev/null | grep -EIn 'CONFIDENTIAL|NOT FOR PUBLICATION|INTERNAL ONLY' || true)
  else hits2=$(grep -EIn 'CONFIDENTIAL|NOT FOR PUBLICATION|INTERNAL ONLY' "$f" || true); fi
  hits="$hits$hits2"
  if [ -n "$hits" ]; then echo "public-guard: forbidden content in $f:"; echo "$hits" | head -5 | cut -c1-160; bad=1; fi
done <<< "$files"
if [ $bad -ne 0 ]; then
  echo "public-guard: FAILED. Move this content to the private repo rig-iq-biz (see AGENTS.md section 2)."
  exit 1
fi
echo "public-guard: OK"
