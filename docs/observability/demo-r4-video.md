# Scénario de démonstration R4 — vidéo de 10 minutes (Omar, 6:10–7:40)

Préparé le 01/12/2026. Créneau R4 : **1 min 30** dans la vidéo de 10 min
([plan de présentation](../presentation-plan.md)). Le segment est **pré-enregistré**
à partir de captures et d'une courte capture d'écran vidéo : aucune action Azure en
direct, car le délai normal d'une alerte (20 à 25 min) et les données de facturation
(jusqu'à 72 h) sont incompatibles avec le créneau.

Règle de vérité : chaque plan montre une **preuve réellement capturée**. Si une preuve
manque le jour du tournage, utiliser la colonne « Plan B » et le dire à l'oral.

## 1. Déroulé minuté

| Temps | Écran | Texte à dire (≈ 40 mots / 15 s) | Preuve | Plan B |
|---|---|---|---|---|
| 6:10–6:30 | Dashboard https://stg2cc54655.z28.web.core.windows.net/ connecté à `/api/recent` | « Le dashboard statique interroge l'API toutes les 30 secondes. Je dépose un CSV : sans recharger la page, le nouveau fichier apparaît avec le nombre de clients et la part à risque. » | E06-1 (capture datée avant/après) | Mode « Données simulées » annoncé comme tel (captures du 01/12, 8 → 10 fichiers) |
| 6:30–6:50 | Application Insights → Métriques : `inferred_rows` et `inference_latency_ms` | « L'API exporte en OpenTelemetry deux métriques métier : le nombre de clients prédits et la latence du modèle ONNX. » | capture métriques | Tableau des 4 instruments (README §1) |
| 6:50–7:10 | `dscc-logs` → Journaux : Q1 (graphique) puis Q2 (top 5) | « Trois requêtes KQL : inférences par heure, cinq fichiers les plus lents, codes HTTP. On suit aussi le pipeline : fichiers traités, rejets et messages poison. » | captures Q1, Q2, Q3a (+ Q5c) | Requêtes affichées sans résultat, présentées comme « prêtes » |
| 7:10–7:25 | Monitor → Alertes : `dscc-api-errors-latency` *Fired* puis e-mail (adresses masquées) | « L'alerte métier se déclenche si plus de 20 % d'erreurs ou un p95 au-delà d'une seconde. Déclenchée volontairement avec 30 requêtes invalides : état Fired, e-mail reçu. » | E09-2, E09-3 | Montrer `dscc-input-activity` Fired (e-mail 12:46 UTC) en précisant qu'il s'agit de l'alerte Blob, **pas** d'E09 |
| 7:25–7:40 | Tableau E10 (estimé / observé) + plafond 0,2 Go/jour | « Coût maîtrisé : journaux plafonnés à 0,2 Go par jour, API à zéro réplica au repos, Cosmos gratuit, budget de 4 euros. Coût observé : [valeur] euros au [date], provisoire. » | E10-6, E10-7 | Coût de novembre < 0,01 EUR (socle seul) + budget 4 EUR, explicitement « socle uniquement » |

## 2. Préparation (J−1)

1. Lancer `bash infra/run-kql.sh` et vérifier que Q1, Q2, Q3a renvoient des lignes ;
   capturer avec la requête visible (sans ID d'abonnement).
2. Ouvrir à l'avance les onglets : dashboard, Métriques, Journaux (Q1 prête),
   Alertes (filtre `dscc-api-errors-latency`), Analyse des coûts.
3. `bash infra/cost-snapshot.sh <début> <fin>` le matin du tournage ; reporter le
   total et la date du relevé dans le texte de 7:25.
4. Masquer : ID d'abonnement, adresses e-mail, URL contenant un GUID.
5. Chronométrer une lecture complète : viser 1 min 25 pour garder une marge.

## 3. Questions probables (5 min de questions)

- *Pourquoi une alerte de journaux et pas une alerte de métrique ?* Une seule règle
  combine taux d'erreur, p95 et volume minimal ; 15 min est le palier le moins cher.
- *Pourquoi une fenêtre de 30 min ?* Même prix, et le trafic reste visible sur deux
  évaluations malgré le délai d'ingestion.
- *Comment détecter un fichier bloqué ?* Q5b (traces de passage en file poison après
  5 livraisons) et Q5d (exceptions du worker), plus la longueur de
  `inference-requests-poison`.
- *Que se passe-t-il si le plafond de 0,2 Go est atteint ?* La collecte s'arrête
  jusqu'à la réinitialisation quotidienne, l'application continue ; Q4c le détecte.
- *Pourquoi un coût presque nul ?* Les franchises mensuelles couvrent le volume de la
  démo ; l'estimation les ignorait par prudence. Le coût définitif n'est connu
  qu'après la clôture mensuelle.
