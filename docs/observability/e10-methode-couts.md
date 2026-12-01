# E10 — Méthode de comparaison coûts estimés / coûts observés (R4, Omar)

Statut au 01/12/2026 : **méthode et script de relevé prêts, E10 non exécuté** (voir §0).
Historique — statut au 30/11/2026 : méthode préparée. Le socle est
provisionné (rapport de la coordinatrice sur #30, 30/11 : Insights lié à `dscc-logs`,
0,2 Go/jour, rétention 30 jours, Cosmos Free Tier 400 RU/s) ; coût rapporté 0 EUR,
**provisoire** compte tenu du délai de facturation. Ce chiffre sert de relevé T0
indicatif, pas de résultat E10. Base de l'estimation :
[`infra/cost-readiness-2026-11-27.md`](../../infra/cost-readiness-2026-11-27.md)
(2,4169 USD sur 7 jours dont 1 USD de réserve ; scénario plafond logs 5,7289 USD).
Toutes les commandes ci-dessous sont **en lecture seule** : elles ne créent ni ne
modifient aucune ressource.

## 0. Contrôle des coûts définitifs — mise à jour du 01/12/2026

### Déjà observé (rapporté sur l'issue #10, 01/12)

| Relevé | Valeur | Nature |
|---|---|---|
| Analyse des coûts du groupe, novembre 2026 | total < 0,01 EUR (Storage < 0,01 EUR, Cosmos 0,00 EUR) | **provisoire** (délai de facturation) |
| Budget du groupe | 4 EUR/mois, consommation remontée 0 EUR | lu par API |
| Solde du crédit Azure for Students, analyse de décembre | non relevés | à faire |

Ces valeurs couvrent le socle seul (stockage, Cosmos, journaux), **pas** l'application
complète : ni Container Apps ni Functions n'existent encore. Elles servent de T0.

### Commande de relevé reproductible (lecture seule)

```bash
export DSCC_SUBSCRIPTION="<abonnement>"           # jamais commité
bash infra/cost-snapshot.sh 2026-12-01 2026-12-07  # période de recette/démo
bash infra/cost-snapshot.sh 2026-11-01 2026-11-30  # mois de novembre, pour T0
```

Le script interroge l'API Cost Management au périmètre `rg-projet-g2cc`
(`POST …/providers/Microsoft.CostManagement/query`, `api-version=2025-03-01`, type
`ActualCost`, agrégat `PreTaxCost` : combinaison vérifiée sur le groupe le 01/12 ;
requête en lecture seule), puis affiche : coût par service, coût par jour, budgets (montant et
consommation), plafond de `dscc-logs` et Free Tier Cosmos. Il ne crée ni ne modifie
rien (vérifié hors ligne par `tests/observability/test_guards.sh`). Une erreur de
l'API arrête le relevé avec un code non nul et le message « ERREUR Cost Management » ;
une réponse valide sans ligne est affichée « AUCUNE DONNÉE » : les deux ne doivent
jamais être confondus avec un coût nul. Le rôle *Reader*
au groupe suffit en principe pour lire les coûts ; si l'API répond 401/403, faire le
relevé dans le portail (*Cost Management → Analyse des coûts*, mêmes regroupements).

### Quand un coût est-il « définitif » ?

| Étape | Date prévue | Ce que l'on peut écrire dans le rapport |
|---|---|---|
| T0 | 01/12 (fait) | « Socle : < 0,01 EUR en novembre (provisoire) » |
| T1 | fin de la recette E01–E11 | volumes observés (métriques, KQL Q4), pas encore de coût |
| T2 | T1 + 48 à 72 h | coût observé **provisoire** de la période de recette |
| T2bis | après clôture de décembre (début janvier) | coût **définitif** de décembre |
| T3 | après nettoyage approuvé | courbe à plat, plus aucune consommation |

Si le rapport est rendu avant T2bis, écrire explicitement : « coût observé provisoire
au [date UTC du relevé], données de facturation pouvant arriver avec 72 h de retard ;
coût définitif non disponible à la date de rendu ». Ne jamais présenter T2 comme
définitif.

### Contrôles de cohérence avant de conclure

