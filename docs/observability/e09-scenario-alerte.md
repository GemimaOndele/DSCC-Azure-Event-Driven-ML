# E09 — Scénario d'alerte métier contrôlée (R4, Omar)

Statut au 01/12/2026 : **préparé, non exécuté**. Aucune règle d'alerte métier n'a été
créée et aucun trafic synthétique n'a été envoyé. L'API (Container Apps) et la
Function App ne sont pas encore déployées : la règle ne peut pas encore se déclencher.
Les seuils (20 %, 1 s, 10 appels) restent à valider sur données réelles. Ce document
décrit ce qui sera fait, dans quel ordre, et ce qui constitue une preuve. Il complète
le [README](README.md) §4 et le [cahier de recette](../recette-azure.md).

## 1. Ce que l'on veut prouver

Exigence du sujet (§4.5) : une alerte Azure Monitor **s'est déclenchée au moins une
fois** et a envoyé une **notification e-mail**. E09 est validé si les trois preuves
suivantes existent, sur la même fenêtre UTC :

1. résultat de la requête d'alerte
   ([`alerte-metier-api.kql`](kql/log-analytics/alerte-metier-api.kql)) qui renvoie au
   moins une ligne dans `dscc-logs` ;
2. historique *Azure Monitor → Alertes* avec **`dscc-api-errors-latency`** à l'état
   **Fired** (Déclenchée), gravité 2 ;
3. e-mail « Fired: Sev2 … dscc-api-errors-latency » reçu via
   `dscc-admin-notifications` (adresse destinataire masquée).

Les codes HTTP renvoyés par `infra/trigger-alert.sh` ne prouvent **pas** le
déclenchement : ils prouvent seulement que le trafic synthétique a bien été envoyé.

### Ne pas confondre avec les alertes déjà en service (01/12)

| Règle | Gravité | Signal | Rôle | Statut |
|---|---|---|---|---|
| `dscc-admin-changes` | 4 | Journal d'activité (écritures) | administratif | e-mails reçus |
| `dscc-admin-failures` | — | Journal d'activité (échecs) | administratif | configurée, non testée |
| `dscc-failure-anomalies` | 3 | Smart Detection | anomalies d'échecs App Insights | activée |
| `dscc-input-activity` | 4 | `StorageBlobLogs` sur `input/` (dscc-logs) | dépôts/suppressions de fichiers | **validée de bout en bout** (e-mail 12:46 UTC) |
| **`dscc-api-errors-latency`** | **2** | `AppRequests` de l'API (dscc-logs) | **alerte métier E09** | à créer |

`dscc-input-activity` prouve la chaîne collecte → évaluation → e-mail, mais sur un
signal de stockage, pas sur le service d'inférence : elle **ne remplace pas** E09 et
n'est **pas dupliquée**. La création de `dscc-api-errors-latency` déclenchera, comme
celle de `dscc-input-activity`, un e-mail `dscc-admin-changes`
(`Microsoft.Insights/scheduledqueryrules/write`) : à noter, mais ce n'est pas E09.

## 2. Règle d'alerte (codée dans `infra/observability.sh`)

