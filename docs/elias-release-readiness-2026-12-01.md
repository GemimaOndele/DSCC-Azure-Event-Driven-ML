# Dossier de finalisation R1 (Elias) — 1er décembre 2026

> **Archive historique.** Cette fiche décrit la situation `1.1.0` au 01/12 ;
> elle est remplacée pour l'état IBM `1.2.0` par
> [`ibm-1.2.0-release-evidence.md`](ibm-1.2.0-release-evidence.md). Les
> réserves propres au classeur DSCC/PwC-Forage et aux anciennes images restent
> distinctes et ne sont pas levées par cette mise à jour.

> **Statut :** droits non établis, publication GHCR non autorisée, aucun digest de release. Ce document prépare la clôture R1 ; il ne crée aucune permission et ne constitue pas une preuve de publication.

## 1. Droits d'utilisation et de diffusion — NON ÉTABLIS

Décision d'Elias du 1er décembre : **aucune autorisation écrite reçue à ce jour**. Recherche effectuée dans l'arbre courant, les réfs Git locales/distants, les tickets GitHub #4/#5/#8 et le document de passation du 30/11 : aucun accord écrit couvrant les trois portées distinctes. La recherche Atlassian est en lecture seule et n'autorise pas la recherche texte ; elle n'a donc pas pu fournir de preuve supplémentaire.

**Décision opérationnelle :** envoyer une demande formelle au canal institutionnel/au détenteur des droits compétent, en couvrant séparément l'usage du classeur, son téléchargement automatisé et la diffusion des artefacts dérivés. Aucune permission n'est présumée avant réponse écrite. Le dépôt et les Issues #5/#8 sont publics : les autorisations, échanges privés, secrets et détails confidentiels doivent rester dans un espace privé à accès restreint. Dans les Issues publiques, ne publier qu'un état synthétique expurgé, sans pièce jointe ni lien vers les preuves privées.

| Portée à couvrir | État |
|---|---|
| Usage pédagogique du classeur exact `02 Churn-Dataset.xlsx` (SHA-256 `0f71b4ff…`) pour entraîner/évaluer/réentraîner | Non attesté par écrit |
| Téléchargement automatisé de l'URL épinglée, avec contrôle SHA-256, y compris en CI | Non attesté |
| Diffusion de l'artefact dérivé (`1.1.0.onnx`, `1.1.0.joblib`) et d'une image API | Non attesté |

Le `NOTICE.md` tiers exclut nommement les classeurs `reports/Task 2` de sa licence MIT ; la licence Apache-2.0 d'IBM couvre les colonnes d'origine, pas le classeur dérivé ni les deux compteurs retirés. Le brouillon `model/DATASET_AUTHORIZATION_REQUEST.md` n'a pas été envoyé. Le cadre pédagogique confirmé par Gemima ne vaut pas autorisation de diffusion.

**Règle maintenue :** `DATASET_USE_APPROVED`, `ENABLE_GHCR` et `MODEL_ARTIFACT_PUBLISH_APPROVED` restent désactivés/absents ; pas de nouveau téléchargement du classeur, pas de réentraînement, pas de publication, pas de déploiement. Une réponse orale ou un lien public ne suffit pas. Conserver les preuves d'autorisation dans l'espace privé ; ne jamais les joindre aux Issues publiques. Avant activation, vérifier la portée et l'autorité de l'accord, mettre à jour `model/DATASET.md`, obtenir la décision du propriétaire du dépôt et traiter séparément la publication historique de branche.

**Visibilité GHCR vérifiée le 1er décembre :** le package existant `ghcr.io/gemimaondele/dscc-azure-event-driven-ml/churn-api` est **publiquement lisible**, et non privé : l'endpoint de registre anonyme `GET /v2/.../tags/list` a répondu HTTP 200 et a retourné les tags `1.0.0` et `sha-6fb916d19230cdd29fccffccdf3722704f1f8b25`. L'API GitHub de métadonnées renvoie 404 avec le jeton local, qui n'a pas `read:packages` ; ce 404 ne prouvait donc pas une visibilité privée. Aucune visibilité n'a été modifiée. Avant toute future publication, le propriétaire doit décider et appliquer la visibilité voulue, puis la vérifier effectivement ; la seule intention de publier « en privé » ne suffit pas. Aucune nouvelle publication n'est autorisée à ce stade. Ne pas transmettre de digest ou de preuve d'autorisation dans les Issues publiques ; y publier au plus un statut expurgé.

## 2. Publication GHCR — bloquée, aucune exécution autorisée

État vérifié le 1er décembre :

