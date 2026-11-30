"""Reproducible preparation of the DSCC churn dataset (no redistribution).

The case workbook is **not** committed to this public repository. It is fetched
from its public source with a pinned SHA-256, then converted to a local CSV that
is ignored by Git. This answers the integration review on PR #18: the source
data and the test split are no longer redistributed, and the preparation is
reproducible from a documented source.

An existing CSV is never trusted just because it exists: ``ensure_dataset()``
validates its shape, its pinned preparation hash and a provenance manifest
written only after a verified download. A modified or partial CSV fails closed
instead of silently feeding ``train.py``.

The two ticket counters are supplied by the case workbook itself (they are not
present in the upstream IBM CSV). They are *not* generated here, and this module
never reads the ``Churn`` column to build a feature.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Public DSCC/PwC-Forage case repository. The workbook is retrieved, not hosted
# here; reuse beyond the DSCC educational context requires the case owner's
# permission. See model/DATASET.md for the full provenance discussion.
SOURCE_URL = (
    "https://raw.githubusercontent.com/TimKong21/"
    "telecom-customer-operations-decision-hub/main/"
    "reports/Task%202%20-%20Customer%20Retention/02%20Churn-Dataset.xlsx"
)
SOURCE_SHA256 = "0f71b4ffadf837b37ad6a8747a2abdbb1b5e9db49d6e5847709ec8af01218760"
SHEET = "01 Churn-Dataset"
EXPECTED_COLUMNS = [
    "customerID",
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "tenure",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
    "MonthlyCharges",
    "TotalCharges",
    "numAdminTickets",
    "numTechTickets",
    "Churn",
]
EXPECTED_ROWS = 7043
# Byte-for-byte output of ``to_csv`` from the pinned workbook with the pinned
# pandas version in model/requirements.txt (see model/TRAINING_EVIDENCE.md).
# ``lineterminator="\r\n"`` is explicit in _prepare_from_verified_workbook: the
# hash does not depend on ``os.linesep`` (Windows vs Linux/macOS).
PREPARED_SHA256 = "432ad437f296cd64136fec8ab1025b05359e6c2dda47004a02ecfcd694b5b77c"
PREPARATION_FORMAT_VERSION = 1

RAW_PATH = ROOT / "data" / "raw" / "02-Churn-Dataset.xlsx"
PREPARED_PATH = ROOT / "data" / "processed" / "churn_dataset.csv"
MANIFEST_SUFFIX = ".manifest.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_path(prepared_path: Path) -> Path:
    """Provenance sidecar for a prepared CSV (derived from its path)."""
    return prepared_path.with_name(prepared_path.name + MANIFEST_SUFFIX)


def _check_frame(frame: pd.DataFrame) -> None:
    """Reject a workbook or CSV whose shape is not the pinned case dataset."""
    if frame.columns.tolist() != EXPECTED_COLUMNS:
        raise ValueError(
            "Unexpected case-workbook columns: "
            f"{frame.columns.tolist()} != {EXPECTED_COLUMNS}"
        )
    if len(frame) != EXPECTED_ROWS:
        raise ValueError(f"Unexpected case-workbook row count: {len(frame)}")


def _write_prepared_manifest(prepared_path: Path) -> Path:
    """Record the verified source and the exact bytes written for the CSV."""
    manifest_path = _manifest_path(prepared_path)
    payload = {
        "format_version": PREPARATION_FORMAT_VERSION,
        "source_sha256": SOURCE_SHA256,
        "prepared_sha256": _sha256(prepared_path),
        "rows": EXPECTED_ROWS,
        "columns": EXPECTED_COLUMNS,
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def validate_prepared_dataset(prepared_path: Path) -> Path:
    """Fail closed unless an existing CSV is complete and traceable.

    The hash is checked before parsing so a truncated or edited CSV cannot be
    silently reused by ``train.py``, even when two reproducibility runs would
    otherwise agree on the same altered input.
    """
    if not prepared_path.exists():
        raise FileNotFoundError(f"Prepared dataset is missing: {prepared_path}")

    manifest_path = _manifest_path(prepared_path)
    if not manifest_path.exists():
        raise RuntimeError(
            "Prepared CSV has no provenance manifest: "
            f"{manifest_path}. Delete the local CSV and rerun prepare_data.py "
            "from the verified workbook only if dataset use is approved."
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Unreadable prepared-dataset provenance manifest: {manifest_path}"
        ) from error

    expected_manifest = {
        "format_version": PREPARATION_FORMAT_VERSION,
        "source_sha256": SOURCE_SHA256,
        "prepared_sha256": PREPARED_SHA256,
        "rows": EXPECTED_ROWS,
        "columns": EXPECTED_COLUMNS,
    }
    if not isinstance(manifest, dict) or any(
        manifest.get(key) != value for key, value in expected_manifest.items()
    ):
        raise RuntimeError(
            "Prepared-dataset provenance manifest does not match the pinned "
            f"source {SOURCE_SHA256} and preparation {PREPARED_SHA256}."
        )

    actual = _sha256(prepared_path)
    if actual != PREPARED_SHA256:
        raise RuntimeError(
            "Prepared CSV was modified or is incomplete: "
            f"expected SHA-256 {PREPARED_SHA256}, got {actual}. "
            "Delete the local CSV and manifest, then rerun prepare_data.py "
            "only if dataset use is approved."
        )

    _check_frame(pd.read_csv(prepared_path))
    return prepared_path


def download_source() -> Path:
    """Fetch the pinned case workbook and verify its checksum."""
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    if RAW_PATH.exists() and _sha256(RAW_PATH) == SOURCE_SHA256:
        return RAW_PATH

    with urllib.request.urlopen(SOURCE_URL, timeout=60) as response:
        with RAW_PATH.open("wb") as target:
            shutil.copyfileobj(response, target)

    actual = _sha256(RAW_PATH)
    if actual != SOURCE_SHA256:
        RAW_PATH.unlink(missing_ok=True)
        raise RuntimeError(
            "Case workbook checksum mismatch: "
            f"expected {SOURCE_SHA256}, got {actual}. "
            "Do not train on an unverified source."
        )
    return RAW_PATH


def _prepare_from_verified_workbook(workbook: Path, destination: Path) -> Path:
    """Convert a verified workbook to a CSV plus its provenance manifest."""
    frame = pd.read_excel(workbook, sheet_name=SHEET)
    _check_frame(frame)

    destination.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = _manifest_path(destination)
    manifest_path.unlink(missing_ok=True)
    # Explicit CRLF: the pinned preparation hash must be identical on Windows,
    # Linux and macOS (pandas otherwise defaults to os.linesep).
    frame.to_csv(destination, index=False, lineterminator="\r\n")
    _write_prepared_manifest(destination)
    try:
        return validate_prepared_dataset(destination)
    except Exception:
        # Never leave a half-baked CSV and a manifest that would bless it.
        destination.unlink(missing_ok=True)
        manifest_path.unlink(missing_ok=True)
        raise


def ensure_dataset() -> Path:
    """Return the validated local CSV, creating it from the workbook if absent."""
    if PREPARED_PATH.exists():
        return validate_prepared_dataset(PREPARED_PATH)

    workbook = download_source()
    return _prepare_from_verified_workbook(workbook, PREPARED_PATH)


if __name__ == "__main__":
    print(ensure_dataset())
