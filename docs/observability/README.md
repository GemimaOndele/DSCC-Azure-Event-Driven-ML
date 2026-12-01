# Observabilité — Issue #10 (`feat/observability`, R4)

Objectif du sujet (§4.5) : OpenTelemetry sur l'API et la Function App, **2 métriques
personnalisées** au minimum, **1 alerte** déclenchée volontairement avec notification
e-mail, **3 requêtes KQL** avec captures. Log Analytics plafonné à **0,2 Go/jour**.

## 1. Métriques personnalisées (API)

Instruments OpenTelemetry déclarés dans `api/main.py` et exportés par
`azure-monitor-opentelemetry` vers la table **`customMetrics`** d'Application Insights
(`AppMetrics` dans Log Analytics).

| Métrique | Type | Unité | Sens | Dimensions |
|---|---|---|---|---|
| `inferred_rows` | compteur | clients | **nombre d'inférences** = clients prédits (un lot de *n* lignes ajoute *n*) | `endpoint`, `model_version` |
| `inference_latency_ms` | histogramme | ms | **latence du modèle** (exécution ONNX) | `endpoint`, `model_version` |
| `inference_requests` | compteur | appels | appels HTTP de prédiction réussis (un lot = 1) | `endpoint`, `model_version` |
| `inference_errors` | compteur | appels | rejets/échecs : `validation` (422), `too_large` (413), `model_error`, `model_not_loaded` | `endpoint`, `reason`, `model_version` |

Les deux métriques exigées par le sujet sont `inferred_rows` et `inference_latency_ms`.
Les noms reprennent `inferred_rows`, proposé dans #17 et confirmé ici.

Choix de conception :

- **Dimensions à faible cardinalité** uniquement. Le nom du fichier n'est **jamais** une
  dimension de métrique. Il est attaché au **span de requête** (`dscc.file_name`, issu
  de l'en-tête `X-DSCC-Blob` envoyé par le worker) et aux journaux.
- `GET /metrics` reste disponible, mais ses compteurs sont **en mémoire, par réplica**, et
  repartent de zéro à chaque mise à l'échelle jusqu'à zéro. L'historique fiable est
  celui d'Application Insights.
- `/health` est exclu de l'instrumentation des requêtes : les sondes liveness/readiness
  rempliraient sinon la table `requests` et consommeraient le plafond de 0,2 Go/jour.

### Correctif d'instrumentation

Dans #17, `configure_azure_monitor()` était appelé dans le `lifespan`, donc **après**
`app = FastAPI(...)`. L'instrumentation FastAPI ne s'appliquait pas : aucun span
serveur n'était produit et la table `requests` serait restée vide (vérifié avec un
exportateur en mémoire). La télémétrie est désormais configurée au chargement du module,
et l'application est instrumentée explicitement avec
`FastAPIInstrumentor.instrument_app(app, excluded_urls="health")`. Résultat vérifié :
`POST /predict/batch` → span serveur avec `dscc.file_name` et `http.status_code`.

## 2. Function App (à appliquer dans #6)

Pour que les journaux du worker (`blobName`, `durationMs`, `rows`, `atRisk`) arrivent
dans `traces.customDimensions`, la Function App doit exporter en OpenTelemetry :

- `host.json` : ajouter `"telemetryMode": "OpenTelemetry"` ;
- `requirements.txt` : ajouter `azure-monitor-opentelemetry` ;
- `function_app.py` : appeler `configure_azure_monitor()` avant `app = func.FunctionApp()`,
  si `APPLICATIONINSIGHTS_CONNECTION_STRING` est défini ;
- paramètre d'application `PYTHON_ENABLE_OPENTELEMETRY=true`.

Ces noms de réglages sont à vérifier au moment du déploiement dans la page Microsoft
Learn « Use OpenTelemetry with Azure Functions », qui évolue avec le plan Flex Consumption.

**État au 30/11 sur `main` : non appliqué** (`functions/host.json` sans
`telemetryMode`, `azure-monitor-opentelemetry` absent de `functions/requirements.txt`).
En mode classique, les champs passés dans `extra=` ne sont pas garantis dans
`customDimensions` : ne pas compter sur la variante « bout en bout » de Q2 tant que
ce point n'est pas traité par R2 (à vérifier avec `traces | take 10` après déploiement).

