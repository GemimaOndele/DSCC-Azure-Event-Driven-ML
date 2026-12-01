"""Fail closed when a deployed DSCC service is not ready (stdlib only)."""
import argparse
import json
from pathlib import Path


def check_api(health: dict, version: dict, expected_api: str, expected_model: str) -> None:
    if health.get("status") != "ok" or health.get("model_loaded") is not True:
        raise ValueError("API health/model readiness failed")
    if version.get("api_version") != expected_api or version.get("model_version") != expected_model:
        raise ValueError("API or model version does not match the release")


def check_functions(names: list) -> None:
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        raise ValueError("Unexpected function list")
    detected = {name.rsplit("/", 1)[-1] for name in names}
    missing = {"dispatcher", "worker", "recent"} - detected
    if missing:
        raise ValueError("Missing deployed functions: " + ", ".join(sorted(missing)))


def check_recent(payload: dict) -> None:
    count, limit, results = payload.get("count"), payload.get("limit"), payload.get("results")
    if (
        type(count) is not int
        or type(limit) is not int
        or not isinstance(results, list)
        or not 1 <= limit <= 20
        or count != len(results)
        or not 0 <= count <= limit
    ):
        raise ValueError("Unexpected /api/recent response contract")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="check", required=True)
    api = sub.add_parser("api")
    api.add_argument("health", type=Path)
    api.add_argument("version", type=Path)
    api.add_argument("expected_api")
    api.add_argument("expected_model")
    functions = sub.add_parser("functions")
    functions.add_argument("names", type=Path)
    recent = sub.add_parser("recent")
    recent.add_argument("payload", type=Path)
    args = parser.parse_args()
    try:
        if args.check == "api":
            check_api(load(args.health), load(args.version), args.expected_api, args.expected_model)
        elif args.check == "functions":
            check_functions(load(args.names))
        else:
            check_recent(load(args.payload))
    except (ValueError, TypeError, AttributeError, OSError) as exc:
        # Never print a raw application payload or a client record.
        parser.exit(1, f"Readiness verification failed: {type(exc).__name__}\n")
    print(f"Readiness check {args.check}: OK")


if __name__ == "__main__":
    main()
