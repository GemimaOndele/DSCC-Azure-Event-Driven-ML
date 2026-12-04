# Registre des preuves et journal d'équipe — Issue #12
**Point de contrôle : 28 novembre 2026.** Les durées individuelles doivent être renseignées par les membres eux-mêmes (cible pédagogique : 12 h/personne). Le Word OneDrive partagé est le rapport de référence. Aucun temps déduit des durées CI.

## Historique vérifiable
Le registre antérieur complet reste accessible dans [le snapshot main fce70111](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/blob/fce70111aef1bc62a024c7a20d9913891f5727ef/docs/evidence-register.md), y compris les essais historiques à 21 variables et les incidents de répétition des fusions. Ces résultats ne sont pas les preuves du modèle 1.1.0.

| Date | Périmètre | Preuve / résultat |
|---|---|---|
| 24/11 | #15 guide Azure d'Aminata | Fusion fae1d19 |
| 27/11 | #24 infrastructure | Fusion e56f77c, compilation et gardes, sans déploiement |
| 27/11 | OIDC | Premier essai AADSTS700213 ; [tentative 2 réussie](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45966902708/attempts/2) en lecture seule |
| 27/11 | #26 | Correctif sujet OIDC a3f5b233, CI 45970191053, fusion c67bafc |
| 27/11 | #14 contrat 19 variables | Fusion 3e298c1 |
| 27/11 | #17 API | Fusion 1357387 ; 16 tests, Ruff et Docker [45961769605](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45961769605) |
| 27/11 | #18 modèle | e7d8272, 4 tests hors dataset, 4 désélectionnés [45961524670](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45961524670), droits non établis |
| 27/11 | #21 pipeline | Fusion 0f2d4f2 ; 72 tests [45962557654](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45962557654) |
| 27/11 | #23 CI/CD | Fusion b519575 ; gate dynamique historique 107 tests, image 100599122 octets [45964640260](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45964640260) |
| 27/11 | #20 supervision | Fusion b437f62 ; gardes simulées, alertes Azure non prouvées |
| 27/11 | #25 rapport initial | Fusion fce70111 |
| 27/11 | CI main fce70111 | [45990705903](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/45990705903) : échec des gates de présence des composants ML/dashboard/E2E ; preuve historique de ce SHA, pas de nouveau run main vérifié |

## Contrôles du 28 novembre
| Périmètre | SHA et résultats vérifiés |
|---|---|
| #19 dashboard | ccb406c ; 17 tests Node dans l'aperçu intégré |
| #22 intégration séquentielle | 13f1b75 ; 107 tests (16 API, 72 pipeline, 2 ONNX, 17 Node), Ruff et gardes simulées [46140778592](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46140778592) |
| #22 fusions | 55/55 paires propres [46140778562](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46140778562) |
| #22 ONNX/Azurite | 2 + 3 tests [46140778585](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46140778585) |
| #27 plafonnement RECENT_LIMIT | 7c669a7 ; 76 tests, dont 4 supplémentaires, Ruff [46141028861](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46141028861) |
| #27 CI intégrée | Succès sur branche avec étapes conditionnelles potentiellement ignorées [46141028906](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46141028906) |

#27 est hors du snapshot des 107 tests ; une nouvelle preuve combinée est nécessaire. Le 28/11, Elias a commenté #18, #19, #22, #27 et #28 sans approbation formelle. L'approbation d'Omar sur #18 e7d8272 ne lève pas les réserves de droits ni la demande de modifications antérieure. Ne pas extrapoler une validation d'un SHA à un autre.

## Journal et recette
Pour chaque séance : date UTC, membre, durée réelle, issue/PR, SHA, environnement, test, attendu/observé, preuve, incident et correction. Pour Azure : IAM, quotas, Free Tier, what-if, déploiement/version, E01–E11, KQL/alerte, coût réel et nettoyage. Ne pas publier de secrets, données brutes ou identifiants sensibles. Aucune recette cloud complète ni coût mesuré attestés. Les champs natifs de GitHub Projects restent non vérifiés.

## Point de contrôle du 28 novembre — accès et intégration

La coordinatrice a rapporté des vérifications administratives d'accès dans Azure. Les identifiants de ressources, attributions nominatives, captures complètes et preuves d'autorisation ne sont pas reproduits dans ce dépôt public et doivent rester dans un espace privé à accès restreint. Seul un résumé expurgé et approuvé peut être diffusé publiquement. Ces contrôles ne prouvent aucun provisionnement applicatif ni la recette cloud.

