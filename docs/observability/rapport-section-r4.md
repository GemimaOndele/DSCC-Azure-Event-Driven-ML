# Brouillon — Section « Dashboard, observabilité et coûts » (R4, Omar)

Texte source à reporter dans le rapport Word partagé (le Word reste la référence).
Les passages entre crochets `[…]` sont à compléter **uniquement** avec des résultats
réellement observés sur Azure. Ne rien affirmer qui n'a pas été capturé.

---

## X. Dashboard, observabilité et maîtrise des coûts

### X.1 Dashboard

Le dashboard statique (`web/`, Chart.js) interroge l'endpoint `/api/recent` toutes
les 30 secondes. Il valide le schéma de la réponse, conserve les dernières données
valides en cas d'erreur réseau et signale clairement le mode simulé lorsque
`apiBaseUrl` est vide. Il affiche, par fichier traité : le nombre de clients, la
part de clients à risque, la probabilité moyenne pondérée, la durée de traitement et
les versions du modèle. Aucune donnée individuelle n'apparaît dans les graphiques.

Recette E06 : [heure UTC du dépôt], [heure UTC d'apparition dans le dashboard],
[délai observé ≤ 30 s + temps de traitement]. Capture : [E06-1].

### X.2 Instrumentation OpenTelemetry

L'API FastAPI utilise la distribution `azure-monitor-opentelemetry`, configurée au
chargement du module (avant la création de l'application) afin que les requêtes HTTP
soient bien tracées. Quatre instruments personnalisés sont exportés vers
Application Insights :

| Métrique | Type | Rôle |
|---|---|---|
| `inferred_rows` | compteur | nombre de clients prédits (métrique exigée n° 1) |
| `inference_latency_ms` | histogramme | latence d'exécution du modèle ONNX (métrique exigée n° 2) |
| `inference_requests` | compteur | appels de prédiction réussis |
| `inference_errors` | compteur | rejets par motif (`validation`, `too_large`, `model_error`, `model_not_loaded`) |

Choix justifiés : dimensions à faible cardinalité (le nom de fichier n'est jamais une
dimension de métrique, il est attaché à la trace de requête via l'en-tête
`X-DSCC-Blob`) ; exclusion de `/health` pour ne pas consommer le quota de journaux
avec les sondes ; compteurs `/metrics` en mémoire seulement indicatifs, car remis à
zéro à chaque mise à l'échelle jusqu'à zéro.

Limite connue : la Function App n'exporte pas encore ses journaux structurés en
OpenTelemetry (`host.json` sans `telemetryMode`). Les trois requêtes exigées reposent
donc sur la télémétrie de l'API. Le pipeline est suivi en complément avec la
journalisation classique du host Functions (Q5 : exécutions et échecs par fonction,
messages poison, débit et rejets), qui s'appuie sur le texte des messages.

### X.3 Requêtes KQL

| Requête | Question | Résultat observé |
|---|---|---|
| Q1 | Combien d'inférences par heure (clients prédits et appels) ? + latence moyenne (Q1b) | [capture + chiffres] |
| Q2 | Quels sont les 5 fichiers les plus lents ? | [capture] |
| Q3 | Quelle est la répartition des codes HTTP et des erreurs par motif ? p95 (Q3c) | [capture] |

Les requêtes sont versionnées dans `docs/observability/kql/`. [Commentaire d'analyse :
volume, latence p95, part d'erreurs.]

### X.4 Alerte (scénario E09)

Une alerte de recherche dans les journaux (`dscc-api-errors-latency`, gravité 2),
portée sur l'espace Log Analytics `dscc-logs` et évaluée toutes les 15 minutes sur une
fenêtre de 30 minutes, se déclenche si, sur au moins 10 appels de prédiction, le taux
d'erreur dépasse 20 % ou la latence p95 dépasse 1 seconde. Elle notifie l'équipe par
e-mail via le groupe d'actions existant `dscc-admin-notifications`. Elle est distincte
des alertes d'exploitation déjà en service (journal d'activité, Smart Detection et
`dscc-input-activity` sur les dépôts de fichiers, gravité 4). La fréquence de 15 minutes est la moins chère
(≈ 0,50 USD par mois). Le seuil minimal de 10 appels évite les faux positifs.

Déclenchement contrôlé : 30 requêtes invalides (HTTP 422, sans donnée client) puis
5 requêtes valides, soit un taux d'erreur d'environ 86 %. [Heure du trafic],
[heure de l'état Fired], [heure de réception de l'e-mail], [heure de Resolved].
Captures : [E09-0 à E09-3].

### X.5 Coûts (scénario E10)

Estimation préalable sur 7 jours en France Central : 1,42 USD de postes chiffrés et
1 USD de réserve, soit 2,42 USD ; 5,73 USD dans le cas où le plafond de journaux est
atteint chaque jour. Cette estimation ignore volontairement les franchises
mensuelles gratuites. Garde-fous : Log Analytics plafonné à 0,2 Go par jour,
rétention 30 jours, API à zéro réplica au repos, Functions Flex sans instance
toujours prête, Cosmos DB en Free Tier (400 RU/s partagés), budget de 4 EUR par mois
avec alertes à 20, 50 et 80 %.

Méthode : comparaison, service par service, du volume estimé, du volume réellement
mesuré (métriques Azure Monitor, table `Usage`) et du coût imputé dans Cost
Management, relevé 48 h après la recette en raison du délai de facturation.

[Tableau E10 rempli.] [Conclusion : écart total, principale source d'écart.]

---

# Plan de démonstration et slides (créneau 6:10–7:40, 1 min 30)

Version minutée et détaillée du 01/12 : [`demo-r4-video.md`](demo-r4-video.md).

## Slides (3 au maximum)

1. **Dashboard** — capture du dashboard sur données réelles, badge « données Azure »
   visible, actualisation 30 s. Une phrase : « Le dashboard lit /api/recent, jamais
   les données individuelles. »
2. **Observabilité** — schéma API → OpenTelemetry → Application Insights → KQL /
   alerte ; les deux métriques exigées ; une capture Q1 (graphique) et la règle
   d'alerte. Puis capture *Fired* + e-mail (adresse masquée).
3. **Coûts** — tableau estimé / observé (E10), plafond 0,2 Go/jour, scale-to-zero ;
   message : « coût maîtrisé et explicable poste par poste ».

## Démonstration en direct (si Azure disponible)

| Temps | Action | Plan B si Azure indisponible |
|---|---|---|
| 0:00–0:30 | Montrer le dashboard qui se rafraîchit après le dépôt du CSV de démo (E01/E06) | Capture E06 + mode simulé annoncé comme tel |
| 0:30–1:00 | Lancer Q1 dans App Insights (requête déjà ouverte dans un onglet) | Capture Q1 |
| 1:00–1:30 | Montrer l'historique de l'alerte *Fired* et le tableau des coûts | Captures E09-2 et E10-6 |

Ne pas déclencher l'alerte en direct : le délai normal de 20 à 25 minutes est
incompatible avec le créneau. Préparer les onglets portail à l'avance.

## Questions probables

- *Pourquoi une alerte de journaux plutôt qu'une alerte de métrique ?* Elle combine
  taux d'erreur et p95 dans une seule règle ; 15 min est le palier le moins cher.
- *Que se passe-t-il si le plafond de 0,2 Go est atteint ?* La collecte s'arrête
  jusqu'à la réinitialisation quotidienne ; l'application continue de fonctionner,
  seule la supervision est aveugle. Q4c permet de le détecter.
- *Pourquoi le coût observé est-il proche de zéro ?* Les franchises mensuelles
  couvrent le volume de la démonstration ; l'estimation les ignorait par prudence.
