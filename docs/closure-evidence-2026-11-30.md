# Dossier de clôture DSCC — 30 novembre 2026

**ECE Paris · MSc 2 IA · Vidéo collective de 10 minutes maximum, à remettre vendredi 4 décembre au soir ; objectif interne : 2 décembre.** Document de consolidation pour le Word OneDrive et la vidéo. État de travail, non certification de recette.

## 1. Synthèse à intégrer au rapport

Notre projet traite des lots CSV d'attrition télécom via une architecture événementielle Azure : Blob Storage → Event Grid → dispatcher Azure Functions → Storage Queue → worker → FastAPI/ONNX dans Container Apps → résultats Blob et métadonnées Cosmos DB → endpoint recent → dashboard Chart.js. Application Insights et Log Analytics assurent la supervision. L'identité managée et OIDC réduisent la gestion de secrets. L'idempotence porte sur la persistance par nom de blob et ETag ; les appels d'inférence peuvent être répétés.

Le modèle cible est la régression logistique ONNX 1.1.0, avec 19 entrées. Les deux compteurs de tickets sont exclus faute d'antériorité démontrée. Les métriques rapportées par R1 sont AUC 0,8413, F1 0,6136, exactitude 0,7381, contre AUC 0,50 pour la baseline majoritaire. La diffusion externe du classeur, de l’ONNX et de `model/model-1.1.0.joblib` n'est pas autorisée à ce stade ; ne pas publier ou télécharger automatiquement tant que les autorisations correspondantes ne sont pas documentées. Les métriques sont rapportées, non reproduites ici.

## 2. État des preuves

