# Dossier de clôture DSCC — 30 novembre 2026

**ECE Paris · MSc 2 IA · Soutenance du 2 décembre.** Document de consolidation pour le Word OneDrive et la présentation. État de travail, non certification de recette.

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
| Socle Azure | Déploiement dscc-base Succeeded, 30/11 13:58:57 UTC, Free Tier true, 400 RU/s, 5 conteneurs privés, 2 queues ; captures Cloud Shell transmises par la propriétaire | [Issue 7](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/7) |
| Région et nom Functions | France Central ; nom dscc-g2cc-functions-20261126 disponible au contrôle, pas réservé | [Issue 7](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/7#issuecomment-7281788649) |
| Sécurité Storage | Refus Entra sur input/output/rejected rapporté par la coordinatrice ; correction personnelle à vérifier | [Issue 12](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/12#issuecomment-7282777346) |
| Budget | 4 EUR/mois, alertes 20/50/80 % ; estimation historique 2,42 USD, coût réel après provisioning non attesté | infra/cost-readiness-2026-11-27.md |

La propriétaire a communiqué le 30/11 la configuration Actions : AZURE_DEPLOY_ENABLED=false au niveau dépôt et production ; DATASET_USE_APPROVED, MODEL_ARTIFACT_PUBLISH_APPROVED et ENABLE_GHCR absentes des listes fournies. Les conditions explicites == 'true' ne sont donc pas satisfaites pour ces variables dans la configuration communiquée. Le dernier run main a effectivement ignoré publish. Aucun identifiant d'abonnement, tenant, client, secret ou valeur de connexion n'est reproduit ici.

## 3. Contrôles propriétaires autonomes (lecture seule)

Depuis Cloud Shell dans l'abonnement retenu, utiliser :

```bash
(
set -euo pipefail
RG=rg-projet-g2cc
ST=stg2cc54655
az deployment group show -g "$RG" -n dscc-base --query properties.provisioningState -o tsv
az resource list -g "$RG" --query '[].{Name:name,Type:type,Location:location}' -o table
az storage account show -g "$RG" -n "$ST" --query '{sku:sku.name,https:enableHttpsTrafficOnly,tls:minimumTlsVersion,sharedKey:allowSharedKeyAccess,publicBlob:allowBlobPublicAccess}' -o table
az cosmosdb list -g "$RG" --query '[].{name:name,free:enableFreeTier,localAuthDisabled:disableLocalAuth,limit:capacity.totalThroughputLimit}' -o table
az monitor log-analytics workspace show -g "$RG" -n dscc-logs --query '{retention:retentionInDays,dailyQuota:workspaceCapping.dailyQuotaGb}' -o table
for C in input output rejected; do
  if az storage blob list --account-name "$ST" --container-name "$C" --auth-mode login --num-results 1 --query 'length(@)' -o tsv; then
    echo "$C : lecture OK"
  else
    echo "$C : accès à régulariser"
  fi
done
)
```

Si les rôles sont absents, la propriétaire habilitée attribue Storage Blob Data Contributor au seul input et Storage Blob Data Reader à output/rejected, puis re-teste. Ne pas réactiver Shared Key. Le rôle sur input n'implique pas un test d'écriture déjà réussi. Les identités runtime ne sont pas les comptes humains. Les quotas de calcul effectifs restent à confirmer.

## 4. Séquence de release

1. Fusion #31 réalisée ; vérifier les bindings déployés lors de la recette.
2. R1 a corrigé la sérialisation CRLF explicite de prepare_data.py en conservant le hash épinglé et ajouté un test offline. Obtenir une revue indépendante sur d5577f7 et résoudre les droits (classeur, ONNX, joblib) avant fusion #18, sans désactiver les garde-fous CI.
3. Vérifier la CI du nouveau SHA main : tous les jobs attendus, publication ignorée tant que les droits ne sont pas établis. Ne pas réutiliser l'image historique 1.0.0.
4. Si les droits et la visibilité du package sont autorisés, publier une image SHA-tag et vérifier son digest. Configurer les variables production manquantes à partir des ressources réellement retenues.
5. Exécuter plan-apps avec les paramètres validés et le digest réel, puis inspecter le what-if. Apply-apps et déploiement manuel seulement sur accord de coût et d'exposition temporaire synthétique. Le bootstrap ne doit pas recevoir un digest fictif.
6. Vérifier /health, /version, les trois fonctions, l'origine exacte du dashboard et la connexion Event Grid. Ne publier aucun fichier de données client, aucun secret.
7. Recette E01–E11 : suivre docs/recette-azure.md. E10 commence avant trafic ; commencer par un lot synthétique de deux lignes. Vérifier la persistance avant les scénarios de panne.
8. Finaliser Word, slides et preuves réelles, puis répéter. Le nettoyage après soutenance nécessite une décision distincte.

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

## 6. Démonstration de secours (si release non autorisée)

Sur le dépôt local, le dashboard peut être présenté indépendamment du modèle, avec données fictives et badge simulé : `python -m http.server 8090 --bind 127.0.0.1 --directory web`, puis ouvrir http://127.0.0.1:8090/?mock=1. Les tests Node peuvent être exécutés sans télécharger le classeur : `node --test tests/dashboard/test_data.cjs`. Présenter le schéma, les gardes CI et les preuves déjà autorisées, sans redistribuer le modèle ou relancer des opérations dépendantes du classeur non autorisées. Cette démonstration n'est pas la recette Azure.

## 7. Trame de soutenance (10 min, français)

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

Ne pas présenter une CI candidate comme main verte, un socle comme application déployée, ou une alerte Smart Detection comme E09. Les captures, durées individuelles et résultats cloud manquants doivent être renseignés après observation, jamais inventés.

## 8. Addendum du 1er décembre — clôture R1

Ce document reste le relevé daté du 30/11. Depuis, la PR #18 a été fusionnée dans `main` (`9f5882b`) et le [run 46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) est vert avec sept jobs réussis ; `publish` reste ignoré. Les lignes 21 et 70 ci-dessus (« #18 ouverte », « En attente #18 ») décrivent l'état au 30/11 et ne sont plus à citer comme état courant. Aucune autorisation de données/artefact ni aucun digest de release n'existe pour autant ; voir `docs/elias-release-readiness-2026-12-01.md`.
