#!/usr/bin/env bash
# R4 — alerte métier E09 sur les ressources EXISTANTES uniquement.
#
# Crée UNE règle d'alerte de recherche dans les journaux :
#   nom        : dscc-api-errors-latency (DSCC_ALERT_NAME)
#   portée     : espace Log Analytics dscc-logs (table AppRequests)
#   requête    : docs/observability/kql/log-analytics/alerte-metier-api.kql (lue telle quelle)
#   fréquence  : 15 min, fenêtre 30 min, gravité 2, résolution automatique
#   notification : groupe d'actions EXISTANT dscc-admin-notifications (réutilisé, jamais créé)
#
# Ne crée ni espace, ni Application Insights, ni groupe d'actions, ni application.
# Ne touche jamais à dscc-input-activity (alerte Blob Sev4 de R3) ni aux alertes
# administratives dscc-admin-changes / dscc-admin-failures / dscc-failure-anomalies.
#
# Modes :
#   DSCC_DRY_RUN=1  lecture seule : vérifie tout et AFFICHE la commande de création.
#   sinon           exige DSCC_ALERT_APPROVAL=APPROVED-DSCC-ALERT (accord budgétaire).
set -euo pipefail

DRY_RUN="${DSCC_DRY_RUN:-0}"
if [[ "$DRY_RUN" != 1 && "${DSCC_ALERT_APPROVAL:-}" != APPROVED-DSCC-ALERT ]]; then
  echo "Missing approval for potentially billable alert; no Azure operation." >&2
  echo "Use DSCC_DRY_RUN=1 for a read-only preview." >&2
  exit 2
fi
: "${DSCC_SUBSCRIPTION:?Selected subscription required}"
RG="${DSCC_RG:-rg-projet-g2cc}"
EQ="${DSCC_PREFIX:-dscc}"
LAW="${DSCC_LOG_WORKSPACE:-$EQ-logs}"
AI="${DSCC_INSIGHTS:-$EQ-insights}"
API="${DSCC_CONTAINER_APP:-$EQ-api}"
AG="${DSCC_ACTION_GROUP:-$EQ-admin-notifications}"
ALERT="${DSCC_ALERT_NAME:-$EQ-api-errors-latency}"
QUERY_FILE="${DSCC_ALERT_QUERY_FILE:-$(dirname "$0")/../docs/observability/kql/log-analytics/alerte-metier-api.kql}"

# Never overwrite or duplicate the existing rules owned by R3 / the coordinator.
case "$ALERT" in
  "$EQ-input-activity"|"$EQ-admin-changes"|"$EQ-admin-failures"|"$EQ-failure-anomalies")
    echo "Refusing to reuse the name of an existing operational rule: $ALERT" >&2; exit 2 ;;
esac
[[ -f "$QUERY_FILE" ]] || { echo "Alert query file not found: $QUERY_FILE" >&2; exit 2; }
# Strip full-line comments; keep the query body exactly as versioned.
ALERT_QUERY="$(grep -v '^[[:space:]]*//' "$QUERY_FILE" | sed '/^[[:space:]]*$/d')"
[[ "$ALERT_QUERY" == AppRequests* ]] || { echo "Unexpected alert query (Log Analytics AppRequests expected)." >&2; exit 2; }

[[ "$(az account show --query id -o tsv)" == "$DSCC_SUBSCRIPTION" ]] || {
  echo "Wrong subscription; no alert created." >&2; exit 2;
}
# Fail closed on missing resources. Extensions must already be installed
# (az extension add -n scheduled-query ; az extension add -n containerapp).
LAW_ID="$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query id -o tsv)"
AI_WORKSPACE="$(az monitor app-insights component show -g "$RG" --app "$AI" --query workspaceResourceId -o tsv)"
[[ -n "$LAW_ID" && "${AI_WORKSPACE,,}" == "${LAW_ID,,}" ]] || {
  echo "Application Insights is not linked to the approved workspace." >&2; exit 2;
}
quota="$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query workspaceCapping.dailyQuotaGb -o tsv)"
python3 - "$quota" <<'PY'
import sys
q = float(sys.argv[1])
if not 0 < q <= 0.2:
    raise SystemExit("Unexpected workspace cap; ask R3 before proceeding.")
PY
# The alert only makes sense once the API emits telemetry (E07).
az containerapp show -g "$RG" -n "$API" --query name -o tsv >/dev/null
AG_ID="$(az monitor action-group show -g "$RG" -n "$AG" --query id -o tsv)"
[[ -n "$AG_ID" ]] || { echo "Existing action group $AG not found; none created." >&2; exit 2; }
existing="$(az monitor scheduled-query list -g "$RG" --query "[?name=='$ALERT'].name" -o tsv)"
[[ -z "$existing" ]] || {
  echo "Rule $ALERT already exists; not overwritten. Inspect it with: az monitor scheduled-query show -g $RG -n $ALERT" >&2
  exit 3
}

create=(az monitor scheduled-query create -g "$RG" -n "$ALERT" --scopes "$LAW_ID"
  --description "DSCC E09 : taux d'erreur > 20 % ou p95 > 1 s sur POST /predict* (>= 10 appels, 30 min)"
  --condition "count 'Seuil' > 0"
  --condition-query "Seuil=$ALERT_QUERY"
  --evaluation-frequency 15m --window-size 30m --severity 2
  --action-groups "$AG_ID" --auto-mitigate true
  --tags projet=dscc role=R4 scenario=E09 -o none)

if [[ "$DRY_RUN" == 1 ]]; then
  echo "DRY RUN — all checks passed, nothing created. Command that would run:"
  printf '%q ' "${create[@]}"; echo
  exit 0
fi
"${create[@]}"
az monitor scheduled-query show -g "$RG" -n "$ALERT" \
  --query "{name:name, enabled:enabled, severity:severity, frequency:evaluationFrequency, window:windowSize}" -o table
echo "Alerte métier créée : $ALERT -> $AG (portée $LAW)."
echo "Note : la création déclenche aussi l'e-mail administratif dscc-admin-changes ; ce n'est pas la preuve E09."
echo "Déclenchement volontaire séparé : infra/trigger-alert.sh, avec son approbation explicite."
