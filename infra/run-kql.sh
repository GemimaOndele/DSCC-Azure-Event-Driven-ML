#!/usr/bin/env bash
# R4 — exécute en LECTURE SEULE les requêtes KQL versionnées sur l'espace dscc-logs.
#
#   DSCC_SUBSCRIPTION=<id> bash infra/run-kql.sh                 # toutes les requêtes
#   DSCC_SUBSCRIPTION=<id> bash infra/run-kql.sh q5b q2          # sélection par préfixe
#
# Seules commandes Azure utilisées : account show, log-analytics workspace show,
# log-analytics query. Aucune création, aucune modification, aucun trafic applicatif.
# Pré-requis : az extension add -n log-analytics (déjà installée côté opérateur le 01/12).
set -euo pipefail
: "${DSCC_SUBSCRIPTION:?Selected subscription required}"
RG="${DSCC_RG:-rg-projet-g2cc}"
LAW="${DSCC_LOG_WORKSPACE:-dscc-logs}"
TIMESPAN="${DSCC_KQL_TIMESPAN:-P7D}"
DIR="$(dirname "$0")/../docs/observability/kql/log-analytics"

[[ "$(az account show --query id -o tsv)" == "$DSCC_SUBSCRIPTION" ]] || {
  echo "Wrong subscription; no query run." >&2; exit 2;
}
WID="$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)"
[[ -n "$WID" ]] || { echo "Workspace $LAW not found." >&2; exit 2; }

shopt -s nullglob
files=()
if (( $# )); then
  for prefix in "$@"; do files+=("$DIR/$prefix"*.kql); done
else
  files=("$DIR"/q*.kql)
fi
(( ${#files[@]} )) || { echo "No query file matched." >&2; exit 2; }

failed=()
for file in "${files[@]}"; do
  query="$(grep -v '^[[:space:]]*//' "$file" | sed '/^[[:space:]]*$/d')"
  echo "=== $(basename "$file") — $(date -u +%Y-%m-%dT%H:%M:%SZ) UTC, timespan $TIMESPAN"
  if ! az monitor log-analytics query -w "$WID" --analytics-query "$query" \
        --timespan "$TIMESPAN" -o table; then
    echo "ÉCHEC : $(basename "$file") (table absente tant qu'aucune donnée n'a été ingérée ?)" >&2
    failed+=("$(basename "$file")")
  fi
done
# Keep running the other queries, but never report success if one failed:
# an empty or failed run must not be read as evidence for E09.
if (( ${#failed[@]} )); then
  echo "${#failed[@]}/${#files[@]} requête(s) en échec : ${failed[*]}" >&2
  exit 1
fi
echo "${#files[@]}/${#files[@]} requête(s) exécutée(s) sans erreur."