Sans ces réglages, les requêtes ci-dessous fonctionnent quand même, car elles reposent
sur la télémétrie de l'**API**. Seule la variante « bout en bout » de Q2 a besoin des
journaux du worker.

## 3. Requêtes KQL (fichiers dans [`kql/`](kql))

À exécuter dans *Application Insights → Journaux*. Dans *Log Analytics*, les tables
s'appellent `AppRequests` / `AppMetrics` (colonnes `TimeGenerated`, `Name`, `Properties`).

| # | Fichier | Question |
|---|---|---|
| Q1 | [`q1-inferences-par-heure.kql`](kql/q1-inferences-par-heure.kql) | Inférences par heure : clients prédits et appels API |
| Q2 | [`q2-fichiers-les-plus-lents.kql`](kql/q2-fichiers-les-plus-lents.kql) | Les 5 fichiers les plus lents |
| Q1b | même fichier | Latence moyenne du modèle par heure (`inference_latency_ms`, `valueSum / valueCount`) |
| Q3 | [`q3-codes-http-et-erreurs.kql`](kql/q3-codes-http-et-erreurs.kql) | Répartition des codes HTTP et des erreurs par motif ; Q3c : p50/p95 HTTP |
| Q4 (annexe coûts) | [`q4-volume-ingere-et-plafond.kql`](kql/q4-volume-ingere-et-plafond.kql) | Volume ingéré par jour et par table, taux d'utilisation du plafond 0,2 Go, coupure éventuelle (à lancer dans Log Analytics) |

Les fichiers Q1 et Q3 contiennent plusieurs requêtes : dans l'éditeur de journaux,
placer le curseur dans la requête voulue avant de cliquer sur *Exécuter*.

```kusto
// Q1 — Inférences par heure
customMetrics
| where timestamp > ago(24h)
| where name in ("inferred_rows", "inference_requests")
| summarize clients_predits = sumif(value, name == "inferred_rows"),
            appels_api      = sumif(value, name == "inference_requests")
            by heure = bin(timestamp, 1h)
| order by heure asc
| render columnchart
```

```kusto
// Q2 — Les 5 fichiers les plus lents
requests
| where timestamp > ago(7d)
| where name == "POST /predict/batch"
| extend fichier = tostring(customDimensions["dscc.file_name"])
| where isnotempty(fichier)
| summarize duree_max_ms = max(duration), duree_moy_ms = avg(duration),
            appels = count(), derniere_fois = max(timestamp) by fichier
| top 5 by duree_max_ms desc
```

```kusto
// Q3 — Codes HTTP
requests
| where timestamp > ago(24h)
| summarize appels = count() by name, resultCode
| order by appels desc
| render piechart
```

