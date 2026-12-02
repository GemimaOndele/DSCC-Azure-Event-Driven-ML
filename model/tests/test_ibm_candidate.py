"""Exercise the candidate path without downloading or using any external data."""
import hashlib
import json
import random
import sys
from pathlib import Path

import pandas as pd
import pytest

MODEL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL_DIR))
import train_ibm_candidate as candidate  # noqa: E402


def test_source_reference_is_pinned_to_the_verified_commit() -> None:
    assert candidate.IBM_COMMIT in candidate.IBM_URL
    assert candidate.IBM_URL.endswith("/data/Telco-Customer-Churn.csv")


@pytest.fixture
def fictitious_csv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    contract = json.loads((MODEL_DIR / "features.json").read_text(encoding="utf-8"))
    rng = random.Random(42)
    rows = []
    for i in range(7043):
        row = {"customerID": f"test-{i:05d}"}
        for feature in contract["features"]:
            name = feature["name"]
            if feature["kind"] == "categorical":
                row[name] = rng.choice(feature["allowed_values"])
            elif name == "SeniorCitizen":
                row[name] = rng.randrange(2)
            elif name == "tenure":
                row[name] = rng.randrange(73)
            elif name == "MonthlyCharges":
                row[name] = rng.uniform(20, 120)
            else:
                row[name] = row["tenure"] * row["MonthlyCharges"] if i >= 11 else ""
        row["Churn"] = "Yes" if i < 1869 else "No"
        rows.append(row)
    path = tmp_path / "synthetic_test_only.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    raw = path.read_bytes()
    # Only the test substitutes the fingerprints; production keeps the IBM pins.
    monkeypatch.setattr(candidate, "IBM_SHA256", hashlib.sha256(raw).hexdigest())
    monkeypatch.setattr(
        candidate, "IBM_GIT_BLOB",
        hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest(),
    )
    return path


def test_candidate_training_and_onnx_parity(fictitious_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "isolated"
    metrics = candidate.build_candidate(fictitious_csv, out)
    assert metrics["model_version"] == "1.2.0"
    assert metrics["dataset"]["rows"] == 7043
    assert len(metrics["features"]) == 19
    assert metrics["test_size"] == 1409
    assert metrics["onnx_max_probability_error"] < 1e-4
    assert (out / "model-1.2.0.onnx").is_file()
    assert (out / "model-1.2.0.joblib").is_file()
    assert not (out / "test_split.csv").exists()
    provenance = json.loads((out / "provenance.json").read_text())
    assert provenance["status"] == "local_candidate_not_release"
    assert provenance["source_commit"] == candidate.IBM_COMMIT
    assert candidate.IBM_COMMIT in provenance["source_url"]
    assert json.loads((out / "features.json").read_text())["model_version"] == "1.2.0"
    with pytest.raises(ValueError, match="empty output"):
        candidate.build_candidate(fictitious_csv, out)


def test_tampering_rejected(fictitious_csv: Path, tmp_path: Path) -> None:
    fictitious_csv.write_bytes(fictitious_csv.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="pinned official IBM source"):
        candidate.build_candidate(fictitious_csv, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_refuse_output_in_repository(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="outside this repository"):
        candidate.build_candidate(tmp_path / "missing.csv", candidate.ROOT / "model")
