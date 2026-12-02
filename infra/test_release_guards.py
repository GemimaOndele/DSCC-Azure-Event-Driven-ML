"""Regression tests of the actual release shell and bootstrap credential code.

No Azure, registry or real credentials: all external commands are doubles.
"""
import contextlib
import getpass
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest
from unittest.mock import patch
import warnings

ROOT = Path(__file__).resolve().parents[1]
A = "sha256:" + "a" * 64
B = "sha256:" + "b" * 64


def release_script():
    source = (ROOT / ".github/workflows/release-ibm.yml").read_text()
    step = source.split("      - name: Publish only the validated IBM image to existing private GHCR\n", 1)[1]
    return textwrap.dedent(step.split("        run: |\n", 1)[1].split("\n      - ", 1)[0])


class ReleaseGuards(unittest.TestCase):
    def run_release(self, commit=A, version=A, privacy="401", after="401"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mock = root / "bin"
            mock.mkdir()
            (root / "ibm-candidate").mkdir()
            (root / "ibm-candidate/model-1.2.0.onnx").write_bytes(b"fake model")
            (root / "summary").touch()
            scripts = {
                "docker": """#!/bin/bash
case "$1" in
login|logout|tag|push) exit 0 ;;
manifest) echo 'manifest unknown' >&2; exit 1 ;;
image) echo 123 ;;
buildx)
  case "$4" in
    *:1.2.0) value="$VERSION_DIGEST" ;;
    *) value="$COMMIT_DIGEST" ;;
  esac
  printf 'Name: mock\\nMediaType: mock\\nDigest: %s\\n  Digest: sha256:ignored-child\\n' "$value"
  ;;
*) exit 99 ;;
esac
""",
                "curl": """#!/bin/bash
if [[ -f "$RUNNER_TEMP/checked" ]]; then
  printf '%s' "$AFTER_PRIVACY"
else
  touch "$RUNNER_TEMP/checked"
  printf '%s' "$PRIVACY"
fi
""",
            }
            for name, script in scripts.items():
                target = mock / name
                target.write_text(script)
                target.chmod(0o700)
            env = dict(os.environ, PATH=str(mock) + os.pathsep + os.environ["PATH"],
                       RUNNER_TEMP=tmp, GITHUB_STEP_SUMMARY=str(root / "summary"),
                       GITHUB_REPOSITORY="test/repo", GITHUB_ACTOR="test",
                       GITHUB_SHA="c" * 40, GHCR_TOKEN="fake-token",
                       COMMIT_DIGEST=commit, VERSION_DIGEST=version,
                       PRIVACY=privacy, AFTER_PRIVACY=after)
            result = subprocess.run(["bash", "-c", release_script()], env=env,
                                    capture_output=True, text=True, timeout=15)
            evidence = root / "ibm-release-evidence.txt"
            return result.returncode, evidence.read_text() if evidence.exists() else None

    def test_equal_remote_digests(self):
        code, evidence = self.run_release()
        self.assertEqual(code, 0)
        self.assertIn("ghcr.io/test/repo/churn-api@" + A, evidence)

    def test_reject_mismatch_missing_and_malformed(self):
        for commit, version in ((A, B), ("", A), ("bad", "bad"), (A, "")):
            with self.subTest(commit=commit, version=version):
                code, evidence = self.run_release(commit, version)
                self.assertNotEqual(code, 0)
                self.assertIsNone(evidence)

    def test_privacy_failure_blocks_evidence_before_and_after_push(self):
        for privacy, after in (("200", "401"), ("401", "200"), ("000", "401")):
            with self.subTest(privacy=privacy, after=after):
                code, evidence = self.run_release(privacy=privacy, after=after)
                self.assertNotEqual(code, 0)
                self.assertIsNone(evidence)


class TerminalGuards(unittest.TestCase):
    def test_credential_modes_and_warning(self):
        source = (ROOT / "infra/bootstrap.sh").read_text()
        snippet = source.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        names = ("DSCC_REGION", "DSCC_STORAGE", "DSCC_PREFIX", "DSCC_FUNCTION",
                 "DSCC_IMAGE", "DSCC_REGISTRY_MODE", "DSCC_COSMOS_ENDPOINT",
                 "DSCC_DASHBOARD_ORIGIN", "DSCC_EXPOSURE_APPROVAL")
        for fail in (False, True):
            with self.subTest(warning=fail), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "params.json"
                tty_in = io.StringIO("test-user\n")
                tty_out = io.StringIO()
                modes = []
                real_open = open

                def fake_open(path, mode="r", *args, **kwargs):
                    if path == "/dev/tty":
                        modes.append(mode)
                        return {"r": tty_in, "w": tty_out}[mode]
                    return real_open(path, mode, *args, **kwargs)

                def password(prompt, stream=None):
                    self.assertIs(stream, tty_out)
                    if fail:
                        warnings.warn("cannot hide input", getpass.GetPassWarning)
                    return "fake-token"

                env = {name: "test" for name in names}
                env["DSCC_REGISTRY_MODE"] = "private"
                with patch.dict(os.environ, env), patch("sys.argv", ["-", str(output)]), \
                     patch("builtins.open", side_effect=fake_open), \
                     patch("getpass.getpass", side_effect=password), \
                     contextlib.redirect_stdout(io.StringIO()) as stdout:
                    if fail:
                        with self.assertRaises(getpass.GetPassWarning):
                            exec(compile(snippet, "bootstrap", "exec"), {})
                        self.assertFalse(output.exists())
                    else:
                        exec(compile(snippet, "bootstrap", "exec"), {})
                        params = json.loads(output.read_text())["parameters"]
                        self.assertEqual(params["registryPassword"]["value"], "fake-token")
                        self.assertEqual(params["registryUsername"]["value"], "test-user")
                    self.assertNotIn("fake-token", stdout.getvalue())
                self.assertEqual(modes, ["r", "w"])


if __name__ == "__main__":
    unittest.main()
