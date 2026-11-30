"""Offline regression tests for the deployment host configuration."""

import json
from pathlib import Path


HOST = Path(__file__).resolve().parents[1] / "host.json"


def test_required_binding_bundle() -> None:
    config = json.loads(HOST.read_text(encoding="utf-8"))
    assert config["extensionBundle"] == {
        "id": "Microsoft.Azure.Functions.ExtensionBundle",
        "version": "[4.0.0, 5.0.0)",
    }


def test_queue_delivery_configuration() -> None:
    config = json.loads(HOST.read_text(encoding="utf-8"))
    queue = config["extensions"]["queues"]
    assert queue["messageEncoding"] == "base64"
    assert queue["maxDequeueCount"] == 5
    assert queue["batchSize"] == 1
    assert queue["visibilityTimeout"] == "00:00:30"
