#!/usr/bin/env bash
# Renseigne l'URL de la Function App dans web/config.js (apiBaseUrl) avant publication sur $web.
# Le tableau de bord appellera alors <URL>/api/recent (fonction `recent`), pas l'API FastAPI du modèle.
#
# Usage :
#   scripts/configure-dashboard.sh https://func-<equipe>.azurewebsites.net
#   scripts/configure-dashboard.sh --from-azure <function-app> <resource-group>   # lit defaultHostName via az
#   scripts/configure-dashboard.sh --reset                                       # revient au mode simulé
set -euo pipefail

CONFIG="$(cd "$(dirname "$0")/.." && pwd)/web/config.js"

case "${1:-}" in
  --from-azure)
    [[ $# -eq 3 ]] || { echo "usage: $0 --from-azure <function-app> <resource-group>" >&2; exit 2; }
    host=$(az functionapp show -n "$2" -g "$3" --query defaultHostName -o tsv)
    url="https://${host}" ;;
  --reset) url="" ;;
  *) url="${1%/}" ;;
esac

if [[ -n "$url" && ! "$url" =~ ^https://[a-z0-9-]+\.azurewebsites\.net$ \
      && ! "$url" =~ ^http://(localhost|127\.0\.0\.1):[0-9]+$ ]]; then
  echo "URL refusée : $url (attendu https://<app>.azurewebsites.net, ou localhost pour un essai)" >&2
  exit 2
fi
grep -q '^  apiBaseUrl: ' "$CONFIG" || { echo "apiBaseUrl introuvable dans $CONFIG" >&2; exit 1; }
sed -i.bak "s|^  apiBaseUrl: .*|  apiBaseUrl: \"${url}\",|" "$CONFIG" && rm -f "$CONFIG.bak"
grep '^  apiBaseUrl: ' "$CONFIG"
