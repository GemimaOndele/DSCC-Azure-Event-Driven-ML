# DSCC — Apprentissage automatique événementiel sur Azure
## Prédiction de l'attrition des clients télécoms

**ECE Paris — MSc 2 Intelligence artificielle — Distributed Systems and Cloud Computing in AI**
**Équipe :** Gémima ONDELE POUROU, Yaye Aminata DIAGNE, Elias CREMNITER, Omar KRARTI.
**Soutenance :** 2 décembre 2026. **État :** brouillon consolidé, mise à jour R1 du 1er décembre, à intégrer au Word collaboratif OneDrive. Ni PDF final ni recette cloud validée.

## 1. Résumé et objectifs
Nous concevons une chaîne de traitement de fichiers CSV permettant de prédire le risque de départ des clients télécoms. L'architecture découple ingestion, orchestration, inférence, persistance, visualisation et supervision. Elle vise la reproductibilité, les reprises bornées, l'idempotence des résultats, la maîtrise des coûts et la traçabilité. Les tests hors cloud démontrent la faisabilité technique ; la recette sur Azure reste à réaliser.

## 2. Architecture et contrat
```mermaid
flowchart TD
 I[Blob Storage : CSV] --> E[Event Grid]
 E --> D[Dispatcher Azure Functions]
 D -->|Valide| Q[Storage Queue]
 D -->|Invalide| R[Rejet JSON]
 Q --> W[Worker Azure Functions]
 W --> A[FastAPI ONNX / Container Apps]
 A --> W
 W --> O[Blob : résultats immuables]
 W --> C[Cosmos DB / repli Table Storage]
 W -->|Erreur permanente| R
 Q -->|Cinq échecs| P[Poison Queue]
 C --> V[GET /api/recent]
 V --> B[Dashboard]
 A -.-> M[Application Insights / Log Analytics]
 W -.-> M
 M --> L[Alertes et KQL]
```
Le contrat #14, fusionné, définit 19 variables prédictives, customerID comme identifiant et Churn comme cible exclue de l'inférence. Les événements peuvent être livrés plusieurs fois. L'ETag évite de traiter une nouvelle version au titre d'un événement ancien. Une sortie immuable par nom de blob et ETag et la récupération des métadonnées garantissent l'idempotence des résultats persistés, mais n'excluent pas des appels d'inférence concurrents. Le partitionnement Cosmos par /fileName et le repli Table Storage restent à éprouver dans le cloud.

## 3. Données et modèle
Régression logistique, split stratifié 80/20, graine 42, imputation médiane, mise à l'échelle et encodage one-hot. ONNX 1.1.0 : 4 variables numériques et 15 catégorielles. Les deux compteurs de tickets sont exclus car leur disponibilité avant le churn n'est pas établie ; l'ablation ne prouve pas une fuite.

| Indicateur rapporté | 1.1.0 (19 variables) | 1.0.0 historique (21) | Baseline majoritaire |
|---|---:|---:|---:|
| AUC | 0,8413 | 0,9273 | 0,5000 |
| F1 | 0,6136 | 0,7328 | 0 |
| Exactitude | 0,7381 | 0,8318 | 0,7346 |

Matrice de confusion rapportée sur 1 409 lignes : [[747, 288], [81, 293]]. Écart maximal de probabilité ONNX/scikit-learn rapporté : 1,495e-7. Ces chiffres proviennent de #18 et ne constituent pas une nouvelle reproduction indépendante. Après résolution du conflit CI, les **six** contrôles hors dataset sont réussis en CI (`6 passed, 4 deselected`, runs 46419256684 et 46419256738) ; après le correctif CRLF, la sélection passe à sept tests hors dataset (`7 passed, 4 deselected`) et le contrôle local du 30/11 rapporte 11 tests avec classeur déjà préparé. Le 1er/12, sans téléchargement du classeur : Ruff vert, 7 tests ML hors dataset et 16 tests API réussis. La permission d'utiliser le classeur PwC/Forage exact et celle de publier l'artefact dérivé restent à établir ; le retrait des fichiers du tree courant ne règle pas l'historique. Garder DATASET_USE_APPROVED et MODEL_ARTIFACT_PUBLISH_APPROVED désactivés. #18 est désormais fusionnée dans `main` (`9f5882b`) ; cette intégration technique ne lève pas le blocage des droits.

