#!/usr/bin/env bash
# Lightweight HTTP smoke against a deployed EduCore apex.
# Usage: bash deploy/smoke_check.sh https://myeducoreapp.com
set -euo pipefail

BASE="${1:-http://127.0.0.1}"
BASE="${BASE%/}"
fail=0

check() {
  local path="$1"
  local expect="${2:-200}"
  local code
  code=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 20 "$BASE$path" || echo "000")
  if [ "$code" = "$expect" ] || { [ "$expect" = "2xx" ] && [[ "$code" =~ ^2 ]]; } || { [ "$expect" = "any" ] && [ "$code" != "000" ]; }; then
    echo "OK  $code  $path"
  else
    echo "FAIL $code  $path (expected $expect)"
    fail=1
  fi
}

echo "Smoke → $BASE"
check "/" "any"
check "/api/health/" "200"
check "/api/auth/login/" "any"
check "/admin/login/" "any"
check "/static/" "any"
check "/manifest.webmanifest" "any"

if [ "$fail" -ne 0 ]; then
  echo "Smoke failed."
  exit 1
fi
echo "Smoke passed (HTTP reachability)."
