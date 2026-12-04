# Third-party notices

## IBM Telco Customer Churn dataset

The deployed model `1.2.0` was independently trained from IBM's
`Telco-Customer-Churn.csv` at immutable upstream commit
`d5371f5d83a446ad5673cbcca3b814b926491f8a`. Its SHA-256 and Git blob ID are
verified by `model/train_ibm_candidate.py`; the source data is not committed.
The source repository declares Apache-2.0 and identifies the CSV as its
example dataset. The corresponding license text is retained at
[`third_party/licenses/IBM-APACHE-2.0.txt`](third_party/licenses/IBM-APACHE-2.0.txt).
Keep the upstream attribution and license with distributions, subject to the
license terms.

Model `1.1.0` is a separate, historical artifact trained from the DSCC/PwC-
Forage case workbook. The IBM license does not establish rights for that
workbook or its derived `1.1.0` artifacts.

The `1.2.0` image currently in GHCR does **not** embed this notice or license
file: `api/Dockerfile` copies only the API module and model artifacts. The
license is present in the source tree, but that is not evidence that it was
included in the already-published image. Do not overwrite or republish the
immutable `1.2.0` tags; any packaging correction requires a separately
approved version and a new release record.
