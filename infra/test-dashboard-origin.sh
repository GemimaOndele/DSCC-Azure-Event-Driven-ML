#!/usr/bin/env bash
# Offline tests for dashboard origin validation.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
validator="$ROOT/validate-dashboard-origin.sh"
bash "$validator" ""
bash "$validator" "https://example.web.core.windows.net"
bash "$validator" "https://dashboard.example.org"
for origin in \
  "http://dashboard.example.org" \
  "https://*" \
  "https://dashboard.example.org/" \
  "https://dashboard.example.org/path" \
  "https://dashboard.example.org?x=1" \
  "https://user:pass@dashboard.example.org" \
  "https://dashboard.example.org:8443" \
  "https://-bad.example.org" \
  "https://bad..example.org"; do
  if bash "$validator" "$origin" >/dev/null 2>&1; then
    echo "Unsafe origin accepted: $origin" >&2
    exit 1
  fi
done
echo "Dashboard origin validation: 12 cases passed."
