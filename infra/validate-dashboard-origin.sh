#!/usr/bin/env bash
# Validate an optional HTTPS origin used by the static dashboard.
# Empty is allowed until the static website has been configured.
set -euo pipefail
origin="${1:-}"
[[ -z "$origin" ]] && exit 0
# Accept a DNS hostname only: no wildcard, credentials, port, path, query or fragment.
if [[ ! "$origin" =~ ^https://([A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$ ]]; then
  echo "Invalid dashboard origin: expected https:// followed by a DNS hostname only." >&2
  exit 2
fi