Le nouvel aperçu intégré #22 au SHA 5687bf4 inclut #18 fd1e6fe et #27 7c669a7 : **111 tests** (16 API, 76 pipeline, 2 ONNX, 17 Node), Ruff et gardes simulées réussis, [run 46147650653](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650653). [66/66 paires sans conflit](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650574) et [2 ONNX + 3 Azurite](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46147650662). Cette preuve remplace le précédent aperçu 107 tests pour le périmètre combiné, mais ne couvre pas la PR documentaire #28 ni les tests cloud. Elias a approuvé #19 ccb406c et #27 7c669a7 ; #19 a ensuite été fusionnée dans main. #18 conserve le blocage de droits, malgré le nouveau brouillon d'autorisation. Publication et déploiement restent désactivés.

## Préparation finale du socle Azure — 28 novembre 2026

Le correctif #29 (dfa8547) a ajusté la référence RBAC dans Bicep sans élargir les droits ; [CI infrastructure](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46156578446) réussie, dont cinq scénarios simulés. Les identifiants de ressources et pièces justificatives d'accès ne sont pas publiés dans ce registre public.

La propriétaire a exécuté le plan-base corrigé : 20 Create, 1 Modify apparent, 2 NoChange et 0 Delete. La fédération et la référence d'autorisation ont été vérifiées ; le Modify apparent ne constitue pas une garantie d'application. Les captures complètes et détails d'identité restent dans un espace privé. Les contrôles de configuration et coûts ne prouvent ni le déploiement applicatif ni la recette cloud.

Budget et alertes de coûts rapportés au contrôle du 28/11 ; le montant indiqué n'est pas un plafond bloquant ni un coût final mesuré. Aucune ressource applicative ni autorisation de dépense ne se déduit des simulations. Les détails et captures complètes de compte sont conservés dans un espace privé ; le dépôt public ne contient que des éléments expurgés.

## Mise à jour après fusion du dashboard — 28 novembre 2026

La PR #19, tête ccb406c, a été approuvée par Elias et par la coordinatrice sur autorisation explicite, puis fusionnée dans main au commit 9de9d5e. La branche feat/dashboard n'apparaît plus. La [CI de main 46169842338](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46169842338) confirme les jobs dashboard, API, pipeline, observabilité et lint réussis. Les deux échecs restants sont les gardes exigeant les fichiers training et tests d'intégration sur main (PR #18 et #22 ouvertes) ; publication ignorée. L'Issue #9 demeure ouverte pour la recette Azure réelle. Cinq PR restent ouvertes : #18, #22, #27, #28 et #29. L'aperçu 111 tests/66 paires est une preuve du snapshot #22 5687bf4, non une nouvelle CI de main. #27 approuvée indépendamment ; #29 attend sa revue ; déploiement non exécuté. Le rapport Word partagé demeure la référence.

## Point de contrôle du 30 novembre — R1 et intégration

| Date | Périmètre | SHA et résultats vérifiés |
|---|---|---|
| 30/11 | #18 conflit `ci-ml.yml` | Résolution sur `feat/ml-training` en conservant les deux tests de provenance du CSV ; sélection alignée dans le job `training` de `ci.yml` |
| 30/11 | #18 CI composante | Tête `2d566c0`, [46419256684](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419256684) : Ruff vert, **6 passed / 4 deselected** |
| 30/11 | #18 CI intégrée | Tête `2d566c0`, [46419256738](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419256738) : `training` vert (6/4), `api`, `pipeline`, `integration`, `dashboard`, `observability`, `workflow-lint` verts ; `publish` ignoré |
| 30/11 | #22 fusion indépendante | [Merge commit `01b3753`](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/commit/01b3753635a62d94bd09fd9cdd53f6d721e7c81c) ; trois approbations, CI propre, aucun test Azure exécuté |
| 30/11 | Issue #2 | Confirmation technique R1 du contrat à 19 variables publiée ([commentaire 7278512802](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/2#issuecomment-7278512802)) ; validation collective et recette cloud toujours pendantes |

### Journal Elias — 30/11/2026
- Périmètre : résolution du conflit #18 avec `main`, garde des deux tests de provenance du CSV, alignement de la sélection CI intégrée, preuves et documentation R1.
- SHA : branche `feat/ml-training` `2d566c0` ; `main` `01b3753` après fusion indépendante de #22.
- Environnement : CI Ubuntu/Python 3.12 (pytest 8.3.4, Ruff 0.9.10) et local Windows/Python 3.12.10.
- Attendu/observé : six tests hors dataset et Ruff verts en CI ; `6 passed, 4 deselected` ; local 10 tests réussis ; aucun téléchargement dataset en CI, `publish` ignoré.
- Incident/correction : conflit d'ajout sur `.github/workflows/ci-ml.yml` dû à l'évolution parallèle de `main` ; résolu en gardant la sélection à six tests, sans toucher au contrat ni à l'ONNX.
- Durée réelle : à renseigner par Elias dans le Word collaboratif (non déduite des durées CI). Droits et recette Azure non levés ; publication/déploiement non exécutés.

### Suite du 30 novembre — correctif CRLF et fusion #30