## 4. API et pipeline
API : GET /health, GET /version, POST /predict, POST /predict/batch, GET /metrics. Validation stricte des entrées, rejet HTTP 422 permanent ; réseau, 429 et 5xx transitoires. Le dispatcher contrôle format, taille, colonnes et version ; le worker appelle l'API avec timeouts de 2 s (connexion) et 10 s (lecture). Le host configure maxDequeueCount=5. Les rejets n'exposent pas de valeurs brutes. Le pipeline stocke prédictions et agrégats, puis expose les résultats récents. #27 plafonne RECENT_LIMIT et la réponse /api/recent à 20 pour les configurations positives ; les limites inférieures sont conservées. Le correctif est testé séparément et dans l'aperçu combiné du 28 novembre ; il n'est pas encore fusionné.

## 5. Infrastructure, collaboration et CI/CD
Abonnement Azure for Students retenu : celui de la coordinatrice ; groupe rg-projet-g2cc en France Central. Préparation historique : budget 4 EUR/mois, alertes 20/50/80 %, identité managée fédérée, rôle Contributor limité au groupe pour le déploiement. L'OIDC en lecture seule a réussi (run 45966902708, tentative 2) ; #26 a corrigé le sujet de fédération. Aucun déploiement applicatif n'est attesté.

Cible : Storage LRS, Cosmos Free Tier si éligible (sinon repli explicite), Container Apps Consumption 0,25 vCPU/0,5 Gio, 0–2 réplicas ; Functions Flex Python 3.12 (512 Mio sous réserve de quota), Event Grid, Application Insights et Log Analytics (plafond 0,2 Go/jour). Refaire les vérifications régionales, quotas, Free Tier et what-if avant création. Les accès humains ont été attribués et relus via Entra et RBAC sur le seul groupe ; les connexions individuelles restent à confirmer. Aucun partage de session. Voir docs/azure-access-guide.md.

GitHub Actions : tests et construction Docker, publication GHCR et déploiement sous autorisation explicite. La publication historique 1.0.0 (run 45880950088) n'est pas une release intégrée ni une preuve de déploiement. Les protections de main et de l'environnement production sont distinctes. Ne pas activer les commutateurs de publication/déploiement sans autorisation.

## 6. Dashboard et observabilité
Le dashboard Chart.js consomme /api/recent toutes les 30 s, valide le schéma et conserve les données précédentes en cas d'erreur. Le mode simulé est identifié et activé par défaut si apiBaseUrl est vide. Affichage : fichiers, clients, risque, probabilité pondérée, durée et versions. Les métriques OpenTelemetry, scripts KQL et alertes de #20 sont fusionnés ; les gardes de commandes ont été testées avec des doubles, pas avec Azure. Aucune donnée individuelle dans les captures ou labels.

## 7. Résultats et preuves
| Périmètre | Résultat et lien |
|---|---|
| API #17 | 16 tests, Ruff, Docker et taille <500 Mo : [45961769605](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45961769605) |
| ML #18 | 4 contrôles hors dataset, 4 désélectionnés : [45961524670](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45961524670) |
| Pipeline #21 | 72 tests, Ruff : [45962557654](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45962557654) |
| Aperçu intégré #22 | 111 tests (16 API, 76 pipeline, 2 ONNX, 17 Node), gardes simulées : [46147650653](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650653) |
| Répétition des fusions #22 | 66/66 paires propres : [46147650574](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650574) |
| ONNX/Azurite #22 | 2 + 3 tests : [46147650662](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650662) |
| Correctif #27 | 76 tests pipeline dont 4 nouveaux, Ruff : [46141028861](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46141028861) |
| CI #27 | Succès sur branche, étapes conditionnelles potentiellement ignorées : [46141028906](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46141028906) |
| CI historique de main fce70111 | Échec des gates fichiers training/dashboard/E2E : [45990705903](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45990705903). Run historique, remplacé par le contrôle de main 9de9d5e ci-dessous. |

Les 76 tests pipeline sont inclus dans les 111 de l'aperçu combiné ; l'exécution séparée #27 ne doit pas être additionnée. #29 n'est pas incluse dans cet aperçu. Les tests Azurite concernent Blob/Queue/Table, non Cosmos, Event Grid ou le host Functions réel. Voir le [cahier de recette Azure](recette-azure.md). Restent à prouver : E01–E11, CSV valide sous 60 s, rejet, cinq reprises et poison, idempotence, dashboard réel, KQL/alerte/e-mail, digest/version déployée, scale-to-zero, coûts et nettoyage.

