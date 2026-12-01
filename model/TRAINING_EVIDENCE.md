# Preuve d'entraînement — modèle `1.1.0` (PR #18, 27/11/2026)

Ce document remplace la version `1.0.0` après la décision du 27/11/2026 :
`numAdminTickets` et `numTechTickets` sont retirés car leur disponibilité avant
`Churn` n'est pas documentée dans le classeur du cas. Le modèle livré utilise
**19 entrées** ; le modèle `1.0.0` (21 entrées) n'est conservé que comme
preuve historique/ablation (`model/FEATURE_RISK_ANALYSIS.md`).

## 1. Protocole reproductible

Environnement local : **Python 3.12.10**, dépendances figées dans
`model/requirements.txt` (pandas 2.2.3, numpy 1.26.4, scikit-learn 1.5.2,
joblib, openpyxl 3.1.5, scipy, onnx 1.17.0, onnxruntime 1.20.1, skl2onnx 1.18.0).

```bash
py -3.12 -m pip install -r model/requirements.txt
py -3.12 model/prepare_data.py   # téléchargement vérifié (SHA-256), données non commitées
py -3.12 model/train.py          # écrit model-1.1.0.{joblib,onnx}, metrics.json, test_split.csv
py -3.12 -m pytest model/tests -q
```

`model/prepare_data.py` récupère le classeur du cas DSCC depuis sa source
publique avec une empreinte SHA-256 épinglée et écrit
`data/processed/churn_dataset.csv` (ignoré par Git) ainsi qu'un manifeste de
provenance `churn_dataset.csv.manifest.json` (source vérifiée, empreinte du CSV,
dimensions et colonnes). `ensure_dataset()` ne retourne un CSV existant que si
ce manifeste, les 23 colonnes, les 7 043 lignes **et** l'empreinte SHA-256 du
CSV préparé (`432ad437f296cd64136fec8ab1025b05359e6c2dda47004a02ecfcd694b5b77c`)
concordent : un fichier local altéré, partiel ou sans provenance fait échouer
l'entraînement au lieu d'être réutilisé par deux runs « reproductibles ».
Le CSV est écrit avec `lineterminator="\r\n"` **explicite** dans
`_prepare_from_verified_workbook` : le hash épinglé `432ad437…` est identique
sous Windows, Linux et macOS et **ne dépend plus du système d'exploitation**.
Avec le défaut pandas, un runner Linux écrirait `003990af…` et le manifeste
serait rejeté ; le test hors dataset `test_prepared_csv_line_endings_are_os_independent`
simule `os.linesep = "\n"` pour vérifier les octets CRLF et le manifeste.
Ni le classeur ni `model/test_split.csv` ne sont redistribués : voir
`model/DATASET.md` pour la provenance, le périmètre d'utilisation et le statut
des deux compteurs retirés.

