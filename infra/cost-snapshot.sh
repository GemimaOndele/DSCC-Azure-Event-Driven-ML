#!/usr/bin/env bash
# R4 — relevé de coûts E10 en LECTURE SEULE pour le groupe rg-projet-g2cc.
#
#   DSCC_SUBSCRIPTION=<id> bash infra/cost-snapshot.sh 2026-12-01 2026-12-07
#
# Produit, pour la période [début, fin] (dates UTC incluses) :
#   1. coût réel (ActualCost) par service, API Cost Management (POST /query, lecture seule) ;
#   2. coût réel par jour (pour repérer un pic) ;
#   3. budgets du groupe (montant, consommation remontée, seuils de notification) ;
#   4. plafond journalier de dscc-logs et Free Tier Cosmos (garde-fous).
# Aucune ressource n'est créée ni modifiée. Les données de coût arrivent avec
# 8 à 24 h de retard (parfois 72 h) : un relevé récent est PROVISOIRE.
set -euo pipefail
: "${DSCC_SUBSCRIPTION:?Selected subscription required}"
START="${1:?Start date YYYY-MM-DD required}"
END="${2:?End date YYYY-MM-DD required}"
[[ "$START" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ && "$END" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || {
  echo "Dates must be YYYY-MM-DD" >&2; exit 2;
}
RG="${DSCC_RG:-rg-projet-g2cc}"
LAW="${DSCC_LOG_WORKSPACE:-dscc-logs}"
COSMOS="${DSCC_COSMOS:-dscc-g2cc-20261126}"
SCOPE="/subscriptions/$DSCC_SUBSCRIPTION/resourceGroups/$RG"
# 2025-03-01 + agrégat PreTaxCost : combinaison vérifiée sur rg-projet-g2cc le 01/12.
API_VERSION="${DSCC_COST_API_VERSION:-2025-03-01}"

[[ "$(az account show --query id -o tsv)" == "$DSCC_SUBSCRIPTION" ]] || {
  echo "Wrong subscription; nothing read." >&2; exit 2;
}

cost_query() {  # $1 = granularity (None|Daily), $2 = grouping JSON
  local body
  body=$(printf '{"type":"ActualCost","timeframe":"Custom","timePeriod":{"from":"%sT00:00:00Z","to":"%sT23:59:59Z"},"dataset":{"granularity":"%s","aggregation":{"totalCost":{"name":"PreTaxCost","function":"Sum"}},"grouping":%s}}' \
    "$START" "$END" "$1" "$2")
  local out
  # An API error (401/403, bad version...) stops the snapshot: it is NOT "no cost".
  if ! out=$(az rest --method post \
      --url "https://management.azure.com$SCOPE/providers/Microsoft.CostManagement/query?api-version=$API_VERSION" \
      --body "$body" -o json); then
    echo "ERREUR Cost Management (api-version $API_VERSION) : relevé interrompu, ce n'est pas un coût nul." >&2
    exit 1
  fi
  printf '%s' "$out"
}
print_rows() {
  python3 -c '
import json, sys
try:
    props = json.load(sys.stdin)["properties"]
    props["columns"], props["rows"]
except (ValueError, KeyError, TypeError):
    sys.exit("ERREUR : réponse Cost Management inattendue, relevé non exploitable.")
cols = [c["name"] for c in props["columns"]]
print("\t".join(cols))
for row in props["rows"]:
    print("\t".join(str(v) for v in row))
if not props["rows"]:
    print("AUCUNE DONNÉE (réponse valide, 0 ligne) : pas encore de coût imputé sur la période")'
}

echo "=== Relevé E10 — groupe $RG — période $START → $END — lu le $(date -u +%Y-%m-%dT%H:%M:%SZ) UTC"
echo "--- 1. Coût réel par service"
by_service="$(cost_query None '[{"type":"Dimension","name":"ServiceName"}]')"
print_rows <<<"$by_service"
echo "--- 2. Coût réel par jour"
by_day="$(cost_query Daily '[]')"
print_rows <<<"$by_day"
echo "--- 3. Budgets du groupe"
az rest --method get \
  --url "https://management.azure.com$SCOPE/providers/Microsoft.Consumption/budgets?api-version=2023-05-01" \
  --query "value[].{nom:name, montant:properties.amount, periode:properties.timeGrain, consomme:properties.currentSpend.amount, devise:properties.currentSpend.unit}" \
  -o table
echo "--- 4. Garde-fous"
az monitor log-analytics workspace show -g "$RG" -n "$LAW" \
  --query "{espace:name, plafond_go_jour:workspaceCapping.dailyQuotaGb, retention_jours:retentionInDays}" -o table
az cosmosdb show -g "$RG" -n "$COSMOS" --query "{cosmos:name, freeTier:enableFreeTier}" -o table
echo "Rappel : noter la devise affichée et marquer ce relevé PROVISOIRE s'il date de moins de 72 h."