Variante de Q2 « bout en bout », mesurée côté worker (après l'activation OTel de §2) :

```kusto
traces
| where message == "Inference stored"
| extend fichier = tostring(customDimensions["blobName"]),
         duree_ms = todouble(customDimensions["durationMs"])
| top 5 by duree_ms desc
| project timestamp, fichier, duree_ms, lignes = toint(customDimensions["rows"])
```

### Version Log Analytics (`dscc-logs`) et requêtes pipeline — 01/12

L'accès opérateur KQL validé le 01/12 porte sur l'espace **`dscc-logs`**. Les requêtes
du dossier [`kql/log-analytics/`](kql/log-analytics) en sont l'équivalent exact, une
requête par fichier, avec les noms de tables et colonnes Log Analytics
(`AppRequests.DurationMs`, `AppMetrics.Sum` / `ItemCount`, `Properties`). Elles
ajoutent la supervision du **pipeline Functions** (Q5), alignée sur ce que le code de
`main` émet réellement :

| # | Fichier | Question | Source dans le code |
|---|---|---|---|
| Q1 / Q1b | `q1-…`, `q1b-…` | inférences par heure ; latence moyenne du modèle | `inferred_rows`, `inference_requests`, `inference_latency_ms` (`api/main.py`) |
| Q2 | `q2-…` | 5 fichiers les plus lents | span `POST /predict/batch`, attribut `dscc.file_name` |
| Q3a/b/c | `q3a-…`, `q3b-…`, `q3c-…` | codes HTTP ; erreurs par motif ; p50/p95 | `requests`, `inference_errors` |
| Q5a | `q5a-executions-fonctions.kql` | exécutions et échecs de `dispatcher`, `worker`, `recent` | journalisation classique du host Functions |
| Q5b | `q5b-messages-poison.kql` | messages déplacés vers `inference-requests-poison` | trace du host après `maxDequeueCount = 5` (`host.json`) |
| Q5c | `q5c-debit-et-rejets-pipeline.kql` | débit : fichiers en file, traités, rejetés, doublons | messages `CSV queued`, `Inference stored`, `CSV rejected`, `Permanent inference rejection`, `Duplicate delivery ignored` (`functions/src/service.py`) |
| Q5d | `q5d-exceptions-worker.kql` | exceptions transitoires du worker | `RetryableWorkerError` |

Limites à vérifier au premier déploiement (rien n'a encore été exécuté sur de la
télémétrie applicative réelle) :

- Q5 repose sur le **texte** des messages et sur le nom des fonctions, seules
  informations garanties en journalisation classique ; les champs `extra=`
  (`blobName`, `durationMs`) n'arrivent qu'après activation d'OpenTelemetry côté
  Functions (§2, R2).
- `host.json` active l'échantillonnage (20 éléments/s, hors `Request`) : sans effet
  aux volumes de la démo, mais les traces pourraient être échantillonnées en charge.
- Le texte exact de la trace poison du host est à confirmer lors de E03 ;
  complément sans télémétrie, en lecture seule :
  `az storage message peek --account-name stg2cc54655 --queue-name inference-requests-poison --auth-mode login --num-messages 5`
  (nécessite un rôle de données *Storage Queue Data Reader*).

Exécution en lecture seule depuis Cloud Shell ou un poste connecté :

```bash
DSCC_SUBSCRIPTION="<abonnement>" bash infra/run-kql.sh          # toutes les requêtes, 7 jours
DSCC_SUBSCRIPTION="<abonnement>" bash infra/run-kql.sh q5b q2   # sélection par préfixe
```

Si une requête échoue, les suivantes sont quand même exécutées, mais le script se
termine avec un code non nul et liste les requêtes en échec : un tel passage ne vaut
pas preuve.

## 4. Alerte métier E09 (mise à jour du 01/12)

Script : [`infra/observability.sh`](../../infra/observability.sh). Il ne crée **qu'une**
règle et réutilise tout le reste :

| Élément | Valeur |
|---|---|
| Nom | `dscc-api-errors-latency` |
| Type / portée | alerte de recherche dans les journaux sur l'espace **`dscc-logs`** (table `AppRequests`) |
| Requête | [`kql/log-analytics/alerte-metier-api.kql`](kql/log-analytics/alerte-metier-api.kql), lue telle quelle par le script |
| Condition | au moins 10 appels `POST /predict*` **et** (taux d'erreur > 20 % **ou** p95 > 1 s) |
| Fréquence / fenêtre | 15 min / **30 min** (même prix qu'une fenêtre de 15 min, plus tolérant au délai d'ingestion) |
| Gravité | **2** |
| Notification | groupe d'actions **existant** `dscc-admin-notifications` (4 destinataires), jamais recréé |
| Résolution | automatique |

Ce que le script **ne fait pas** : il ne crée ni groupe d'actions, ni espace, ni
Application Insights ; il refuse les noms `dscc-input-activity` (alerte Blob Sev4 de
R3, déjà validée de bout en bout le 01/12), `dscc-admin-changes`, `dscc-admin-failures`
et `dscc-failure-anomalies` ; il s'arrête si la règle existe déjà (pas d'écrasement).
Il vérifie avant toute création : abonnement, lien Insights → `dscc-logs`, plafond
≤ 0,2 Go/jour, présence de l'API Container Apps et du groupe d'actions.

```bash
export DSCC_SUBSCRIPTION="<abonnement>"          # jamais commité
# 1. Aperçu en lecture seule (aucune création) : vérifie tout et affiche la commande
DSCC_DRY_RUN=1 bash infra/observability.sh
# 2. Création, après déploiement de l'API (E07) et accord budgétaire de la propriétaire
DSCC_ALERT_APPROVAL=APPROVED-DSCC-ALERT bash infra/observability.sh
# 3. Déclenchement volontaire, autorisation distincte
DSCC_ALERT_TEST_APPROVAL=APPROVED-DSCC-SYNTHETIC-ALERT-TEST \
  API_URL="https://<app>.azurecontainerapps.io" bash infra/trigger-alert.sh
```

À savoir : la création de la règle déclenche aussi l'e-mail administratif
`dscc-admin-changes` (opération `scheduledqueryrules/write`), comme lors de la
création de `dscc-input-activity`. Cet e-mail **n'est pas** la preuve E09.
Scénario complet et preuves : [`e09-scenario-alerte.md`](e09-scenario-alerte.md).

## Préparation R4 du 30/11

- Scénario d'alerte contrôlée détaillé : [`e09-scenario-alerte.md`](e09-scenario-alerte.md)
- Méthode coûts estimés / observés : [`e10-methode-couts.md`](e10-methode-couts.md)
- Brouillon de la section du rapport, plan de démo et slides : [`rapport-section-r4.md`](rapport-section-r4.md)
- Scénario de démonstration R4 pour la vidéo de 10 min (01/12) : [`demo-r4-video.md`](demo-r4-video.md)

## 5. Preuves à capturer pour le rapport

- [ ] *Application Insights → Métriques* : `inferred_rows` et `inference_latency_ms`
  (espace de noms « azure.applicationinsights » / métriques personnalisées).
- [ ] Résultat de Q1, Q2 et Q3 avec la requête visible (sans identifiant sensible).
- [ ] Règle d'alerte (condition, fréquence 15 min, groupe d'actions).
- [ ] Alerte à l'état **Fired** dans *Azure Monitor → Alertes*, et l'**e-mail reçu**
  (adresse masquée).
