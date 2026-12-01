#!/usr/bin/env bash
# All Azure/curl calls are replaced by test doubles. No external traffic.
set -euo pipefail
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export DSCC_TEST_LOG="$tmp/calls"
export PATH="$tmp:$PATH"
cat > "$tmp/az" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
args="$*"
printf '%s\n' "${args//$'\n'/ }" >> "$DSCC_TEST_LOG"
case "$*" in
  'account show '*) echo test-sub ;;
  'monitor log-analytics workspace show '*"workspaceCapping.dailyQuotaGb"*) echo 0.2 ;;
  'monitor log-analytics workspace show '*"customerId"*) echo 00000000-test-workspace ;;
  'monitor log-analytics workspace show '*) echo /test/workspace ;;
  'monitor log-analytics query '*)
    if [[ -n "${DSCC_TEST_KQL_FAIL:-}" && "$*" == *"$DSCC_TEST_KQL_FAIL"* ]]; then echo "BadArgumentError" >&2; exit 1; fi
    echo "row" ;;
  'monitor app-insights component show '*"workspaceResourceId"*) echo "${DSCC_TEST_WORKSPACE:-/test/workspace}" ;;
  'containerapp show '*) echo dscc-api ;;
  'monitor action-group show '*) echo "${DSCC_TEST_AG-/test/dscc-admin-notifications}" ;;
  'monitor scheduled-query list '*) echo "${DSCC_TEST_EXISTING:-}" ;;
  'monitor scheduled-query create '*) ;;
  'monitor scheduled-query show '*) echo dscc-api-errors-latency ;;
  'rest --method post '*)
    [[ -z "${DSCC_TEST_COST_FAIL:-}" ]] || { echo "AuthorizationFailed" >&2; exit 1; }
    if [[ -n "${DSCC_TEST_COST_EMPTY:-}" ]]; then echo '{"properties":{"columns":[{"name":"PreTaxCost"}],"rows":[]}}'
    else echo '{"properties":{"columns":[{"name":"PreTaxCost"},{"name":"ServiceName"}],"rows":[[0.0,"Storage"]]}}'; fi ;;
  'rest --method get '*) echo budget ;;
  'cosmosdb show '*) echo cosmos ;;
  *) echo "Unexpected command: $*" >&2; exit 99 ;;
esac
MOCK
cat > "$tmp/curl" <<'MOCK'
#!/usr/bin/env bash
printf 'curl %s\n' "$*" >> "$DSCC_TEST_LOG"
case "$*" in
  *'/health') exit 0 ;;
  *'{"rows": []}'*) printf '%s' "${DSCC_TEST_INVALID_STATUS:-422}" ;;
  *'/predict/batch') printf '200' ;;
  *) exit 99 ;;
esac
MOCK
chmod +x "$tmp/az" "$tmp/curl"
mutating='action-group create\|action-group update\|scheduled-query update\|scheduled-query delete\|workspace create\|workspace update\|component create\|containerapp update\|functionapp config appsettings set\|diagnostic-settings create'

# 1. Without approval nor dry run: no Azure call at all.
: > "$DSCC_TEST_LOG"
unset DSCC_ALERT_APPROVAL DSCC_ALERT_TEST_APPROVAL DSCC_DRY_RUN || true
if bash infra/observability.sh; then exit 1; fi
if bash infra/trigger-alert.sh; then exit 1; fi
test ! -s "$DSCC_TEST_LOG"

export DSCC_SUBSCRIPTION=test-sub DSCC_RG=test-rg

# 2. Dry run: read-only checks, prints the command, never creates.
: > "$DSCC_TEST_LOG"
out="$(DSCC_DRY_RUN=1 bash infra/observability.sh)"
grep -q 'DRY RUN' <<<"$out"
grep -q 'scheduled-query create' <<<"$out"
grep -q -- '--window-size 30m' <<<"$out"
grep -q -- '--severity 2' <<<"$out"
grep -q '/test/dscc-admin-notifications' <<<"$out"
if grep -q 'scheduled-query create' "$DSCC_TEST_LOG"; then echo "Dry run created a rule" >&2; exit 1; fi

export DSCC_ALERT_APPROVAL=APPROVED-DSCC-ALERT
# 3. Refuses to reuse the name of an existing operational rule.
for name in dscc-input-activity dscc-admin-changes dscc-admin-failures dscc-failure-anomalies; do
  : > "$DSCC_TEST_LOG"
  if DSCC_ALERT_NAME="$name" bash infra/observability.sh; then exit 1; fi
  test ! -s "$DSCC_TEST_LOG"