`model/train.py` lit `model/features.json` comme **source unique de vérité**.
Le classeur source conserve ses 23 colonnes ; les deux compteurs sont exclus
explicitement (`EXCLUDED_FROM_MODEL`), les 19 colonnes restantes doivent
correspondre exactement au contrat. Le même fichier est utilisé par l'API
(`feat/ml-api`, PR #17) : la sélection 19/21 est ainsi tranchée côté code dans
les deux lots.

Les jobs `training-tests` (`.github/workflows/ci-ml.yml`) et `training`
(`.github/workflows/ci.yml` intégrée) vérifient depuis un checkout propre :
(a) Ruff, (b) les sept tests hors téléchargement (dont le CSV préparé altéré,
le CSV sans manifeste et le contrôle CRLF indépendant de l'OS), (c) la suite
complète uniquement si `DATASET_USE_APPROVED == 'true'`. Tant que cette variable
est absente, le CI ne télécharge pas le classeur.

## 2. Les 19 entrées livrées (issues #2 / #4 / #14 / #17 / #18)

`gender`, `SeniorCitizen`, `Partner`, `Dependents`, `tenure`, `PhoneService`,
`MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`,
`DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`,
`Contract`, `PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`,
`TotalCharges`.

- **`customerID`** sert uniquement d'identifiant client renvoyé par l'API ; il
  n'entre **jamais** dans le modèle.
- **`Churn`** est la cible ; il n'est **jamais** envoyé à l'API.
- **`numAdminTickets` / `numTechTickets`** existent dans le classeur mais sont
  exclus du modèle et du contrat API (`extra='forbid'` côté Pydantic).
- `TotalCharges` est optionnel côté API (`null` ≡ cellule vide) ; le pipeline
  le convertit en numérique puis l'impute par la médiane du train.
- Types, catégories et plages : `model/features.json`.

## 3. Hypothèses statistiques

| Hypothèse | Décision | Justification |
|---|---|---|
| Split | 80/20 **stratifié** sur `Churn`, `random_state=42` | 1 409 lignes de test, proportion de churners conservée |
| Fuites de données | `customerID`, `Churn` et les deux compteurs retirés avant le split ; imputation/standardisation/encodage **appris sur train uniquement** | pipeline sklearn complet, pas de statistiques calculées sur le test |
| Valeurs manquantes | médiane pour les 6 colonnes numériques ; `OneHotEncoder(handle_unknown="ignore")` pour les 13 catégorielles | 11 `TotalCharges` vides ; catégories inédites supportées en inférence |
| Modèle | régression logistique, `class_weight="balanced"`, `max_iter=1000`, graine 42 | modèle léger, classe minoritaire à 26,5 % |
| Seuil de décision | **0,5** (issu du contrat #14), conservé | prédiction `Yes` si `p >= 0,5` dans l'API et dans l'export ONNX |
| Baseline | `DummyClassifier(strategy="most_frequent")` | comparaison minimale exigée par l'issue #4 |

## 4. Résultats `1.1.0` (27/11/2026)

| Métrique | Modèle `1.1.0` | Baseline `most_frequent` | Ancien `1.0.0` (référence historique) |
|---|---:|---:|---:|
| ROC-AUC | **0,8413** | 0,5000 | 0,9273 |
| F1 | **0,6136** | 0,0000 | 0,7328 |
| Accuracy | **0,7381** | 0,7346 | 0,8318 |

Matrice de confusion sur 1 409 lignes : `[[747, 288], [81, 293]]`. Écart
maximal entre probabilités sklearn et ONNX : **1,49e-07** (`np.allclose`,
`rtol=1e-4`, `atol=1e-5` vérifié par `train.py`). Valeurs exactes dans
`model/metrics.json`. L'accuracy du modèle livré est proche de la baseline :
le rapport doit le présenter comme une démonstration pédagogique, pas comme
un résultat production.

## 5. Latence CPU (critère de l'issue #4)

`model/benchmark_cpu.py` mesure l'exécution ONNX seule
(`onnxruntime.CPUExecutionProvider`) sur des lignes synthétiques construites
depuis `model/features.json` : aucun téléchargement du classeur, aucune donnée
client, aucun artefact publié.

```bash
py -3.12 model/benchmark_cpu.py --rows 1 --iterations 50 --warmup 5
py -3.12 model/benchmark_cpu.py --rows 100 --iterations 20 --warmup 5
```

Mesures locales du 28/11/2026 (Python 3.12.10, onnxruntime 1.20.1, Windows 11,
Intel64, ONNX `1.1.0` blob `09ee933f16731e7218189d19d7c3ab98162de34e`) :

| Lignes par appel | Appels chronométrés | Moyenne | p95 | Max | Critère < 1 s |
|---:|---:|---:|---:|---:|---|
| 1 | 50 | 0,065 ms | 0,070 ms | 0,093 ms | respecté |
| 100 | 20 | 0,190 ms | 0,203 ms | 0,218 ms | respecté |

Ces valeurs dépendent de la machine et couvrent **uniquement l'inférence CPU
du modèle** : ni HTTP/validation Pydantic (#17), ni queue/Functions (#21), ni
Azure. La latence `inference_latency_ms` exposée par l'API et les gardes
d'alerte de #20 restent la mesure d'intégration ; ce benchmark apporte la
preuve modèle reproductible demandée par l'issue #4. Aucun seuil d'alerte ni
déploiement n'est revendiqué ici.

Le critère est également gardé-fou automatisé dans
`test_onnx_artifact_is_the_shared_version` (`model/tests/test_training.py`),
donc exécuté par le job CI hors dataset : il vérifie l'ordre des 19 entrées de
l'ONNX puis mesure 10 appels de 100 lignes synthétiques (2 échauffements) et
échoue si la moyenne ou le p95 atteint 1 s. `benchmark_cpu.py` reste l'outil de
mesure détaillée ; ce garde-fou ne remplace pas la latence HTTP/Azure.

## 6. Reproductibilité et preuves

- `py -3.12 -m pytest model/tests -q` exécute 11 tests : conformité du classeur
  au contrat 19 features et empreinte du CSV préparé, valeurs de référence des
  métriques, validité ONNX + **empreinte Git partagée
  `09ee933f16731e7218189d19d7c3ab98162de34e`**, jeu de test, ré-entraînement
  complet dans un dossier temporaire avec comparaison structurée de
  `metrics.json` (sauf `onnx_max_probability_error`, toléré à `1e-5`) et
  comparaison octet pour octet de `test_split.csv`, non-redistribution des
  données et retrait des anciens binaires `1.0.0`, téléchargement depuis un
  dossier vide avec contrôle SHA-256 et manifeste de provenance, rejet d'une
  source altérée, **fins de ligne CRLF indépendantes de l'OS**, **rejet d'un CSV
  préparé altéré** et **rejet d'un CSV sans manifeste**. Sept de ces tests sont
  hors dataset (ils n'utilisent ni le classeur ni le réseau) ; les quatre
  autres dépendent du classeur épinglé.
- Exécution locale du 29/11/2026 après le correctif de revalidation :
  **10 passed** ; `ruff check model` vert. Les quatre tests dépendant du
  classeur ont utilisé le fichier épinglé déjà préparé, sans nouveau
  téléchargement.
- Exécution locale du 30/11/2026 après le correctif CRLF (environnement épinglé
  Python 3.12.10, Windows 11) : **11 passed** et `ruff check model` vert. Le
  même classeur épinglé réécrit avec le défaut pandas simulé en `os.linesep =
  "\n"` donne bien `003990afa937e0756cf41ff12692f4951ab1f2da66f85d2a0a4ed6f713af23ff`,
  contre `432ad437f296cd64136fec8ab1025b05359e6c2dda47004a02ecfcd694b5b77c`
  avec `lineterminator="\r\n"` ; le hash épinglé est donc OS-indépendant.
- Runs CI sur la tête corrigée `d072197` (30/11/2026) :
  [46451774126](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451774126)
  (push) et [46451793717](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451793717)
  (PR) — job `training-tests` vert sur Ubuntu, Ruff vert, **7 passed, 4 deselected**.
  Le nouveau test CRLF est exécuté ; les quatre tests dépendant du classeur ne
  le sont **pas** (`DATASET_USE_APPROVED != 'true'`).
- Run intégré correspondant : [46451793917](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46451793917)
  — job `training` vert avec la même sélection de sept tests ; `workflow-lint`,
  `api`, `pipeline`, `integration`, `dashboard` et `observability` sont verts,
  `publish` reste ignoré. GitHub indiquait `mergeable: clean` à cette date ; la
  PR #18 était alors encore ouverte (fusionnée depuis dans `main`).
- Run CI officiel consigné : **46419256684** (30/11/2026, tête `2d566c0` de
  `feat/ml-training`) — job `training-tests` de
  [CI - ML API and training](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419256684),
  conclusion `success` : Ruff vert et **6 passed, 4 deselected**. Les deux tests
  de provenance du CSV préparé sont donc exécutés en CI. Comme
  `DATASET_USE_APPROVED != 'true'`, les **quatre tests dépendant du classeur
  n'ont pas été exécutés** dans ce job.
- Run intégré correspondant : **46419256738**
  ([DSCC integrated CI and optional GHCR](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419256738)).
  Le job `training` y est vert avec la même sélection de six tests ; les jobs
  `workflow-lint`, `api`, `pipeline`, `integration`, `dashboard` et
  `observability` sont verts. Le job `publish` reste ignoré : aucune
  autorisation de diffusion n'est active.
- Vérification finale sur la tête documentaire `2602701` (aucun fichier
  exécutable modifié depuis `2d566c0`) : [46419820976](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419820976)
  (`training-tests` : 6 passed, 4 deselected, Ruff vert) et
  [46419820996](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46419820996)
  (CI intégrée : tous les jobs verts, `publish` ignoré). Ce sont les runs les
  plus récents à la date de cette note.
- Les runs `46266272476` (tête `2ce057f`) et `46171205992` (tête `0c662b5`)
  sont antérieurs à la résolution du conflit de sélection CI et ne couvraient
  que quatre tests hors dataset. Les runs `45885194571` et antérieurs portaient
  sur `1.0.0`.
- État GitHub au 30/11/2026 : le conflit d'ajout sur
  `.github/workflows/ci-ml.yml` est résolu en conservant la sélection à six
  tests, et `main` (`01b3753`) inclut désormais la PR #22. La PR #18 était alors
  ouverte ; elle a été fusionnée depuis dans `main` (`9f5882b`), où `1.1.0` est
  désormais intégré.
- **Aucune validation Azure n'a été effectuée.** La clarification de Gemima
  confirme un usage pédagogique dans le cadre du cours ; elle ne vaut **pas**
  autorisation de diffusion externe du classeur ou du modèle.
  `DATASET_USE_APPROVED` et `MODEL_ARTIFACT_PUBLISH_APPROVED` restent désactivés.
- `model/model-1.1.0.onnx` est le blob partagé avec la PR #17. L'export est
  regénéré à chaque entraînement mais la structure et les probabilités sont
  identiques ; c'est le fichier commité qui fait foi pour les deux PR.
- Jeu de test pour le rapport : **`model/test_split.csv`**, généré localement
  (1 409 lignes, `customerID` et `Churn` réattachés pour la lecture, 374
  churners) puis ignoré par Git. Il s'agit exactement du split utilisé pour
  les métriques ci-dessus.
- Documentation du dataset : `model/DATASET.md` (source épinglée,
  non-redistribution, manifeste de provenance, licence IBM Apache-2.0 limitée
  aux colonnes d'origine, droits du cas non établis, décision 19 features).

## 7. État

Le conflit de fusion de `.github/workflows/ci-ml.yml` est résolu sur
`feat/ml-training` sans écraser la sélection à six tests, et la sélection du job
`training` de `.github/workflows/ci.yml` a été alignée. La PR #22 a été fusionnée
indépendamment dans `main` (`01b3753`) ; la PR #18 a été fusionnée ensuite
(`9f5882b`) et l'issue #4 reste ouverte jusqu'à la clôture des droits.
Le passage à `1.1.0` est cohérent avec le contrat #14, l'API #17, le worker #21
et la CI #23. Aucune validation Azure n'est revendiquée et les variables de
publication/dataset restent désactivées. Cette note n'est pas une approbation.

Suite à la revue d'Omar sur `0cb0b9e` (30/11/2026), `model/prepare_data.py`
écrit désormais explicitement les fins de ligne en CRLF et un test hors dataset
vérifie que le hash préparé est indépendant de l'OS ; la sélection CI passe à
sept tests hors dataset. La CI de `main` après la fusion #18 (`9f5882b`),
[run 46462480201](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/46462480201),
est **success** : sept jobs réussis et `publish` ignoré par les garde-fous.
Les droits de diffusion du `model/model-1.1.0.joblib` (artefact dérivé) restent
à résoudre avant toute publication. Aucune publication GHCR finale ni aucun
déploiement ne sont revendiqués.

## 8. Contrôle du 1er décembre 2026 (R1)

Sans téléchargement du classeur, sur `origin/main` `9f5882b` et Python 3.12.10 :

- `py -3.12 -m ruff check model api` : `All checks passed!` ;
- sélection hors dataset de `ci.yml` : **7 passed, 4 deselected** ;
- `py -3.12 -m pytest api/tests -q` : **16 passed**, deux avertissements de
  dépendances (Starlette, `pkg_resources`) ;
- `benchmark_cpu.py` : 1 ligne → moyenne 0,1086 ms / p95 0,1165 ms ; 100 lignes
  → moyenne 0,2934 ms / p95 0,3348 ms (ONNX CPU seul, critère < 1 s respecté).
  Les mesures du 28/11 restent des relevés historiques distincts ;
- quatre tests restent désélectionnés : l'un d'eux télécharge réellement le
  classeur épinglé dans un dossier temporaire. Ne pas l'exécuter sans
  autorisation écrite. Le « 11 passed » du 30/11 supposait un classeur déjà
  préparé localement ;

Détails, runbook GHCR privé et fiche digest : `docs/elias-release-readiness-2026-12-01.md`.
