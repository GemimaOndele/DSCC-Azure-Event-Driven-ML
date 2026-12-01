# Dossier de finalisation R1 (Elias) — 1er décembre 2026

> **Statut :** droits non établis, publication GHCR non autorisée, aucun digest de release. Ce document prépare la clôture R1 ; il ne crée aucune permission et ne constitue pas une preuve de publication.

## 1. Droits d'utilisation et de diffusion — NON ÉTABLIS

Décision d'Elias du 1er décembre : **aucune autorisation écrite reçue à ce jour**. Recherche effectuée dans l'arbre courant, les réfs Git locales/distants, les tickets GitHub #4/#5/#8 et le document de passation du 30/11 : aucun accord écrit couvrant les trois portées distinctes. La recherche Atlassian est en lecture seule et n'autorise pas la recherche texte ; elle n'a donc pas pu fournir de preuve supplémentaire.

| Portée à couvrir | État |
|---|---|
| Usage pédagogique du classeur exact `02 Churn-Dataset.xlsx` (SHA-256 `0f71b4ff…`) pour entraîner/évaluer/réentraîner | Non attesté par écrit |
| Téléchargement automatisé de l'URL épinglée, avec contrôle SHA-256, y compris en CI | Non attesté |
| Diffusion de l'artefact dérivé (`1.1.0.onnx`, `1.1.0.joblib`) et d'une image API | Non attesté |

Le `NOTICE.md` tiers exclut nommement les classeurs `reports/Task 2` de sa licence MIT ; la licence Apache-2.0 d'IBM couvre les colonnes d'origine, pas le classeur dérivé ni les deux compteurs retirés. Le brouillon `model/DATASET_AUTHORIZATION_REQUEST.md` n'a pas été envoyé. Le cadre pédagogique confirmé par Gemima ne vaut pas autorisation de diffusion.

**Règle maintenue :** `DATASET_USE_APPROVED`, `ENABLE_GHCR` et `MODEL_ARTIFACT_PUBLISH_APPROVED` restent désactivés/absents ; pas de nouveau téléchargement du classeur, pas de réentraînement, pas de publication, pas de déploiement. Une réponse orale ou un lien public ne suffit pas. Avant activation, archiver : date/expéditeur et capacité à autoriser, portée exacte, e-mail avec en-têtes ou document signé, mise à jour de `model/DATASET.md`, décision du propriétaire du dépôt et traitement séparé de la publication historique de branche.

**Décision de visibilité si les droits arrivent :** publier en GHCR **privé, sans changer la visibilité du package**. Le digest et les preuves restent internes à l'équipe ; la transmission se fait dans les issues GitHub #5/#8. Un registre de lecture *scoped* sera nécessaire si un déploiement Azure est ensuite autorisé (hors périmètre de ce document).

## 2. Publication GHCR — prête mais non exécutée

État vérifié le 1er décembre via `gh` :

- `origin/main` = `9f5882b` (fusion #18) ; CI [46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201) **success**, sept jobs verts (`workflow-lint`, `api`, `pipeline`, `training`, `integration`, `dashboard`, `observability`), `publish` **skipped**.
- Variables du dépôt : seul `AZURE_DEPLOY_ENABLED=false` est présent ; `ENABLE_GHCR` et `MODEL_ARTIFACT_PUBLISH_APPROVED` sont absentes. Le garde-fou de `.github/workflows/ci.yml:190` n'est donc pas satisfait.
- Aucun digest de release `main` n'existe. Le digest connu `sha256:7932660bde49aeeaffad67fd58f5609a80ab123b11b632d663a0f88adab3b3f8` (run `45880950088`, commit `6fb916d`, modèle `1.0.0` à 21 entrées) est une publication de branche historique, pas une release et pas une autorisation.
- Le token GitHub local (`eliascre`) a un accès `write` au dépôt mais pas le scope `read:packages` : la lecture du package via l'API est impossible avec ce token. Le job CI utilise `GITHUB_TOKEN` avec `packages: write`, déjà déclaré dans le workflow.

Runbook à exécuter **uniquement après** réception et archivage de l'autorisation écrite :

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
| Autorisation écrite (lien + portée diffusion) | Non disponible |
| Run `publish` / commit de release | Non exécuté |
| Tags vérifiés (`:1.1.0`, `:sha-…`) | Non disponibles |
| **Digest final `sha256:…`** | **Non disponible — publication non autorisée** |
| Taille image / ONNX blob | Non vérifié sur image publiée |
| Visibilité GHCR / secret de lecture | Décision : privé, sans changement de visibilité |
| Digest = révision Container Apps = `/version` (E11) | Non exécuté |

## 5. Message prêt pour les issues #5/#8 (après publication autorisée)

> **Release R1 — image API / modèle 1.1.0**
>
> Autorisation écrite archivée le [date] ([lien], portée : [usage / CI / diffusion]). Publication GHCR privée, visibilité inchangée. CI `main` [run + URL] verte ; job `publish` exécuté (non ignoré).
>
> Image : `ghcr.io/gemimaondele/dscc-azure-event-driven-ml/churn-api:1.1.0` et `:sha-<commit>` → même digest `sha256:<DIGEST>`. Taille < 500 Mo ; ONNX blob `09ee933f…`, 19 entrées, rejet des deux compteurs. Preuve : artefact `release-evidence` du run.
>
> Contrôles locaux du 01/12 : Ruff vert, 7 tests ML hors dataset (4 désélectionnés, classeur non téléchargé), 16 tests API, benchmark CPU 1 ligne 0,1086 ms / 100 lignes 0,2934 ms. Aucune validation Azure E01–E11 ni déploiement revendiqués.

## 6. Limites

Aucune autorisation de données ou d'artefact n'est établie ; aucun digest de release, aucune publication finale, aucun déploiement, aucune latence HTTP/Azure. Les preuves ci-dessus couvrent la reproductibilité et la qualité du code, pas les droits ni la recette cloud.