- [ ] Plafond journalier de l'espace : *Log Analytics → Utilisation et coûts estimés →
  Limite quotidienne = 0,2 Go*.

## 6. Tests

`api/tests/test_telemetry.py` remplace Azure Monitor par un lecteur OpenTelemetry en
mémoire et vérifie exactement ce qui serait exporté :

- `/predict` + lot de 3 lignes → `inferred_rows` +1 / +3, `inference_requests` +1 / +1,
  un échantillon de latence par appel ;
- 422 de validation (Pydantic et `NaN` filtré par le middleware) → `inference_errors`
  avec `reason=validation`, aucune ligne comptée ; un 404 sur une autre route n'est pas
  compté.

### Contrôles hors cloud

`bash tests/observability/test_guards.sh` utilise uniquement des doubles de commandes Azure CLI et curl. Aucun appel Azure réel. Le contrôle vérifie les autorisations, le mode `DSCC_DRY_RUN=1` sans création, le refus des noms d'alertes existantes (`dscc-input-activity`, `dscc-admin-*`, `dscc-failure-anomalies`), l'absence d'écrasement d'une règle existante, la réutilisation du groupe `dscc-admin-notifications` sans jamais en créer, la portée `dscc-logs`, le caractère lecture seule de `run-kql.sh` et `cost-snapshot.sh`, les codes 422/200 attendus et l'identité des seuils entre les deux versions de la requête d'alerte.

## Integration boundary — 27 November

The API instrumentation and its tests are now owned exclusively by #17. This R4 branch is explicitly stacked on R1 #17 (846a697), and its delta relative to that commit contains only the observability runbook, KQL, guarded scripts and independent checks. R1 files are inherited byte-for-byte, not edited or duplicated as a second implementation. The PR against main will include the inherited files until #17 is integrated. Integrate #17 before #20; do not merge #20 first. The synthetic alert request targets the 19-feature model 1.1.0; it does not prove Azure telemetry or alert delivery. R1 tests run in #17/#23, not in this R4-only branch. No live alert was triggered.