| Élément | Valeur | Justification |
|---|---|---|
| Type | Alerte de recherche dans les journaux (*scheduled query*) | Seul type qui combine taux d'erreur et p95 dans une règle |
| Portée | Espace Log Analytics `dscc-logs`, table `AppRequests` | Même portée que `dscc-input-activity` ; Insights y est lié |
| Condition | ≥ 10 appels `POST /predict*` **et** (taux d'erreur > 20 % **ou** p95 > 1 000 ms) | Le minimum de 10 appels évite les faux positifs à faible trafic |
| Fréquence / fenêtre | 15 min / 30 min | Palier le moins cher ; la fenêtre de 30 min absorbe le délai d'ingestion |
| Gravité | 2 (avertissement) | Plus haute que les alertes d'exploitation (Sev3/Sev4) : impact métier |
| Résolution | automatique | Repasse à *Resolved* quand le trafic redevient normal |
| Groupe d'actions | `dscc-admin-notifications` **existant** | Quatre destinataires déjà configurés, aucun nouveau groupe |

Commande exacte : `DSCC_DRY_RUN=1 bash infra/observability.sh` l'affiche sans rien
créer (contrôles en lecture seule : abonnement, lien Insights → `dscc-logs`, plafond
0,2 Go/jour, API présente, groupe présent, règle absente).

Équivalent portail, si la CLI n'est pas disponible : *Monitor → Alertes → Créer →
Règle d'alerte* → Étendue `dscc-logs` → Signal *Recherche personnalisée dans les
journaux* → coller la requête du fichier → Mesure *Nombre de lignes*, Agrégation
30 min, Fréquence 15 min, Opérateur *Supérieur à* 0 → Groupe d'actions
`dscc-admin-notifications` → Gravité 2, nom `dscc-api-errors-latency`, résolution
automatique.

## 3. Pré-requis (tous obligatoires)

- [x] Accès KQL opérateur à `dscc-logs` (requête de contrôle `DSCC-KQL-OK`, 01/12
      07:36 UTC) et extension CLI `scheduled-query` installée (création de
      `dscc-input-activity`).
- [x] Socle provisionné : `dscc-insights` lié à `dscc-logs`, plafond 0,2 Go/jour,
      rétention 30 jours ; groupe `dscc-admin-notifications` actif.
- [ ] API Container Apps déployée (E07 validé), avec
      `APPLICATIONINSIGHTS_CONNECTION_STRING` (déjà prévu par `infra/apps.bicep`).
- [ ] Au moins un appel `/predict/batch` visible :
      `bash infra/run-kql.sh q3a` doit renvoyer des lignes `POST /predict/batch`.
- [ ] `DSCC_DRY_RUN=1 bash infra/observability.sh` termine par « DRY RUN — all checks passed ».
- [ ] **Accord budgétaire explicite** de la propriétaire pour la règle (≈ 0,50 USD/mois
      au palier 15 min selon la grille publique, au prorata ; à revérifier sur la page
      de tarification Azure Monitor le jour de la création).
- [ ] Vérification de l'adresse d'Omar dans `dscc-admin-notifications` (en attente au
      01/12) : sinon, c'est la coordinatrice ou un autre membre vérifié qui capture
      l'e-mail.

## 4. Déroulé (≈ 45 min, à faire en journée pour suivre l'e-mail)

| Étape | Heure (T = début) | Action | Résultat attendu |
|---|---|---|---|
| 0 | T−5 min | Noter l'heure UTC. Ouvrir *Monitor → Alertes* et la boîte mail | Aucune alerte `dscc-api-errors-latency` active |
| 1 | T | `DSCC_ALERT_APPROVAL=APPROVED-DSCC-ALERT bash infra/observability.sh` | Tableau `enabled=True, severity=2, frequency PT15M, window PT30M` ; e-mail `dscc-admin-changes` attendu (≠ E09) |
| 2 | T+1 min | Capture de la règle (condition, 15/30 min, groupe d'actions) | Preuve E09-0 (configuration) |
| 3 | T+2 min | `DSCC_ALERT_TEST_APPROVAL=APPROVED-DSCC-SYNTHETIC-ALERT-TEST API_URL=… bash infra/trigger-alert.sh` | 30 × 422 puis 5 × 200 ; taux d'erreur ≈ 86 % sur 35 appels |
| 4 | T+5 à T+10 min | Requête `alerte-metier-api.kql` dans *dscc-logs → Journaux*, plage 30 min | Une ligne : `total` = 35, `taux_erreur` ≈ 0,86 (preuve E09-1) |
| 5 | T+15 à T+35 min | Surveiller *Alertes* | État **Fired**, Sev2 (preuve E09-2) |
| 6 | dans la foulée | Vérifier l'e-mail | « Fired: Sev2 … dscc-api-errors-latency » (preuve E09-3, adresse masquée) |
| 7 | T+60 min environ | Ne plus envoyer de trafic invalide | **Resolved** automatique après sortie du trafic de la fenêtre de 30 min |

Délai à expliquer dans le rapport : ingestion (2 à 5 min) + attente de la prochaine
évaluation (jusqu'à 15 min). 20 à 25 min entre le trafic et l'e-mail sont normaux.
Avec une fenêtre de 30 min, le trafic reste visible sur deux évaluations successives.

## 5. Si l'alerte ne part pas

1. La requête de l'étape 4 ne renvoie rien → la télémétrie n'arrive pas :
   `bash infra/run-kql.sh q3a` ; vérifier `APPLICATIONINSIGHTS_CONNECTION_STRING` sur
   l'API. Ne pas relancer le trafic avant d'avoir compris.
2. La requête renvoie une ligne mais pas d'alerte après 35 min → vérifier
   `az monitor scheduled-query show -g rg-projet-g2cc -n dscc-api-errors-latency`
   (`enabled`, portée) puis relancer **une seule fois** `trigger-alert.sh`.
3. Alerte *Fired* mais pas d'e-mail → l'historique de l'alerte indique l'état de
   l'action ; vérifier les spams. Les tests portail du groupe ont renvoyé « Inconnu »
   le 01/12 alors que `dscc-input-activity` a bien envoyé son e-mail : se fier à une
   alerte réelle plutôt qu'au bouton *Tester*.
4. Plafond de 0,2 Go atteint (Q4c renvoie une ligne) → plus aucune donnée ingérée
   jusqu'à la réinitialisation quotidienne (heure visible dans *Utilisation et coûts
   estimés*) : reporter E09.

## 6. Coût et nettoyage

- Trafic : 35 requêtes, négligeable. Règle : ≈ 0,50 USD/mois au prorata.
- Après la soutenance, avec accord de l'équipe :
  `az monitor scheduled-query delete -g rg-projet-g2cc -n dscc-api-errors-latency`.
  Ne **jamais** supprimer le groupe `dscc-admin-notifications` (partagé avec les
  alertes administratives et Blob).

## 7. Captures à ranger pour le rapport

| N° | Capture | Masquer |
|---|---|---|
| E09-0 | Règle d'alerte (condition + 15/30 min + groupe d'actions + Sev2) | ID d'abonnement |
| E09-1 | Résultat de la requête d'alerte avec la requête visible | — |
| E09-2 | Historique des alertes, état *Fired* puis *Resolved* | ID d'abonnement |
| E09-3 | E-mail reçu | Adresses destinataires |
| E09-4 | Sortie console de `trigger-alert.sh` (codes HTTP) | URL de l'API si nécessaire |