1. Même devise (EUR affiché par Cost Management ; l'estimation est en USD : convertir
   au taux du jour du relevé et l'indiquer) et **même période** pour l'estimé et
   l'observé.
2. Somme par service = somme par jour (sorties 1 et 2 du script) : sinon, relevé
   partiel, recommencer plus tard.
3. Cosmos à 0 et `freeTier = True` ; plafond `dscc-logs` = 0,2 Go/jour.
4. Règles de recherche de journaux facturables actives : `dscc-input-activity` et,
   après E09, `dscc-api-errors-latency` (≈ 0,50 USD/mois chacune au palier 15 min).
   Les alertes du journal d'activité (`dscc-admin-*`) et Smart Detection ne sont pas
   facturées.
5. Consommation du budget (sortie 3) ≤ 4 EUR et cohérente avec le total observé.

## 1. Principe

Pour chaque service, on compare **trois** valeurs plutôt que deux :

1. **Estimé** : volume supposé × tarif public (fichier cost-readiness) ;
2. **Volume observé** : métriques Azure Monitor / KQL sur la même période
   (ce qui s'est réellement passé) ;
3. **Coût observé** : *Cost Management → Analyse des coûts* au périmètre du groupe
   `rg-projet-g2cc` (ce qui a été facturé ou imputé sur le crédit étudiant).

Le volume observé permet d'expliquer l'écart : un écart de coût vient soit d'un
volume différent de l'hypothèse, soit d'un tarif/franchise différent. On ne conclut
jamais à partir d'un seul nombre.

## 2. Calendrier des relevés

| Relevé | Quand | Pourquoi |
|---|---|---|
| T0 | Juste avant le provisionnement du socle | Référence : coût du groupe ≈ 0 (0 EUR au 28/11) |
| T1 | Fin de la démonstration / de la recette E01–E11 | Volumes observés (métriques disponibles en quelques minutes) |
| T2 | T1 + 48 h | Les coûts Azure arrivent avec **8 à 24 h de retard, parfois 72 h** : T2 est le premier relevé comparable, mais il peut encore être incomplet ; le noter « provisoire » |
| T2bis | Clôture de la facturation du mois (début du mois suivant) | Coût **définitif** ; si le rapport est rendu avant, l'indiquer explicitement |
| T3 | Après le nettoyage approuvé | Vérifier que plus rien ne consomme (courbe à plat) |

**Deux périodes à ne pas confondre :**

- la **période d'estimation** : 7 jours (27/11–3/12), hypothèses du fichier
  cost-readiness ;
- la **période de recette** : fenêtre réelle `START–END` pendant laquelle E01–E11
  sont exécutés (quelques heures à 2 jours).

Pour comparer, ramener l'estimation à la période de recette (prorata des postes
mensuels comme l'alerte ; volumes estimés de la démonstration complète pour les
postes à l'usage), **ou** relever le coût observé sur les 7 jours entiers. Indiquer
dans le tableau quelle convention est utilisée.

Toujours noter l'heure **UTC** et la devise affichée par Cost Management.
L'estimation est en USD, le budget en EUR : convertir au taux du jour du relevé
et indiquer le taux utilisé.

## 3. Relevés par service

Préparer les identifiants une fois (lecture seule) :

```bash
RG=rg-projet-g2cc
API_ID=$(az containerapp show -g $RG -n dscc-api --query id -o tsv)
FUNC_ID=$(az functionapp show -g $RG -n <function-app> --query id -o tsv)
COSMOS=$(az cosmosdb list -g $RG --query "[0].name" -o tsv)
START=2026-12-01T00:00:00Z; END=2026-12-03T00:00:00Z   # fenêtre de la recette
```

| Service | Hypothèse estimée | Relevé du volume observé | Conversion en unités facturées |
|---|---|---|---|
| Container Apps (API) | 4 h-réplica actives, 0,25 vCPU / 0,5 Gio | `az monitor metrics list --resource $API_ID --metric Replicas Requests --interval PT1H --aggregation Maximum Total --start-time $START --end-time $END` | **Approximation haute** : vCPU-s ≤ Σ(Maximum horaire de réplicas × 3 600 s) × 0,25 ; Gio-s ≤ même somme × 0,5. Le maximum horaire compte une heure entière dès qu'une réplica a existé, ce n'est pas la mesure exacte des secondes facturées (le compteur réel figure dans Cost Management) |
| Container Apps (scale-to-zero, E08) | 0 réplica hors trafic | Même métrique `Replicas` : doit retomber à 0 après inactivité | Heures à 0 réplica = heures non facturées |
| Functions Flex Consumption | 1 000 exécutions, 5 s, 512 Mo | `az monitor metrics list --resource $FUNC_ID --metric OnDemandFunctionExecutionCount OnDemandFunctionExecutionUnits --interval PT1H --aggregation Total …` | Go-s = `OnDemandFunctionExecutionUnits` (Mo-ms) ÷ 1 024 ÷ 1 000 |
| Log Analytics | 0,2 Go au total sur 7 jours | KQL [Q4 / Q4b](kql/q4-volume-ingere-et-plafond.kql) dans l'espace `dscc-logs` | Go facturables par jour ; Q4c indique si le plafond a coupé la collecte |
| Règles de recherche de journaux (`dscc-input-activity`, E09) | 0,50 USD/mois par règle | `az monitor scheduled-query list -g $RG -o table` | Nombre de règles × jours actifs / 30 |
| Cosmos DB | 0 USD si Free Tier | `az cosmosdb show -g $RG -n $COSMOS --query enableFreeTier` (doit valoir `true`) + métrique `TotalRequestUnits` | Free Tier : 1 000 RU/s et 25 Go gratuits ; la base est provisionnée à 400 RU/s partagés |
| Stockage Blob + Queue | 20 000 écritures, 20 000 lectures, 100 000 opérations de file | Métrique `Transactions` du compte de stockage (Total, découpage par `ApiName`) | Opérations ÷ 10 000 × tarif |
| Event Grid | Sous la franchise de 100 000 opérations | Métrique `PublishSuccessCount` / `DeliverySuccessCount` du topic système | Gratuit sous la franchise |

Coût observé : *Analyse des coûts* → périmètre `rg-projet-g2cc` → période
`START–END` → granularité **quotidienne** → regrouper par **Nom du service**, puis
par **Compteur** (*Meter*) pour le détail. Exporter en CSV et faire une capture.

## 4. Tableau de restitution (à remplir à T2)

Convention de période : [7 jours / période de recette au prorata].

| Service | Estimé (USD) | Volume estimé | Volume observé | Coût observé (devise) | Écart | Explication |
|---|---:|---|---|---:|---:|---|
| Container Apps | 0,1084 | 4 h-réplica | … | … | … | |
| Functions Flex | 0,0654 | 1 000 exéc. | … | … | … | |
| Log Analytics | 0,5520 | 0,2 Go | … | … | … | |
| Alertes de journaux | 0,5000 par règle | `dscc-input-activity` + E09 | … | … | … | Prorata des jours actifs |
| Cosmos DB | 0 | Free Tier | … | … | … | |
| Stockage | 0,1911 | voir §3 | … | … | … | |
| Event Grid | 0 | < franchise | … | … | … | |
| **Total** | **1,4169** (+1 réserve) | | | **…** | **…** | |

Règles de lecture :

- Toujours séparer trois colonnes : **estimation**, **coût observé provisoire** (T2) et
  **coût définitif** (T2bis, si disponible). Ne jamais présenter un relevé provisoire
  comme coût final du projet.

- L'estimation **ignore volontairement les franchises mensuelles** (Container Apps,
  Functions Flex, journaux) : un coût observé proche de zéro est donc attendu et
  cohérent, il ne signifie pas que l'estimation était fausse. Le dire explicitement.
- Si Cosmos apparaît avec un coût non nul, vérifier immédiatement `enableFreeTier`
  et prévenir l'équipe (risque de base payante).
- Un écart supérieur à 1 USD (la réserve) doit être expliqué compteur par compteur.
- Le budget de 4 EUR/mois avec alertes 20/50/80 % n'est **pas** un plafond bloquant :
  relever aussi l'état des alertes budgétaires à T2.

## 5. Garde-fous pendant la recette

- Plafond Log Analytics à **0,2 Go/jour** vérifié par `infra/observability.sh` avant
  toute alerte et affiché par `infra/cost-snapshot.sh` ; Q4b donne le taux
  d'utilisation quotidien. Le diagnostic Blob `dscc-blob-audit` (StorageWrite +
  StorageDelete, sans StorageRead) ajoute un faible volume `StorageBlobLogs`.