done
# 4. Wrong workspace link: no mutation.
: > "$DSCC_TEST_LOG"
if DSCC_TEST_WORKSPACE=/wrong/workspace bash infra/observability.sh; then exit 1; fi
if grep -q 'scheduled-query create' "$DSCC_TEST_LOG"; then echo "Unexpected creation" >&2; exit 1; fi
# 5. Missing action group: never created as a fallback.
: > "$DSCC_TEST_LOG"
if DSCC_TEST_AG='' bash infra/observability.sh; then exit 1; fi
if grep -q 'scheduled-query create' "$DSCC_TEST_LOG"; then echo "Unexpected creation" >&2; exit 1; fi
# 6. Rule already exists: not overwritten.
: > "$DSCC_TEST_LOG"
if DSCC_TEST_EXISTING=dscc-api-errors-latency bash infra/observability.sh; then exit 1; fi
if grep -q 'scheduled-query create' "$DSCC_TEST_LOG"; then echo "Existing rule overwritten" >&2; exit 1; fi
# 7. Approved run: exactly one creation, on dscc-logs, with the existing group.
: > "$DSCC_TEST_LOG"
bash infra/observability.sh
test "$(grep -c 'scheduled-query create' "$DSCC_TEST_LOG")" = 1
grep 'scheduled-query create' "$DSCC_TEST_LOG" | grep -q -- '--scopes /test/workspace'
grep 'scheduled-query create' "$DSCC_TEST_LOG" | grep -q -- '--action-groups /test/dscc-admin-notifications'
grep 'scheduled-query create' "$DSCC_TEST_LOG" | grep -q 'AppRequests'
if grep -q "$mutating" "$DSCC_TEST_LOG"; then echo "Unexpected mutating operation" >&2; exit 1; fi
unset DSCC_ALERT_APPROVAL

# 8. Read-only KQL runner and cost snapshot: only read commands.
: > "$DSCC_TEST_LOG"
bash infra/run-kql.sh > /dev/null
test "$(grep -c 'log-analytics query' "$DSCC_TEST_LOG")" = "$(ls docs/observability/kql/log-analytics/q*.kql | wc -l)"
bash infra/run-kql.sh q5b > /dev/null
# One failing query: the others still run, but the script exits non-zero.
: > "$DSCC_TEST_LOG"
if DSCC_TEST_KQL_FAIL=MaxDequeueCount bash infra/run-kql.sh > /dev/null 2>&1; then
  echo "run-kql.sh reported success despite a failed query" >&2; exit 1
fi
test "$(grep -c 'log-analytics query' "$DSCC_TEST_LOG")" = "$(ls docs/observability/kql/log-analytics/q*.kql | wc -l)"
out="$(bash infra/cost-snapshot.sh 2026-12-01 2026-12-07)"
grep -q 'api-version=2025-03-01' "$DSCC_TEST_LOG"
grep -q '"name":"PreTaxCost"' "$DSCC_TEST_LOG"
grep -q 'Storage' <<<"$out"
# No data (valid empty answer) is reported as such, distinct from an error.
out="$(DSCC_TEST_COST_EMPTY=1 bash infra/cost-snapshot.sh 2026-12-01 2026-12-07)"
grep -q 'AUCUNE DONNÉE' <<<"$out"
if DSCC_TEST_COST_FAIL=1 bash infra/cost-snapshot.sh 2026-12-01 2026-12-07 > "$tmp/cost.out" 2>&1; then
  echo "cost-snapshot.sh reported success despite an API error" >&2; exit 1
fi
grep -q 'ERREUR Cost Management' "$tmp/cost.out"
if grep -q 'AUCUNE DONNÉE' "$tmp/cost.out"; then echo "API error shown as no data" >&2; exit 1; fi
if bash infra/cost-snapshot.sh 2026/12/01 2026-12-07 2>/dev/null; then exit 1; fi
if grep -q "$mutating\|create\|delete\|rest --method put\|rest --method patch" "$DSCC_TEST_LOG"; then
  echo "Read-only script issued a mutating command" >&2; exit 1
fi

# 9. Synthetic traffic guard (unchanged behaviour).
export DSCC_ALERT_TEST_APPROVAL=APPROVED-DSCC-SYNTHETIC-ALERT-TEST API_URL=https://test.azurecontainerapps.io
export DSCC_TEST_INVALID_STATUS=500
: > "$DSCC_TEST_LOG"
if bash infra/trigger-alert.sh; then exit 1; fi
test "$(grep -c 'curl ' "$DSCC_TEST_LOG")" = 2
unset DSCC_TEST_INVALID_STATUS
: > "$DSCC_TEST_LOG"
bash infra/trigger-alert.sh
test "$(grep -c 'curl ' "$DSCC_TEST_LOG")" = 36
echo 'Observability guard and status checks passed (mocked commands only).'

# Verify synthetic alert request matches the current R1 contract (19 features).
python3 - <<'PY'
import json, pathlib, re
text = pathlib.Path("infra/trigger-alert.sh").read_text()
row = json.loads(re.search(r"^VALID_ROW='(.*)'$", text, re.M).group(1))
assert len(row) == 20 and "customerID" in row
assert not {"numAdminTickets", "numTechTickets"} & row.keys()
PY

# The alert query used by the script and its App Insights twin keep the same thresholds.
python3 - <<'PY'
import pathlib, re
la = pathlib.Path("docs/observability/kql/log-analytics/alerte-metier-api.kql").read_text()
ai = pathlib.Path("docs/observability/kql/alerte-taux-erreur.kql").read_text()
for text in (la, ai):
    assert "total >= 10" in text and "taux_erreur > 0.2" in text and "p95_ms > 1000" in text
PY
