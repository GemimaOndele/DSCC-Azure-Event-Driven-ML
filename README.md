# DSCC — Azure Event-Driven Machine Learning

ECE Paris · MSc 2 Artificial Intelligence · Distributed Systems and Cloud Computing in AI  
Team: Gémima ONDELE POUROU, Yaye Aminata DIAGNE, Elias CREMNITER, Omar KRARTI  
Team delivery target: 4 December 2026. Written project brief: demonstration video of at most 5 minutes, plus the oral presentation; any later teaching-staff exception must be confirmed.

> **Integration checkpoint — 4 December 2026.** PRs #43 (release evidence) and #44 (infrastructure hardening) are merged. The [integrated CI on `a9737cb`](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/actions/runs/47330956404) passed seven jobs; publication was intentionally skipped. IBM model `1.2.0` and the event-driven pipeline were deployed on Azure on 2 December; the static dashboard is connected to real Azure data.
>
> The [acceptance matrix](docs/recette-azure.md) distinguishes observed Azure results, partial scenarios and local tests. E03 poison-queue behavior was reported under local Azurite, not on Azure; E05/E06/E08 retain evidence gaps. The private image and deployed release are documented in [IBM 1.2.0 release evidence](docs/ibm-1.2.0-release-evidence.md). Historical 1.1.0 data/artifact rights and the exact authorization record remain separate issues. Do not republish or redeploy solely because documentation is merged.

## Purpose

Score telecom attrition risk from small CSV batches using a serverless,
queue-decoupled machine learning pipeline with reliable persistence, observability,
CI/CD and controlled costs.

```mermaid
flowchart LR
  B[Blob input] --> E[Event Grid] --> D[Dispatcher]
  D --> Q[Storage Queue] --> W[Worker]
  D --> R[Rejected reasons]
  Q --> P[Poison Queue]
  W --> A[FastAPI ONNX]
  W --> O[Versioned result Blob]
  W --> C[Cosmos / approved Table fallback]
  C --> H[Recent endpoint]
  H --> S[Dashboard]
  A -.-> M[Application Insights / Log Analytics]
  W -.-> M
```

## Component and evidence map

| Domain | Source | Current review |
|---|---|---|
| Project organization | docs/project-overview.md; docs/technical-contract.md | #14 |
| Azure access | docs/azure-access-guide.md | #15 merged |
| ML API | api/; model/features.json | #17 |
| Training and provenance | model/DATASET.md; model/FEATURE_RISK_ANALYSIS.md; model/TRAINING_EVIDENCE.md | #18 |
| Event pipeline | functions/README.md; functions/src/ | #21 |
| Dashboard | web/README.md | #19 |
| Monitoring | docs/observability/README.md | #20 |
| QA | tests/e2e/README.md | #22 |
| CI/CD | .github/workflows/ci.yml; deploy.yml | #23 |
| Azure IaC | infra/DEPLOYMENT.md | #24 |
| Report and release evidence | [IBM 1.2.0 release](docs/ibm-1.2.0-release-evidence.md); [Azure acceptance](docs/recette-azure.md); docs/evidence-register.md | #43 merged |
| Infrastructure hardening | infra/apps.bicep; infra/base.bicep; .github/workflows/ci-infra.yml | #44 merged; code changes not redeployed |

## Model and API

The deployed IBM model is `1.2.0`, a separately trained logistic-regression
ONNX artifact using the pinned official IBM sample (19 inputs, stratified 80/20
split, seed 42). The source contains 7,043 rows and 21 columns, including identifier and target; the model uses 19 predictors. Its holdout metrics are ROC-AUC 0.8413, F1 0.6136 and accuracy
0.7381 (most-frequent baseline: AUC 0.5, F1 0, accuracy 0.7346); provenance, rights scope, API checks and the private GHCR digest are
recorded in [the IBM 1.2.0 evidence file](docs/ibm-1.2.0-release-evidence.md).
The repository's `1.1.0` artifacts are a distinct historical model trained from
the DSCC/PwC-Forage case workbook; their rights are not granted by IBM's
Apache-2.0 license. Do not conflate the two sources or metrics.

The following local command uses the model artifact and configuration available in the checkout; it does not by itself reproduce the deployed IBM release. Use the approved provenance and artifact instructions for IBM `1.2.0`. Synthetic inputs only:
```bash
python -m pip install -r api/requirements-dev.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Routes: GET /health, GET /version, GET /metrics, POST /predict (single),
POST /predict/batch ({"rows":[...]}). Construct the exact feature set from
model/features.json. See tests/e2e/test_pipeline.py for synthetic examples.
`customerID` identifies the result and is not a predictor; do not send `Churn`.

Example invocation (illustrative synthetic input, replace the endpoint with the authorized deployment URL; no automatic execution):

```bash
API='https://<authorized-container-app-fqdn>'
curl -fsS "$API/health"
curl -fsS "$API/version"
curl -fsS -H 'Content-Type: application/json' \
  -d '{"customerID":"DEMO-README-001","gender":"Female","SeniorCitizen":0,"Partner":"Yes","Dependents":"No","tenure":12,"PhoneService":"Yes","MultipleLines":"No","InternetService":"DSL","OnlineSecurity":"No","OnlineBackup":"Yes","DeviceProtection":"No","TechSupport":"No","StreamingTV":"No","StreamingMovies":"No","Contract":"Month-to-month","PaperlessBilling":"Yes","PaymentMethod":"Electronic check","MonthlyCharges":55.0,"TotalCharges":660.0}' \
  "$API/predict"
