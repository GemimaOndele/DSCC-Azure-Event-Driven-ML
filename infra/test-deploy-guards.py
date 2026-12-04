"""Static safety gates for the manually dispatched Azure deployment workflow."""
from pathlib import Path

workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/deploy.yml").read_text()
required = (
    "github.ref == 'refs/heads/main'",
    "inputs.confirmation == 'DEPLOY-DSCC'",
    "vars.AZURE_DEPLOY_ENABLED == 'true'",
    "vars.IBM_MODEL_RELEASE_APPROVED == 'true'",
    "vars.GHCR_REGISTRY_MODE == 'private'",
    "vars.DSCC_EXPOSURE_APPROVAL == 'approved-synthetic-demo'",
    "environment: production",
    "id-token: write",
)
missing = [gate for gate in required if gate not in workflow]
assert not missing, f"Deployment safety gates missing: {missing}"
assert "public) echo" not in workflow, "Public registry path must not exist in production workflow"
assert "az containerapp update" in workflow
assert "az functionapp deployment source config-zip" in workflow
print("Deployment workflow safety gates verified.")