| Périmètre | État au contrôle du 30/11 | Source |
|---|---|---|
| CI candidate ML | 7 tests offline réussis, 4 désélectionnés, Ruff OK | [46452315617](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46452315617), tête d5577f7 |
| CI intégrée candidate | Succès ; publication ignorée | [46452315479](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46452315479) |
| Preuve candidate combinée | 117 tests (preuve historique avant correctif CRLF) = 16 API + 76 pipeline + 2 ONNX E2E + 17 Node + 6 training offline ; pas de recette Azure | [Issue 11](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/11#issuecomment-7278632909) |
| CI main 5e45cf7 | 6 jobs réussis, training échoue à la garde de présence du lot, publish ignoré | [46453960576](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46453960576) |
| Observabilité | #30 fusionnée ; KQL et scénarios documentés, pas encore exécutés en cloud | [PR 30](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/pull/30) |
| Functions | #31 543a8ce approuvée par Omar et fusionnée dans main ; CI main vérifiée | [PR 31](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/pull/31) |
| Entraînement | #18 ouverte ; correctif CRLF appliqué, hash indépendant de l’OS et test offline dédié ; revue indépendante sur d5577f7 et droits en attente | [CI ML 46452315617](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46452315617) |
| Socle Azure | Déploiement du socle rapporté ; les captures et l'inventaire détaillé sont conservés hors des espaces publics | Preuves détaillées à conserver en privé |
| Région et nom Functions | Vérification de disponibilité rapportée ; nom de ressource omis de ce document public | Preuve détaillée à conserver en privé |
| Sécurité Storage | Contrôles d'accès rapportés ; détails par conteneur et identité conservés en privé | Preuve détaillée à conserver en privé |
| Budget | 4 EUR/mois, alertes 20/50/80 % ; estimation historique 2,42 USD, coût réel après provisioning non attesté | infra/cost-readiness-2026-11-27.md |

La propriétaire a communiqué le 30/11 la configuration Actions : AZURE_DEPLOY_ENABLED=false au niveau dépôt et production ; DATASET_USE_APPROVED, MODEL_ARTIFACT_PUBLISH_APPROVED et ENABLE_GHCR absentes des listes fournies. Les conditions explicites == 'true' ne sont donc pas satisfaites pour ces variables dans la configuration communiquée. Le dernier run main a effectivement ignoré publish. Aucun identifiant d'abonnement, tenant, client, secret ou valeur de connexion n'est reproduit ici.

## 3. Contrôles propriétaires autonomes (lecture seule)

Les commandes de vérification propriétaire et les identifiants de ressources sont conservés dans l'espace privé de l'équipe. Ne pas publier de sortie contenant des identifiants, détails d'autorisation ou informations de compte dans le dépôt ou les Issues publics. Seul un résumé expurgé et approuvé peut être partagé.

Les contrôles administratifs et Blob sont validés selon les preuves consignées ; cela n'atteste pas les droits applicatifs/runtime, un traitement E01, ni E09. Ne pas modifier les rôles ni réactiver Shared Key à partir de ce document.

## 4. Séquence de release

1. Fusion #31 réalisée ; vérifier les bindings déployés lors de la recette.
2. R1 a corrigé la sérialisation CRLF explicite de prepare_data.py en conservant le hash épinglé et ajouté un test offline. Obtenir une revue indépendante sur d5577f7 et résoudre les droits (classeur, ONNX, joblib) avant fusion #18, sans désactiver les garde-fous CI.
3. Vérifier la CI du nouveau SHA main : tous les jobs attendus, publication ignorée tant que les droits ne sont pas établis. Ne pas réutiliser l'image historique 1.0.0.
4. Si les droits et la visibilité du package sont autorisés, publier une image SHA-tag et vérifier son digest. Configurer les variables production manquantes à partir des ressources réellement retenues.
5. Exécuter plan-apps avec les paramètres validés et le digest réel, puis inspecter le what-if. Apply-apps et déploiement manuel seulement sur accord de coût et d'exposition temporaire synthétique. Le bootstrap ne doit pas recevoir un digest fictif.
6. Vérifier /health, /version, les trois fonctions, l'origine exacte du dashboard et la connexion Event Grid. Ne publier aucun fichier de données client, aucun secret.
7. Recette E01–E11 : suivre docs/recette-azure.md. E10 commence avant trafic ; commencer par un lot synthétique de deux lignes. Vérifier la persistance avant les scénarios de panne.
8. Finaliser Word, slides et preuves réelles, puis préparer la vidéo collective. Le nettoyage après remise du livrable nécessite une décision distincte.

## 5. Tableau de collecte des preuves

| Capture / contrôle | Attendu | État |
|---|---|---|
| GitHub Actions main | Jobs attendus au vert | En attente #18 |
| ARM dscc-base / inventaire | Succeeded, socle unique | Capture fournie |
| Cosmos | Free Tier, 400 RU/s, plafond 1000 | Capture fournie |
| Storage IAM | lecture trois conteneurs, écriture input lors de E01 | Refus actuel / à régulariser |
| Déploiement applications | digest et révision, /health et /version | Non attesté |
| E01 | lot valide, résultat + Cosmos, <60 s | Non exécuté |
| E02 | rejet sans inférence | Non exécuté |
| E03 | cinq livraisons puis poison | Non exécuté |
| E04/E05 | idempotence / ETags | Non exécuté |
| E06 | dashboard actualisé | Non exécuté |
| E07/E11 | version, trois fonctions, digest | Non exécuté |
| E08 | scale-to-zero | Non exécuté |
| E09 | KQL, alerte et notification | Non exécuté |
| E10 | coûts et sécurité, avant/après | Précontrôles historiques uniquement |

## 6. Dashboard simulé et démonstration (sans release)

Le dashboard est déjà hébergé en mode simulé. Cette preuve concerne la démonstration simulée, pas l'intégration ni l'acceptation de l'application. Les vérifications de surveillance administrative et Blob sont validées séparément ; E01–E11, y compris E09, restent non exécutées. Les tests Node peuvent être exécutés sans télécharger le classeur : `node --test tests/dashboard/test_data.cjs`. Ne pas redistribuer le modèle ni relancer des opérations dépendantes du classeur sans autorisation.

## 7. Trame de la vidéo collective (10 min maximum, français)

| Temps | Contenu / preuve |
|---|---|
| 0:00–0:40 | Problème et objectifs |
| 0:40–1:40 | Architecture et flux, découplage |
| 1:40–3:10 | Modèle 19 features, métriques rapportées, API |
| 3:10–4:40 | ETag, idempotence, 5 livraisons et poison |
| 4:40–6:10 | Azure, Free Tier, OIDC, RBAC, CI |
| 6:10–7:40 | Dashboard, KQL, coûts |
| 7:40–9:15 | Démonstration cloud si autorisée et vérifiée ; sinon mode simulé explicitement |
| 9:15–10:00 | Bilan et limites |

Ne pas présenter une CI candidate comme main verte, un socle comme application déployée, ou une alerte Smart Detection comme E09. Les captures, durées individuelles et résultats cloud manquants doivent être renseignés après observation, jamais inventés. Le dépôt et les Issues #5/#8 sont publics ; conserver les preuves d'autorisation, secrets et détails confidentiels dans un espace privé à accès restreint et n'y publier qu'un état expurgé.

## 8. Addendum du 1er décembre — clôture R1

Ce document reste le relevé daté du 30/11. Depuis, la PR #18 a été fusionnée dans `main` (`9f5882b`) et le [run 46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) est vert avec sept jobs réussis ; `publish` reste ignoré. Les lignes 21 et 70 ci-dessus (« #18 ouverte », « En attente #18 ») décrivent l'état au 30/11 et ne sont plus à citer comme état courant. Aucune autorisation de données/artefact ni aucun digest de release n'existe pour autant ; voir `docs/elias-release-readiness-2026-12-01.md`.