- `origin/main` = `9f5882b` (fusion #18) ; CI [46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) **success**, sept jobs verts (`workflow-lint`, `api`, `pipeline`, `training`, `integration`, `dashboard`, `observability`), `publish` **skipped**.
- Variables du dépôt : seul `AZURE_DEPLOY_ENABLED=false` est présent ; `ENABLE_GHCR` et `MODEL_ARTIFACT_PUBLISH_APPROVED` sont absentes. Le garde-fou de `.github/workflows/ci.yml:190` n'est donc pas satisfait.
- Aucun digest de release `main` n'existe. Le digest connu `sha256:7932660bde49aeeaffad67fd58f5609a80ab123b11b632d663a0f88adab3b3f8` (run `45880950088`, commit `6fb916d`, modèle `1.0.0` à 21 entrées) est une publication de branche historique, pas une release et pas une autorisation.
- Le jeton GitHub local a un accès `write` au dépôt mais pas le scope `read:packages` : la lecture des métadonnées du package via l'API est impossible avec ce jeton. L'accès anonyme au registre confirme toutefois que le package existant est public. Le job CI utilise `GITHUB_TOKEN` avec `packages: write`, déjà déclaré dans le workflow.

Le runbook ci-dessous est conservé comme référence conditionnelle ; **ne pas l'exécuter maintenant**. Il ne devient pertinent qu'après autorisation écrite, décision du propriétaire sur la visibilité du package et vérification effective de cette visibilité. Les gardes restent absentes/désactivées.

```bash
REPO=GemimaOndele/DSCC-Azure-Event-Driven-ML
gh variable set ENABLE_GHCR --repo "$REPO" --body true
gh variable set MODEL_ARTIFACT_PUBLISH_APPROVED --repo "$REPO" --body true
gh workflow run ci.yml --repo "$REPO" --ref main
gh run list --repo "$REPO" --workflow ci.yml --limit 1
gh run watch <RUN_ID> --repo "$REPO"
gh run download <RUN_ID> --repo "$REPO" -n release-evidence -D release-evidence
docker buildx imagetools inspect ghcr.io/gemimaondele/dscc-azure-event-driven-ml/churn-api:1.1.0
docker buildx imagetools inspect ghcr.io/gemimaondele/dscc-azure-event-driven-ml/churn-api:sha-<COMMIT_RELEASE>
```

Vérifications à consigner : les deux tags pointent vers le même digest immuable ; taille < 500 Mo ; commit et date UTC du run ; ONNX embarqué = blob `09ee933f16731e7218189d19d7c3ab98162de34e` ; 19 entrées et rejet des deux compteurs. `GET /version` sur une image publiée ne peut être observé qu'après un déploiement autorisé : ne pas le revendiquer avant.

## 3. Preuves ML/API vérifiées le 1er décembre

Environnement : Python 3.12.10, Windows 11, dépôt au SHA `9f5882b`. Aucun téléchargement du classeur.

| Contrôle | Commande | Résultat |
|---|---|---|
| Lint ML + API | `py -3.12 -m ruff check model api` | `All checks passed!` |
| Tests ML hors dataset | `py -3.12 -m pytest model/tests/test_training.py -q -k '<sélection ci.yml>'` | **7 passed, 4 deselected** |
| Tests API | `py -3.12 -m pytest api/tests -q` | **16 passed**, 2 avertissements de dépendances (Starlette/`pkg_resources`) |
| Latence ONNX, 1 ligne | `py -3.12 model/benchmark_cpu.py --rows 1 --iterations 50 --warmup 5` | moyenne **0,1086 ms**, p95 **0,1165 ms** (< 1 s) |
| Latence ONNX, 100 lignes | `py -3.12 model/benchmark_cpu.py --rows 100 --iterations 20 --warmup 5` | moyenne **0,2934 ms**, p95 **0,3348 ms** (< 1 s) |

Les deux benchmarks portent sur `onnxruntime.CPUExecutionProvider` seul, sans HTTP, sans Azure et sans dataset ; ils confirment le blob ONNX `09ee933f…`. Les valeurs du 28/11 (0,065/0,070 ms et 0,190/0,203 ms) restent des mesures historiques distinctes. Les quatre tests désélectionnés dépendent du classeur ; l'un d'eux (`test_clean_environment_fetches_and_prepares_pinned_source`) télécharge réellement la source épinglée dans un dossier temporaire : **ne pas l'exécuter** avant autorisation. Le chiffre « 11 tests locaux » du 30/11 suppose un classeur déjà préparé localement et ne doit pas être présenté comme une preuve sans téléchargement.

Références : `model/TRAINING_EVIDENCE.md`, `model/DATASET.md`, `model/FEATURE_RISK_ANALYSIS.md`, `docs/evidence-register.md`, `docs/final-report-draft.md` § « Contribution R1 ».

## 4. Fiche digest — EN ATTENTE

| Champ | Valeur |
|---|---|
| Autorisation écrite (référence privée et portée) | Non disponible |
| Run `publish` / commit de release | Non exécuté |
| Tags vérifiés (`:1.1.0`, `:sha-…`) | Non disponibles |
| **Digest final `sha256:…`** | **Non disponible — publication non autorisée** |
| Taille image / ONNX blob | Non vérifié sur image publiée |
| Visibilité GHCR | Package existant vérifié publiquement lisible ; aucun changement effectué ; visibilité cible à décider et à re-vérifier avant toute publication |
| Digest = révision Container Apps = `/version` (E11) | Non exécuté |

## 5. Message public expurgé pour les Issues #5/#8

> **R1 — état des droits et de publication**
>
> Aucune autorisation écrite n'est établie à ce jour ; une demande est à envoyer par le canal privé approprié. Aucune publication ou modification de visibilité n'a été effectuée. Le package GHCR existant est publiquement lisible ; les preuves d'autorisation, liens privés et détails confidentiels ne sont pas publiés ici.
>
> CI de `main` au contrôle : sept jobs réussis, `publish` ignoré. Ce statut ne constitue ni une approbation ni une autorisation de release. Recette applicative E01–E11, y compris E09, non exécutée.

## 6. Limites

Aucune autorisation de données ou d'artefact n'est établie ; aucun digest de release, aucune nouvelle publication, aucun déploiement, aucune latence HTTP/Azure. Le package historique est publiquement lisible. Les preuves ci-dessus couvrent la reproductibilité et la qualité du code, pas les droits ni la recette applicative/cloud. Les autorisations et détails confidentiels restent à conserver dans un espace privé, pas dans ce dépôt public ni dans les Issues publiques.