## 8. Coûts
Estimation historique France Central pour sept jours : 2,4169 USD, dont 1 USD de réserve ; scénario plafond logs 5,7289 USD. Ces chiffres ne sont pas un relevé de consommation. Le budget 4 EUR/mois est une alerte, pas un plafond bloquant ; cible interne <5 USD et plafond projet 25 USD. Free Tier Cosmos conditionnel ; confirmer les frais avant provisionnement. Voir infra/cost-readiness-2026-11-27.md. Joindre Cost Analysis daté, devise, écart réel/prévu et preuve de nettoyage après soutenance.

## 9. Organisation et risques
R1 Elias : modèle/API ; R2 Gémima/Aminata : pipeline ; R3 Aminata/Gémima : Azure et CI/CD ; R4 Omar : dashboard, supervision et coûts. Gémima coordonne la livraison. Au checkpoint du 28 novembre, main 9de9d5e contient #19, #14, #15, #17, #20, #21, #23, #24, #25 et #26 fusionnées. PR techniques ouvertes : #18 fd1e6fe, #22 5687bf4, #27 7c669a7, #29 dfa8547 ; #28 documentaire ouverte. Elias a approuvé #19 et #27 le 28 novembre ; #19 est désormais fusionnée (9de9d5e). #22, #28 et #29 attendent des revues sur leurs derniers commits. Omar a notamment approuvé #18 au SHA e7d8272 ; cette approbation technique ne lève ni les droits non établis ni la demande de modifications antérieure. Chaque approbation est liée à un SHA. Les droits, les quotas, les revues humaines et la recette Azure constituent les risques principaux.

## 10. Conclusion provisoire et pièces à compléter
La faisabilité hors cloud est étayée. Le rapport final doit séparer résultats observés, hypothèses et éléments non réalisés. Insérer les captures Azure redigées (abonnement/région/quotas, IAM, déploiement, CSV, rejet/poison, dashboard, KQL/alerte, scale-to-zero, coûts), journal des heures réelles de chacun et preuves de nettoyage. Ne pas inventer d'heures ni de résultats. Le Word OneDrive partagé est le rapport de référence ; ce Markdown sert de source de contenu et de traçabilité. Répétition : 10 min + 5 min de questions.

Historique détaillé des preuves : [registre au 27 novembre](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/blob/fce70111aef1bc62a024c7a20d9913891f5727ef/docs/evidence-register.md). [Registre actualisé](evidence-register.md).

## Point de contrôle du 28 novembre — accès et intégration

