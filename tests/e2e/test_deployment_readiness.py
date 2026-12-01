"""Offline regression tests for deployment readiness (no Azure requests)."""
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "verify_deployment", Path(__file__).resolve().parents[2] / "infra" / "verify_deployment.py"
)
assert SPEC is not None and SPEC.loader is not None
verify = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify)


def test_api_ready():
    verify.check_api(
        {"status": "ok", "model_loaded": True},
        {"api_version": "1.1.0+sha", "model_version": "1.1.0"},
        "1.1.0+sha", "1.1.0",
    )


def test_api_rejects_unloaded_model_and_wrong_version():
    with pytest.raises(ValueError):
        verify.check_api(
            {"status": "ok", "model_loaded": False},
            {"api_version": "1.1.0", "model_version": "1.1.0"},
            "1.1.0", "1.1.0",
        )
    with pytest.raises(ValueError):
        verify.check_api(
            {"status": "ok", "model_loaded": True},
            {"api_version": "1.0.0", "model_version": "1.0.0"},
            "1.1.0", "1.1.0",
        )


def test_function_discovery():
    verify.check_functions(["app/dispatcher", "app/worker", "app/recent"])
    verify.check_functions(["dispatcher", "worker", "recent"])
    for names in ([], ["app/recent"], None, ["dispatcher", "worker", None]):
        with pytest.raises(ValueError):
            verify.check_functions(names)


def test_recent_valid_and_invalid():
    verify.check_recent({"count": 0, "limit": 20, "results": []})
    verify.check_recent({"count": 1, "limit": 20, "results": [{}]})
    for payload in (
        {"count": 1, "limit": 20, "results": []},
        {"count": 0, "limit": 21, "results": []},
        {"count": True, "limit": 20, "results": [{}]},
        {"count": 0, "limit": 20, "results": {}},
    ):
        with pytest.raises(ValueError):
            verify.check_recent(payload)
