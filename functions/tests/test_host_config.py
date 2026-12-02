"""Offline regression tests for the deployment host configuration."""

import inspect
import json
from pathlib import Path

from function_app import app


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


def test_function_bindings_match_python_signatures() -> None:
    """Prevent worker indexing failures from mismatched decorator names."""
    functions = {f.get_function_name(): f for f in app.get_functions()}
    assert set(functions) == {"dispatcher", "worker", "recent"}
    expected = {"dispatcher": "event", "worker": "message", "recent": "request"}
    for name, function in functions.items():
        parameters = set(inspect.signature(function.get_user_function()).parameters)
        bindings = {binding.get_dict_repr()["name"] for binding in function.get_bindings()}
        bindings.discard("$return")
        assert parameters == bindings == {expected[name]}, name
