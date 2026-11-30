# E09 — Scénario d'alerte contrôlée (R4, Omar)

Statut au 30/11/2026 : **préparé, non exécuté**. Le socle est provisionné (rapport de
la coordinatrice sur #30, 30/11) mais aucune règle d'alerte ni aucun groupe d'actions
n'a été créé, et aucun trafic synthétique n'a été envoyé. Les seuils (20 %, 1 s,
10 appels) restent à valider sur données réelles. Ce document décrit ce qui sera fait, dans quel ordre, et ce qui
constitue une preuve. Il complète le [README](README.md) §4 et le
[cahier de recette](../recette-azure.md).

## 1. Ce que l'on veut prouver

Exigence du sujet (§4.5) : une alerte Azure Monitor **s'est déclenchée au moins une
fois** et a envoyé une **notification e-mail**. E09 est validé si les trois preuves
suivantes existent, sur la même fenêtre UTC :

1. résultat de la requête d'alerte ([`alerte-taux-erreur.kql`](kql/alerte-taux-erreur.kql))
   qui renvoie au moins une ligne ;
2. historique *Azure Monitor → Alertes* avec l'alerte à l'état **Fired** (Déclenchée) ;
3. e-mail reçu de `azure-noreply@microsoft.com` (adresse destinataire masquée).

Les codes HTTP renvoyés par `infra/trigger-alert.sh` ne prouvent **pas** le
déclenchement : ils prouvent seulement que le trafic synthétique a bien été envoyé.

## 2. Règle d'alerte (déjà codée dans `infra/observability.sh`)

| Élément | Valeur | Justification |
|---|---|---|
| Type | Alerte de recherche dans les journaux (*scheduled query*) | Seul type qui combine taux d'erreur et p95 |
| Portée | Application Insights `dscc-insights` (table `requests`) | Télémétrie de l'API, indépendante du worker |
| Condition | ≥ 10 appels `POST /predict*` **et** (taux d'erreur > 20 % **ou** p95 > 1 000 ms) | Le minimum de 10 appels évite les faux positifs à faible trafic |
| Fréquence / fenêtre | 15 min / 15 min | Option la moins chère (≈ 0,50 USD/mois pour une règle) |
| Gravité | 2 (avertissement) | |
| Résolution | automatique | L'alerte repasse à *Resolved* quand le trafic redevient normal |
| Groupe d'actions | `dscc-alerts`, nom court `dscc`, une action e-mail | Les 1 000 premiers e-mails/mois sont gratuits |

## 3. Pré-requis (tous obligatoires)

- [ ] Accès personnel d'Omar au groupe confirmé (rôles attendus : *Reader* +
      *Monitoring Contributor*, attribués le 28/11 ; à vérifier par une connexion réelle).
- [x] Socle provisionné, rapporté par la coordinatrice le 30/11 : `dscc-insights`
      lié à `dscc-logs`, plafond 0,2 Go/jour, rétention 30 jours, Cosmos DB Free Tier
      400 RU/s ; coût rapporté 0 EUR (provisoire). Captures à joindre par R3.
- [ ] API Container Apps déployée (E07 validé).
- [ ] Au moins un appel `/predict/batch` visible dans `requests` (sinon la télémétrie
      n'arrive pas et l'alerte ne peut pas se déclencher).
- [ ] **Accord budgétaire explicite** de la coordinatrice pour la règle d'alerte
      (seule ressource facturable ajoutée par R4).
- [ ] Adresse e-mail destinataire choisie et validée par l'équipe (jamais commitée).
- [ ] Extension Azure CLI `scheduled-query` disponible (`az extension add -n scheduled-query`).

## 4. Déroulé (≈ 45 min, à faire en journée pour suivre l'e-mail)

| Étape | Heure (T = début) | Action | Résultat attendu |
|---|---|---|---|
| 0 | T−5 min | Noter l'heure UTC de début. Ouvrir *Monitor → Alertes* et la boîte mail | Aucune alerte active |
| 1 | T | `DSCC_ALERT_APPROVAL=APPROVED-DSCC-ALERT bash infra/observability.sh` (variables : voir README §4) | Message « Observabilité configurée » ; règle visible dans *Alertes → Règles d'alerte* |
| 2 | T+1 min | Capture de la règle (condition, 15 min, groupe d'actions) | Preuve n° 0 (configuration) |
| 3 | T+2 min | `DSCC_ALERT_TEST_APPROVAL=APPROVED-DSCC-SYNTHETIC-ALERT-TEST API_URL=… bash infra/trigger-alert.sh` | 30 × 422 puis 5 × 200 ; taux d'erreur ≈ 86 % sur 35 appels |
| 4 | T+5 à T+10 min | Exécuter la requête d'alerte dans *Application Insights → Journaux* sur `ago(30m)` | Une ligne : `total` = 35, `taux_erreur` ≈ 0,86 (preuve n° 1) |
| 5 | T+15 à T+30 min | Surveiller *Alertes* | État **Fired**, gravité 2 (preuve n° 2) |
| 6 | dans la foulée | Vérifier l'e-mail | E-mail « Fired: Sev2 … dscc-api-errors-latency » (preuve n° 3, adresse masquée) |
| 7 | T+45 min environ | Ne plus envoyer de trafic invalide | Alerte **Resolved** automatiquement au cycle suivant |

Délai à expliquer dans le rapport : ingestion App Insights (2 à 5 min) + attente de la
prochaine évaluation (jusqu'à 15 min). Un délai de 20 à 25 min entre le trafic et
l'e-mail est donc normal.

## 5. Si l'alerte ne part pas

1. La requête de l'étape 4 ne renvoie rien → la télémétrie n'arrive pas :
   vérifier `APPLICATIONINSIGHTS_CONNECTION_STRING` sur l'API et la table `requests`
   (`requests | take 10`). Ne pas relancer le trafic avant d'avoir compris.
2. La requête renvoie une ligne mais pas d'alerte après 35 min → la fenêtre a pu
   tomber entre deux évaluations : relancer **une seule fois** `trigger-alert.sh`.
   Option à discuter avec l'équipe : passer la fenêtre à 30 min en gardant la
   fréquence de 15 min (même prix, plus robuste au délai d'ingestion).
3. Alerte *Fired* mais pas d'e-mail → vérifier le groupe d'actions
   (*Tester le groupe d'actions* dans le portail) et le dossier spam.
4. Plafond de 0,2 Go atteint (Q4c renvoie une ligne) → plus aucune donnée ingérée
   jusqu'au lendemain 00:00 UTC (heure de réinitialisation à vérifier dans
   *Utilisation et coûts estimés*) : reporter E09.

## 6. Coût et nettoyage

- Trafic : 35 requêtes, négligeable. Règle : ≈ 0,50 USD/mois, au prorata.
- Après la soutenance, avec accord de l'équipe : désactiver puis supprimer la règle
  et le groupe d'actions (`az monitor scheduled-query delete`,
  `az monitor action-group delete`) ou laisser le nettoyage global du groupe de
  ressources les retirer.

## 7. Captures à ranger pour le rapport

| N° | Capture | Masquer |
|---|---|---|
| E09-0 | Règle d'alerte (condition + fréquence + groupe d'actions) | ID d'abonnement |
| E09-1 | Résultat de la requête d'alerte avec la requête visible | — |
| E09-2 | Historique des alertes, état *Fired* puis *Resolved* | ID d'abonnement |
| E09-3 | E-mail reçu | Adresse destinataire |
| E09-4 | Sortie console de `trigger-alert.sh` (codes HTTP) | URL de l'API si nécessaire |
