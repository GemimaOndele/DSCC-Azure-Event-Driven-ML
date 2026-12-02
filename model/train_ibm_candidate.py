"""Local IBM sample candidate; no automatic download, no release publication."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

from train import FEATURES_PATH, ROOT, train_model

IBM_COMMIT = "d5371f5d83a446ad5673cbcca3b814b926491f8a"
IBM_URL = (
    "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/"
    f"{IBM_COMMIT}/data/Telco-Customer-Churn.csv"
)
IBM_SHA256 = "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91"
IBM_GIT_BLOB = "3de7a612d1609f25f21a455bda77948729369002"
CANDIDATE_VERSION = "1.2.0"


def verified_input(csv_path: Path, contract: dict) -> str:
    raw = csv_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    git_blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if digest != IBM_SHA256 or git_blob != IBM_GIT_BLOB:
        raise ValueError("CSV differs from the pinned official IBM source.")
    frame = pd.read_csv(csv_path)
    names = [entry["name"] for entry in contract["features"]]
    if frame.columns.tolist() != ["customerID", *names, "Churn"]:
        raise ValueError("Unexpected columns for the existing 19-feature contract.")
    if len(frame) != 7043 or frame["customerID"].nunique() != 7043:
        raise ValueError("Unexpected row count or duplicate identifiers.")
    if frame["Churn"].value_counts().to_dict() != {"No": 5174, "Yes": 1869}:
        raise ValueError("Unexpected class distribution.")
    return digest


def build_candidate(csv_path: Path, output_dir: Path) -> dict:
    output_dir = output_dir.resolve()
    if output_dir == ROOT or output_dir.is_relative_to(ROOT):
        raise ValueError("Use an output directory outside this repository.")
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError("Use a new or empty output directory.")
    contract = json.loads(FEATURES_PATH.read_text(encoding="utf-8"))
    digest = verified_input(csv_path, contract)
    contract["model_version"] = CANDIDATE_VERSION
    contract["source_dataset"] = "Official IBM Telco Customer Churn sample (candidate)"
    contract["notes"] = [
        "19 model inputs; customerID and Churn are not model inputs.",
        "Independent retraining on the IBM sample, not the PwC/Forage workbook.",
        "Candidate only; integration and artifact publication are separate decisions.",
    ]
    metrics = train_model(
        csv_path, contract, output_dir, CANDIDATE_VERSION, (),
        write_test_split=False,
    )
    (output_dir / "features.json").write_text(
        json.dumps(contract, indent=2), encoding="utf-8"
    )
    manifest = {
        "source_url": IBM_URL,
        "source_commit": IBM_COMMIT,
        "source_sha256": digest,
        "source_git_blob": IBM_GIT_BLOB,
        "candidate_version": CANDIDATE_VERSION,
        "status": "local_candidate_not_release",
        "source_description": "IBM sample dataset, fictional telecom company",
        "publication_status": "not_approved_by_this_experiment",
    }
    (output_dir / "provenance.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_candidate(args.csv, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
