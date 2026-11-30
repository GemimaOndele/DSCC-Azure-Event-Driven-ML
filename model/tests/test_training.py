import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import onnx
import onnxruntime
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "model"
FEATURES_PATH = MODEL_DIR / "features.json"
METRICS_PATH = MODEL_DIR / "metrics.json"
ONNX_PATH = MODEL_DIR / "model-1.1.0.onnx"
# Shared blob of PR #17 and PR #18; a difference would mean a real artifact divergence.
EXPECTED_ONNX_GIT_SHA = "09ee933f16731e7218189d19d7c3ab98162de34e"

sys.path.insert(0, str(MODEL_DIR))
import benchmark_cpu  # noqa: E402
import prepare_data  # noqa: E402
from prepare_data import (  # noqa: E402
    EXPECTED_COLUMNS,
    EXPECTED_ROWS,
    PREPARED_PATH,
    PREPARED_SHA256,
    SOURCE_SHA256,
    ensure_dataset,
)


def _run_isolated(target: Path) -> None:
    """Run the pinned pipeline in an isolated copy with the prepared CSV."""
    (target / "model").mkdir(parents=True, exist_ok=True)
    processed = target / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    # The sidecar travels with the CSV: without it, ensure() must fail closed.
    for source in (PREPARED_PATH, prepare_data._manifest_path(PREPARED_PATH)):
        shutil.copy2(source, processed / source.name)
    for name in ("train.py", "prepare_data.py", "features.json"):
        shutil.copy2(MODEL_DIR / name, target / "model" / name)

    result = subprocess.run(
        [sys.executable, str(target / "model" / "train.py")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.fixture(scope="module")
def retrained(tmp_path_factory: pytest.TempPathFactory) -> Path:
    ensure_dataset()
    target = tmp_path_factory.mktemp("retrained")
    _run_isolated(target)
    return target


def test_dataset_matches_the_19_feature_contract() -> None:
    assert ensure_dataset() == PREPARED_PATH
    contract = json.loads(FEATURES_PATH.read_text(encoding="utf-8"))
    names = [feature["name"] for feature in contract["features"]]
    data = pd.read_csv(PREPARED_PATH)
    excluded = {"customerID", "Churn", "numAdminTickets", "numTechTickets"}

    # The pinned case workbook still has 23 columns; only 19 are model inputs.
    assert prepare_data._sha256(PREPARED_PATH) == PREPARED_SHA256
    assert data.columns.tolist() == EXPECTED_COLUMNS
    assert data.shape == (EXPECTED_ROWS, len(EXPECTED_COLUMNS))
    assert len(names) == contract["feature_count"] == 19
    assert names == [column for column in data.columns if column not in excluded]
    assert not {"numAdminTickets", "numTechTickets"}.intersection(names)
    assert contract["identifier"] == "customerID"
    assert contract["target"] == "Churn"
    assert int(data["Churn"].eq("Yes").sum()) == 1869
    assert int(data["TotalCharges"].astype(str).str.strip().eq("").sum()) == 11
    # The source workbook is pinned; no silent data substitution is possible.
    assert SOURCE_SHA256 == "0f71b4ffadf837b37ad6a8747a2abdbb1b5e9db49d6e5847709ec8af01218760"


def test_committed_metrics_are_the_reference() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    assert metrics["model_version"] == "1.1.0"
    assert metrics["random_seed"] == 42
    assert metrics["test_size"] == 1409
    assert metrics["decision_threshold"] == 0.5
    assert metrics["dataset"] == {
        "rows": 7043,
        "features": 19,
        "positive_class": "Yes",
        "positive_rows": 1869,
    }
    assert metrics["model"]["auc"] == pytest.approx(0.8412978893797307, abs=1e-12)
    assert metrics["model"]["f1"] == pytest.approx(0.6136125654450262, abs=1e-12)
    assert metrics["model"]["accuracy"] == pytest.approx(0.7381121362668559, abs=1e-12)
    assert metrics["model"]["confusion_matrix"] == [[747, 288], [81, 293]]
    assert metrics["naive_baseline_most_frequent"]["auc"] == 0.5
    assert metrics["model"]["auc"] > metrics["naive_baseline_most_frequent"]["auc"]
    assert metrics["onnx_max_probability_error"] < 1e-5
    assert len(metrics["features"]) == 19
    assert "numAdminTickets" not in metrics["features"]
    assert "numTechTickets" not in metrics["features"]


def test_onnx_artifact_is_the_shared_version() -> None:
    blob_sha = subprocess.check_output(
        ["git", "hash-object", str(ONNX_PATH)], cwd=ROOT, text=True
    ).strip()
    assert blob_sha == EXPECTED_ONNX_GIT_SHA

    graph = onnx.load(str(ONNX_PATH)).graph
    onnx.checker.check_model(str(ONNX_PATH))
    assert len(graph.input) == 19
    assert [output.name for output in graph.output] == ["label", "probabilities"]
    probabilities = graph.output[1].type.tensor_type.shape
    assert probabilities.dim[-1].dim_value == 2

    # Offline latency guard for the < 1 s criterion in issue #4. It uses only
    # synthetic rows from the shared contract: no workbook, HTTP or Azure.
    contract = benchmark_cpu.load_contract()
    session = onnxruntime.InferenceSession(str(ONNX_PATH), providers=["CPUExecutionProvider"])
    assert [item.name for item in session.get_inputs()] == [
        feature["name"] for feature in contract["features"]
    ]
    latency = benchmark_cpu.measure(
        session, benchmark_cpu.synthetic_inputs(contract, 100), warmup=2, iterations=10
    )
    assert latency["rows"] == 100
    assert latency["mean_ms"] < 1000
    assert latency["p95_ms"] < 1000


def test_test_split_is_the_held_out_evidence(retrained: Path) -> None:
    split = pd.read_csv(retrained / "model" / "test_split.csv")
    assert len(split) == 1409
    assert split.columns[0] == "customerID"
    assert split.columns[-1] == "Churn"
    assert set(split["Churn"]) == {"No", "Yes"}
    assert int(split["Churn"].eq("Yes").sum()) == 374
    assert "customerID" not in split.columns[1:-1]
    assert "Churn" not in split.columns[1:-1]


def test_training_reproduces_committed_metrics(retrained: Path, tmp_path: Path) -> None:
    """Rerun the pinned pipeline twice and compare every artefact."""
    ensure_dataset()
    second = tmp_path / "second"
    _run_isolated(second)

    committed = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    first_metrics = json.loads((retrained / "model" / "metrics.json").read_text(encoding="utf-8"))
    second_metrics = json.loads((second / "model" / "metrics.json").read_text(encoding="utf-8"))

    # ONNXRuntime reports this error at machine precision: its last digit can
    # differ between Windows and Linux. Every other value is exact.
    committed_error = committed.pop("onnx_max_probability_error")
    first_error = first_metrics.pop("onnx_max_probability_error")
    second_error = second_metrics.pop("onnx_max_probability_error")
    assert abs(committed_error - first_error) < 1e-5
    assert abs(first_error - second_error) < 1e-5
    assert first_metrics == second_metrics == committed
    assert (
        (retrained / "model" / "test_split.csv").read_bytes()
        == (second / "model" / "test_split.csv").read_bytes()
    )


def test_no_dataset_is_versioned() -> None:
    """The case workbook and the held-out split must never enter the repository."""
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()

    assert "Customer_Churn_Dataset.xlsx" not in tracked
    assert "model/test_split.csv" not in tracked
    assert "model/model-1.0.0.onnx" not in tracked
    assert "model/model-1.0.0.joblib" not in tracked
    assert not [name for name in tracked if name.startswith("data/")]


def test_clean_environment_fetches_and_prepares_pinned_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fresh checkout needs no local workbook: it downloads, hashes, prepares."""
    raw = tmp_path / "data" / "raw" / "02-Churn-Dataset.xlsx"
    prepared = tmp_path / "data" / "processed" / "churn_dataset.csv"
    monkeypatch.setattr(prepare_data, "RAW_PATH", raw)
    monkeypatch.setattr(prepare_data, "PREPARED_PATH", prepared)

    assert not raw.exists() and not prepared.exists()
    assert prepare_data.ensure_dataset() == prepared
    assert prepare_data._sha256(raw) == SOURCE_SHA256
    assert prepare_data._sha256(prepared) == PREPARED_SHA256
    assert pd.read_csv(prepared).shape == (EXPECTED_ROWS, len(EXPECTED_COLUMNS))

    manifest = json.loads(prepare_data._manifest_path(prepared).read_text(encoding="utf-8"))
    assert manifest["format_version"] == prepare_data.PREPARATION_FORMAT_VERSION
    assert manifest["source_sha256"] == SOURCE_SHA256
    assert manifest["prepared_sha256"] == PREPARED_SHA256
    assert manifest["rows"] == EXPECTED_ROWS
    assert manifest["columns"] == EXPECTED_COLUMNS


def test_tampered_download_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A checksum mismatch deletes the file instead of preparing a dataset."""
    bogus = tmp_path / "bogus.xlsx"
    bogus.write_bytes(b"not the pinned case workbook")
    raw = tmp_path / "data" / "raw" / "bogus.xlsx"
    monkeypatch.setattr(prepare_data, "RAW_PATH", raw)
    monkeypatch.setattr(prepare_data, "SOURCE_URL", bogus.as_uri())

    with pytest.raises(RuntimeError, match="checksum mismatch"):
        prepare_data.download_source()
    assert not raw.exists()


def test_prepared_csv_line_endings_are_os_independent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Explicit CRLF keeps the pinned preparation hash identical on every OS."""
    frame = pd.DataFrame(
        {
            "customerID": ["c1", "c2"],
            "gender": ["Male", "Female"],
            "Churn": ["No", "Yes"],
        }
    )
    expected_bytes = b"customerID,gender,Churn\r\nc1,Male,No\r\nc2,Female,Yes\r\n"
    expected_hash = hashlib.sha256(expected_bytes).hexdigest()

    # No workbook download: a tiny in-memory frame and a no-op shape check.
    # pandas otherwise uses os.linesep, so simulate a Linux/macOS runner.
    monkeypatch.setattr(prepare_data.pd, "read_excel", lambda *args, **kwargs: frame)
    monkeypatch.setattr(prepare_data, "_check_frame", lambda _frame: None)
    monkeypatch.setattr(prepare_data, "PREPARED_SHA256", expected_hash)
    monkeypatch.setattr(os, "linesep", "\n")

    prepared = tmp_path / "data" / "processed" / "churn_dataset.csv"
    workbook = tmp_path / "data" / "raw" / "02-Churn-Dataset.xlsx"
    assert prepare_data._prepare_from_verified_workbook(workbook, prepared) == prepared

    payload = prepared.read_bytes()
    assert payload == expected_bytes
    assert payload.count(b"\r\n") == 3  # header + two rows
    assert payload.count(b"\n") == payload.count(b"\r\n")  # no bare LF
    manifest = json.loads(prepare_data._manifest_path(prepared).read_text(encoding="utf-8"))
    assert manifest["prepared_sha256"] == expected_hash


def _write_synthetic_prepared_csv(destination: Path) -> None:
    """Build a shape-correct CSV without the case workbook (offline test)."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {column: ["placeholder"] * EXPECTED_ROWS for column in EXPECTED_COLUMNS}
    ).to_csv(destination, index=False)


def test_prepared_csv_without_provenance_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A legacy/standalone CSV cannot be reused without a provenance sidecar."""
    prepared = tmp_path / "data" / "processed" / "churn_dataset.csv"
    _write_synthetic_prepared_csv(prepared)
    monkeypatch.setattr(prepare_data, "PREPARED_PATH", prepared)

    with pytest.raises(RuntimeError, match="no provenance manifest"):
        ensure_dataset()
    assert prepared.exists()


def test_tampered_prepared_csv_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An edited CSV is refused instead of feeding both reproducibility runs."""
    prepared = tmp_path / "data" / "processed" / "churn_dataset.csv"
    _write_synthetic_prepared_csv(prepared)
    synthetic_hash = prepare_data._sha256(prepared)
    # The production pin is the byte-exact real CSV; pin this fixture instead.
    monkeypatch.setattr(prepare_data, "PREPARED_SHA256", synthetic_hash)
    prepare_data._write_prepared_manifest(prepared)
    monkeypatch.setattr(prepare_data, "PREPARED_PATH", prepared)

    frame = pd.read_csv(prepared)
    frame.loc[0, "tenure"] = 999
    frame.to_csv(prepared, index=False)

    with pytest.raises(RuntimeError, match="modified or is incomplete"):
        ensure_dataset()
    assert prepare_data._sha256(prepared) != synthetic_hash