| Date | Périmètre | SHA et résultats vérifiés |
|---|---|---|
| 30/11 | #18 revue d'Omar | `0cb0b9e` approuvé, avec un point non bloquant : défaut `os.linesep` dans `to_csv` → hash `003990af…` sous Linux au lieu de `432ad437…` |
| 30/11 | #18 correctif CRLF | `lineterminator="\r\n"` explicite + test hors dataset simulant `os.linesep = "\n"` ; local `11 passed`, `ruff check model` vert, sélection CI portée à sept tests hors dataset |
| 30/11 | Fusion #30 dans `main` | [Merge `5fa01c5`](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/commit/5fa01c5fb4932523e55528d9628e0f0ab6a7b7e6) : socle Azure rapporté le 30/11 (Free Tier 400 RU/s, RBAC relus), recette E01–E11 et déploiement applicatif toujours non exécutés |
| 30/11 | CI de `main` | [Run 46443285907](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46443285907) : échec uniquement au prérequis `training` (lot #18 non intégré) ; six autres jobs réussis, `publish` ignoré |
| 30/11 | #18 CI après CRLF | Tête `d072197`, [46451774126](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451774126) et [46451793717](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451793717) : `training-tests` vert, Ruff vert, **7 passed / 4 deselected** ; [46451793917](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451793917) intégrée : tous les jobs verts, `publish` ignoré, `mergeable: clean` |

Réserves inchangées : `DATASET_USE_APPROVED` et `MODEL_ARTIFACT_PUBLISH_APPROVED` désactivés ; droits de diffusion du `model-1.1.0.joblib` à résoudre avant toute publication. Aucune validation Azure, aucune publication ni déploiement revendiqués.

### Point de contrôle du 1er décembre — R1

| Périmètre | Résultat vérifié |
|---|---|
| Fusion #18 et CI `main` | `origin/main` `9f5882b` ; [run 46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) **success**, sept jobs verts, `publish` ignoré |
| Variables GitHub | `gh api repos/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/variables` : seul `AZURE_DEPLOY_ENABLED=false` ; `ENABLE_GHCR` et `MODEL_ARTIFACT_PUBLISH_APPROVED` absentes |
| Contrôles locaux R1 (Python 3.12.10) | `ruff check model api` vert ; ML **7 passed / 4 deselected** sans téléchargement ; API **16 passed** ; benchmark ONNX 1 ligne 0,1086 ms / p95 0,1165 ms, 100 lignes 0,2934 ms / p95 0,3348 ms |
| Droits | Aucune autorisation écrite reçue ; trois portées distinctes toujours ouvertes ; garde-fous maintenus désactivés |
| GHCR | Package existant vérifié publiquement lisible ; aucun digest de release et aucune nouvelle publication. Visibilité cible à décider et vérifier avant toute publication |
| Dashboard / surveillance | Dashboard hébergé en mode simulé ; vérifications administratives et Blob validées. Ces éléments ne valent pas recette applicative ; E01–E11 et E09 non exécutés |
| Durée réelle Elias | À renseigner par Elias dans le Word collaboratif (non déduite des durées CI) |

Détail, commandes et fiche digest historiques R1 : `docs/elias-release-readiness-2026-12-01.md`. Le test `test_clean_environment_fetches_and_prepares_pinned_source` télécharge réellement le classeur DSCC : il ne doit pas être lancé sans autorisation.

## Point de contrôle du 2 décembre — modèle IBM 1.2.0

| Périmètre | SHA / résultat vérifié |
|---|---|
| Provenance IBM | Source épinglée au commit `d5371f5d83a446ad5673cbcca3b814b926491f8a`, SHA-256 `16320c9c…e3055e91`, Git blob `3de7a612…`; jeu non commité, 19 entrées conservées |
| Métriques | CI IBM [46839266250](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46839266250) : ROC-AUC 0,8413, F1 0,6136, accuracy 0,7381, baseline AUC 0,5, parité sklearn/ONNX max `1,4946e-7` |
| API / Docker candidate | Même run : test pipeline, build, garde <500 Mo et smoke `/health`, `/version`, `/predict` réussis ; image candidate non publiée par ce job |
| Publication privée | Run [46768403285](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46768403285) : tags `1.2.0` et `sha-dce4f4c…` poussés au digest commun `sha256:8a4b5614…`; job a échoué après les pushes, avant artefact de preuve. Run [46768508056](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46768508056) : refus de réécriture des tags |
| Déploiement / version API | Run [46863034290](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46863034290) réussi ; reçu `/version` `1.2.0+dce4f4c7822d`, modèle `1.2.0` |
| Droits / limites | Apache-2.0 IBM consigné séparément du classeur DSCC et des artefacts historiques 1.1.0 ; voir [`ibm-1.2.0-release-evidence.md`](ibm-1.2.0-release-evidence.md). Le texte Apache n'est pas embarqué dans l'image publiée ; la référence exacte de décision n'est pas reproduite dans le dépôt et doit être vérifiée dans l'espace autorisé. |