```

Illustrative dispatcher event data and decoded queue message (not replay instructions; the real queue transport uses Base64):

```json
{"blobName":"demo.csv","eTag":"0xDEMO","contentLength":1234}
```

```json
{"blobName":"demo.csv","etag":"0xDEMO","size":1234,"enqueuedAt":"2026-12-02T12:00:00Z"}
```

The ETag and size above are fictitious placeholders. In actual processing the dispatcher reads the uploaded blob conditionally and constructs the message using its real ETag and size.

## Reliability and security

Conditional ETag reads, validated CSV, one immutable output per blobName+ETag,
metadata recovery, bounded five queue deliveries and poison queue.
Concurrent duplicate delivery may trigger more than one inference call;
persisted results are idempotent, not exactly-once execution. No raw customer
values in rejection reasons. Managed identity and scoped RBAC; no shared
passwords or keys. Public endpoints require explicit temporary synthetic-demo
approval; CORS is not authentication. Stronger API authentication and private networking are documented as future production improvements. The Function host retains Storage Blob Data Owner and Storage Queue Data Contributor on project storage, with GitHub Contributor scoped to the resource group. The rejection implementation stores a reason JSON rather than copying the invalid CSV; the written brief's rejected-file requirement remains an acceptance clarification. Application-level ETag/output versioning is not native Blob versioning; the native setting was reported disabled and must be checked separately.

## Verification

Run the following separately in Python 3.12 from the repository root after
approved integration:
```bash
python -m pip install -r api/requirements-dev.txt -r functions/requirements.txt ruff==0.9.10
python -m ruff check api functions
python -m pytest api/tests -q
python -m pytest functions/tests -q
python -m pytest tests/e2e/test_pipeline.py -q
node --test tests/dashboard/test_data.cjs
bash tests/observability/test_guards.sh
```
The last script uses mock commands only; no alert or Azure resources created.
See QA workflow for isolated Azurite SDK tests and conflict rehearsal. Training
tests may fetch the case data; do not run them without authorization.

## Deployment and cost

The integration subscription uses Azure for Students and the single project resource group `rg-projet-g2cc` in France Central. The region was selected after student policy, service availability and capacity checks; Cosmos DB Free Tier was provisioned and Flex Consumption quota was observed as 15 cores / 30,720 MB. The written brief sets a maximum project budget of USD 25, target under USD 5, and alerts at 20/50/80%. The observed monitoring budget is EUR 4/month; provisional December month-to-date actual cost was EUR 0.01332416 on 2 December. The final project-period cost (including November), alert thresholds and cleanup evidence remain to be consolidated. A budget alert is not a hard spending cap.

For approved deployment/reproduction, follow the [runbook](infra/DEPLOYMENT.md), [current IBM release evidence](docs/ibm-1.2.0-release-evidence.md) and [manual deployment workflow](.github/workflows/deploy.yml). Historical 1.1.0 publication/provisioning instructions in the runbook are not the current release procedure. Review Bicep what-if before any authorized provisioning. For a private repository the written brief allows a controlled manual workflow using a main-branch federated subject; the current deploy workflow requires explicit confirmation, approved digest and synthetic-demo exposure. The existing cloud environment must not be recreated or redeployed just to update documents. Keep the existing immutable release tags.

## Observability and acceptance evidence

The three required KQL query files are in the repository:

| Required query | File |
|---|---|
| Inferences per hour | [Q1](docs/observability/kql/q1-inferences-par-heure.kql) |
| Five slowest files | [Q2](docs/observability/kql/q2-fichiers-les-plus-lents.kql) |
| HTTP status codes or errors | [Q3](docs/observability/kql/q3-codes-http-et-erreurs.kql) |

See the [observability guide](docs/observability/README.md) for table names and metric definitions. E09 was observed on Azure (KQL, triggered alert and e-mail); attach the actual redacted screenshots from the team evidence register to the final delivery rather than manufacturing them. The [Azure acceptance matrix](docs/recette-azure.md) and [Issue #11](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/11) are the reference for test status, including limitations. Cleanup of project resources after the presentation is a separate authorized operation; retain the proof of deletion.

Team board: https://github.com/users/GemimaOndele/projects/5. Delivery checklist: [Issue #12](https://github.com/GemimaOndele/DSCC-Azure-Event-Driven-ML/issues/12).