La coordinatrice a exécuté dans Azure Cloud Shell les opérations suivantes : abonnement Azure for Students actif, groupe rg-projet-g2cc en francecentral, identification des trois comptes Entra, absence d'attribution individuelle retournée avant modification, création puis relecture de quatre attributions au périmètre du groupe : Aminata Contributor ; Elias Reader ; Omar Reader et Monitoring Contributor. Lien direct du groupe généré pour diffusion interne uniquement. Les captures 03–07 sont conservées pour le Word collaboratif ; aucune adresse électronique, identifiant d'abonnement ou lien contenant cet identifiant ne doit être publié. L'accès effectif de chacun reste à confirmer ; aucun provisionnement applicatif ni coût mesuré n'est attesté par cette opération. Voir [Issue #3, preuve RBAC](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/3#issuecomment-7240106239).

Le nouvel aperçu intégré #22 au SHA 5687bf4 inclut #18 fd1e6fe et #27 7c669a7 : **111 tests** (16 API, 76 pipeline, 2 ONNX, 17 Node), Ruff et gardes simulées réussis, [run 46147650653](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650653). [66/66 paires sans conflit](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650574) et [2 ONNX + 3 Azurite](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650662). Cette preuve remplace le précédent aperçu 107 tests pour le périmètre combiné, mais ne couvre pas la PR documentaire #28 ni les tests cloud. Elias a approuvé #19 ccb406c et #27 7c669a7 ; #19 a ensuite été validée par la coordinatrice et fusionnée dans main. #18 conserve le blocage de droits, malgré le nouveau brouillon d'autorisation. Publication et déploiement restent désactivés.

## Préparation finale du socle Azure — 28 novembre 2026

Le groupe rg-projet-g2cc en France Central contient initialement l'identité dscc-github-mi. Les noms Storage et Cosmos sont disponibles au contrôle. Simulation initiale : 21 Create et 2 Deploy (mode ResourceIdOnly), aucune suppression. L'attribution Contributor existante avait un nom différent de celui calculé par Bicep. Le correctif #29 (dfa8547) réutilise le nom de l'attribution exacte sans suppression ni élargissement des droits ; [CI infrastructure](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46156578446) réussie, dont cinq scénarios simulés.

La propriétaire a exécuté le plan-base corrigé : 20 Create, 1 Modify apparent, 2 NoChange et 0 Delete. L'identité GitHub et sa fédération sont inchangées. Le contrôle ultérieur confirme l'égalité du principalId réel et celui de l'attribution Contributor ; le Modify est compatible avec le bruit de résolution de référence du what-if, sans constituer une garantie d'application. Captures 15 et 21. Le formulaire Cosmos permet de sélectionner la remise Free Tier et de limiter le débit (capture 20) ; aucun compte créé, aucune remise effectivement appliquée à ce stade (état du 28/11 ; voir la mise à jour du 30/11 en fin de document). Le Bicep prévoit 400 RU/s, plafond 1000 RU/s, stockage LRS et logs limités à 0,2 Go/jour. Flex Consumption et Python 3.12 sont disponibles dans la région ; mémoire Flex et capacité des réplicas non vérifiées. Container Apps : ManagedEnvironmentCount 0/1.

Budget du groupe confirmé par CLI : 4 EUR/mois, consommation rapportée 0 EUR au contrôle du 28/11, alertes 20/50/80 % activées (captures 16–17). Ce chiffre est distinct des dépenses globales du compte et peut être différé. Le budget n'est pas un plafond bloquant. Aucun coût final du projet mesuré. Aucune ressource applicative provisionnée ni autorisation de dépense déduite des simulations. Revue indépendante de #29 et approbation explicite du plan/coûts avant apply-base ; quotas et droits modèle avant applications. Les captures restent réservées au rapport interne, identifiants masqués.

## Mise à jour après fusion du dashboard — 28 novembre 2026

La PR #19, tête ccb406c, a été approuvée par Elias et par la coordinatrice sur autorisation explicite, puis fusionnée dans main au commit 9de9d5e. La branche feat/dashboard n'apparaît plus. La [CI de main 46169842338](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46169842338) confirme les jobs dashboard, API, pipeline, observabilité et lint réussis. Les deux échecs restants sont les gardes exigeant les fichiers training et tests d'intégration sur main (PR #18 et #22 ouvertes) ; publication ignorée. L'Issue #9 demeure ouverte pour la recette Azure réelle. Cinq PR restent ouvertes : #18, #22, #27, #28 et #29. L'aperçu 111 tests/66 paires est une preuve du snapshot #22 5687bf4, non une nouvelle CI de main. #27 approuvée indépendamment ; #29 attend sa revue ; déploiement non exécuté. Le rapport Word partagé demeure la référence.

## Contribution R1 — Elias CREMNITER (30 novembre 2026)

### Provenance et prétraitement
Le classeur du cas n'est pas redistribué dans l'arbre courant. `model/prepare_data.py` le récupère depuis la source publique épinglée par SHA-256, vérifie l'empreinte, écrit un CSV local ignoré par Git et un manifeste de provenance. Depuis la revue du 29/11, un CSV déjà présent n'est plus accepté aveuglément : colonnes, 7 043 lignes, empreinte épinglée du CSV préparé et manifeste doivent concorder, sinon l'entraînement échoue. Le 30/11, à la suite de la revue d'Omar, l'écriture du CSV force `lineterminator="\r\n"` : le hash préparé `432ad437…` est identique sous Windows, Linux et macOS et ne dépend plus de `os.linesep` (le défaut pandas produisait `003990af…` sur un runner Linux). Un test hors dataset simule un système POSIX et vérifie les octets CRLF et le manifeste ; la sélection CI passe à sept tests hors dataset. Le split stratifié 80/20 (graine 42, 1 409 lignes de test) est généré localement ; la médiane, le `StandardScaler` et le `OneHotEncoder(handle_unknown='ignore')` sont appris sur l'entraînement uniquement.

### Retrait des deux variables et modèle à 19 entrées
`numAdminTickets` et `numTechTickets` sont conservés dans le classeur source mais exclus du modèle : leur disponibilité avant `Churn` n'est pas documentée, donc on ne peut pas exclure une fuite temporelle. Le modèle livré est `1.1.0` (ONNX blob `09ee933f…`, 19 entrées : 4 numériques et 15 catégorielles). `customerID` est un identifiant, jamais une entrée ; `Churn` est la cible, jamais envoyée à l'API. Le modèle `1.0.0` à 21 entrées reste uniquement une référence historique/ablation.

### Métriques et baseline
Sur le split retenu : AUC 0,8413, F1 0,6136, accuracy 0,7381, matrice `[[747, 288], [81, 293]]`. La baseline `most_frequent` donne AUC 0,5000, F1 0 et accuracy 0,7346. L'écart d'accuracy avec la baseline est faible : il s'agit d'une démonstration pédagogique, pas d'un résultat production. Le benchmark CPU hors HTTP et hors Azure mesure 0,190 ms en moyenne et 0,203 ms en p95 pour 100 lignes sur la machine locale, sous le critère « < 1 s » ; la latence HTTP/cloud n'est pas encore mesurée.

### Preuves et limites
La tête corrigée `2d566c0` de #18 a [CI ML 46419256684](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419256684) et [CI intégrée 46419256738](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419256738) vertes : Ruff et six tests hors dataset, dont les deux tests de provenance du CSV ; quatre tests dépendant du classeur désélectionnés. Après le correctif CRLF du 30/11, [CI ML 46451774126](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451774126) / [CI intégrée 46451793917](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451793917) sont vertes sur la tête `d072197` (7 passed, 4 deselected, `publish` ignoré) et 11 tests locaux sont rapportés avec classeur déjà préparé. Le conflit de fusion sur `ci-ml.yml` est résolu et la sélection du job `training` de `ci.yml` est alignée. La PR #22 a été fusionnée séparément (`01b3753`), puis la PR #18 (`9f5882b`) ; la [CI de main 46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) est verte avec sept jobs réussis et `publish` ignoré. Le 1er/12, contrôle local sans classeur : Ruff vert, 7 tests ML hors dataset, 16 tests API. Aucune publication GHCR finale, aucun digest validé, aucun déploiement, aucune recette Azure E01–E11 et aucune autorisation de diffusion de l'artefact ne sont revendiqués.

## Socle Azure provisionné et périmètre non encore exécuté — 30 novembre 2026

La coordinatrice a rapporté le 30/11 le provisionnement du **socle** dans `rg-projet-g2cc` (France Central) : `dscc-insights` lié à `dscc-logs`, plafond de 0,2 Go/jour et rétention de 30 jours, Cosmos DB en **Free Tier à 400 RU/s partagés**, coût rapporté à 0 EUR à ce stade (chiffre provisoire, pas un relevé définitif). Les attributions RBAC ont été créées puis relues : Aminata Contributor, Elias Reader, Omar Reader et Monitoring Contributor au périmètre du groupe (28/11) ; l'identité managée GitHub `dscc-github-mi` et l'égalité de son principalId avec l'attribution Contributor ont été vérifiées après le correctif #29. Ces vérifications portent sur les rôles attribués ; la connexion effective de chaque membre et les droits d'accès aux données restent à confirmer.

Ce socle ne doit **pas** être présenté comme un déploiement applicatif. L'API Container Apps, les Functions (dispatcher et worker), Event Grid, le dashboard public et la règle d'alerte ne sont pas déployés ni activés. Le [cahier de recette E01–E11](recette-azure.md) reste **non exécuté** : ni CSV synthétique traité en moins de 60 s, ni rejet/poison/cinq reprises, ni idempotence sous concurrence, ni dashboard alimenté par des données réelles, ni requêtes KQL et alerte e-mail sur télémétrie réelle, ni digest/version déployée, ni scale-to-zero, ni coût final et nettoyage. Les captures du socle restent internes et les identifiants masqués ; les preuves R3 sont à joindre au Word collaboratif.

Le [run 46443285907](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46443285907) après la fusion #30 (`5fa01c5`) échouait **uniquement** au prérequis `training` (lot #18 non encore intégré). Ce constat est historique : après la fusion #18 (`9f5882b`), le [run 46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) est vert sur `main`, `publish` restant ignoré. Une CI verte ne prouve ni la recette cloud ni une autorisation de diffusion.

Réserves inchangées au 1er décembre : l'usage pédagogique du classeur est confirmé, mais sa diffusion externe et celle des artefacts dérivés — y compris `model/model-1.1.0.joblib` — ne sont pas autorisées par écrit. `DATASET_USE_APPROVED`, `MODEL_ARTIFACT_PUBLISH_APPROVED` et les commutateurs de déploiement restent désactivés ; aucun digest de release n'est disponible. La publication envisagée est GHCR privé, sans changement de visibilité, et le digest sera transmis dans les issues #5/#8 après autorisation (`docs/elias-release-readiness-2026-12-01.md`).