- `/health` exclu de la télémétrie API (les sondes rempliraient le plafond).
- Recommandation à valider avec R2 : dans `functions/host.json`, limiter les journaux
  du *host* (`"logLevel": {"default": "Warning", "Function": "Information"}`) pour
  économiser le plafond. Non appliqué dans cette PR (fichier R2).
- API à `minReplicas: 0` (scale-to-zero) ; Functions Flex sans instance *always ready*.
- Arrêter tout trafic synthétique dès que la preuve est obtenue.

## 6. Captures à ranger pour le rapport

| N° | Capture | Masquer |
|---|---|---|
| E10-0 | Analyse des coûts à T0 (groupe à ≈ 0) | ID d'abonnement |
| E10-1 | Analyse des coûts à T2, groupée par service | ID d'abonnement |
| E10-2 | Q4b (volume quotidien vs 0,2 Go) | — |
| E10-3 | *Log Analytics → Utilisation et coûts estimés → Limite quotidienne = 0,2 Go* | — |
| E10-4 | Graphique `Replicas` de l'API montrant le retour à 0 | ID de ressource |
| E10-5 | Paramètre Free Tier de Cosmos DB | — |
| E10-6 | Tableau §4 rempli | — |
| E10-7 | Sortie de `infra/cost-snapshot.sh` (T2 et, si disponible, T2bis) | ID d'abonnement |
