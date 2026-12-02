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


def _workflow_step(name):
    import textwrap

    workflow = (Path(__file__).resolve().parents[2] / ".github/workflows/deploy.yml").read_text()
    step = workflow.split("      - name: " + name + "\n", 1)[1]
    return textwrap.dedent(step.split("        run: |\n", 1)[1].split("\n      - ", 1)[0])


@pytest.mark.parametrize("scenario,expected", [
    ("ok", True), ("wrong-image", False), ("deploy-failed", False),
    ("missing-functions", False), ("invalid-recent", False), ("http-error", False),
])
def test_functions_only_workflow_guards(tmp_path, scenario, expected):
    """Run actual workflow Bash with local command doubles, never Azure."""
    import os
    import subprocess

    root = Path(__file__).resolve().parents[2]
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    log = tmp_path / "calls"
    summary = tmp_path / "summary"
    summary.touch()
    mocks = {
        "az": """#!/bin/bash
echo "$*" >> "$CALLS"
case "$1 $2" in
'containerapp update') exit 99 ;;
'containerapp show')
  case "$*" in
    *containers*) if [[ "$SCENARIO" == wrong-image ]]; then echo wrong; else echo "$IMAGE_DIGEST"; fi ;;
    *fqdn*) echo api.invalid ;;
    *) exit 98 ;;
  esac ;;
'functionapp show') echo /subscriptions/mock/resourceGroups/mock/providers/Microsoft.Web/sites/mock ;;
'functionapp deployment') [[ "$SCENARIO" != deploy-failed ]] ;;
'functionapp log') echo 'mock deployment diagnostic' ;;
'rest --method')
  case "$*" in
    *properties.state*) echo Running ;;
    *properties.defaultHostName*) echo functions.invalid ;;
    *'/functions?'*) if [[ "$SCENARIO" == missing-functions ]]; then echo '[]'; else echo '["dispatcher","worker","recent"]'; fi ;;
    *) exit 97 ;;
  esac ;;
*) exit 96 ;;
esac
""",
        "curl": """#!/bin/bash
case "$*" in
  */health) echo '{"status":"ok","model_loaded":true}' ;;
  */version) echo '{"api_version":"1.2.0+mock","model_version":"1.2.0"}' ;;
  */api/recent)
    if [[ "$SCENARIO" == http-error ]]; then exit 22; fi
    if [[ "$SCENARIO" == invalid-recent ]]; then echo '{"count":1,"limit":20,"results":[]}'; else echo '{"count":0,"limit":20,"results":[]}'; fi ;;
  *) exit 95 ;;
esac
""",
        "sleep": "#!/bin/bash\nexit 0\n",
    }
    for name, script in mocks.items():
        p = fake_bin / name
        p.write_text(script)
        p.chmod(0o700)
    env = dict(os.environ, PATH=str(fake_bin) + os.pathsep + os.environ["PATH"],
               CALLS=str(log), SCENARIO=scenario, RUNNER_TEMP=str(tmp_path),
               GITHUB_STEP_SUMMARY=str(summary), AZURE_RG="mock", CONTAINER_APP="mock",
               FUNCTION_APP="mock", IMAGE_DIGEST="ghcr.io/mock@sha256:" + "a" * 64,
               RELEASE_VERSION="1.2.0+mock", EXPECTED_MODEL_VERSION="1.2.0")
    api_step = _workflow_step("Update existing Container App and verify the release")
    expression = "$" + "{{ inputs.deployment_target }}"
    assert expression in api_step
    api_step = api_step.replace(expression, "functions-only")
    functions_step = _workflow_step("Deploy existing Flex Consumption Function App")
    script = api_step + "\n" + functions_step
    result = subprocess.run(["bash", "-c", script], cwd=root, env=env,
                            capture_output=True, text=True, timeout=30)
    calls = log.read_text()
    assert "containerapp update" not in calls
    assert (result.returncode == 0) == expected, result.stdout + result.stderr
    if scenario == "wrong-image":
        assert "functionapp deployment" not in calls
    else:
        assert "functionapp deployment" in calls
    if scenario == "deploy-failed":
        assert "OneDeploy CLI failed" in result.stdout
        assert "Functions readiness attempt" not in result.stdout
    elif scenario in {"missing-functions", "invalid-recent", "http-error"}:
        assert "Functions readiness attempt 18/18" in result.stdout
        assert "Functions readiness failed" in result.stdout
    if expected:
        assert "Readiness check recent: OK" in result.stdout
        assert "End-to-end acceptance remains required" in summary.read_text()
    else:
        assert not summary.read_text()
