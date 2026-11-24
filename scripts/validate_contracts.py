#!/usr/bin/env python3
"""Structural validation for packages/contracts/openapi.yaml.

Repo-level developer/CI aid; Agent A owns the canonical contract. Checks the
draft's structure, version and health-endpoint markers only — it does not prove
that the running service matches the contract.

Requires PyYAML (pinned in scripts/requirements.txt):

    python3 -m pip install -r scripts/requirements.txt
    python3 scripts/validate_contracts.py

Exit code 0 = structurally valid draft; 1 = failure with readable messages.
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print(
        "FAIL: PyYAML is required (python3 -m pip install -r scripts/requirements.txt)",
        file=sys.stderr,
    )
    sys.exit(1)

EXPECTED_API_VERSION = "3.0.3"
EXPECTED_CONTRACT_VERSION = "0.1.0-draft"
IMPLEMENTED_EVIDENCE = {"/health", "/ready"}
OPERATION_METHODS = ("get", "put", "post", "delete", "patch", "options", "head", "trace")
VALID_STATUSES = {"implemented", "draft", "planned"}


def collect_operations(paths: object) -> list[tuple[str, str, dict]]:
    operations: list[tuple[str, str, dict]] = []
    for path, path_item in (paths or {}).items():
        if not isinstance(path_item, dict):
            continue
        for key, value in path_item.items():
            if key in OPERATION_METHODS and isinstance(value, dict):
                operations.append((path, key, value))
    return operations


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    contract_path = repo_root / "packages" / "contracts" / "openapi.yaml"
    failures: list[str] = []

    if not contract_path.is_file():
        print(f"FAIL: {contract_path} not found", file=sys.stderr)
        return 1

    try:
        document = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        print(f"FAIL: {contract_path} is not valid YAML: {exc}", file=sys.stderr)
        return 1

    if not isinstance(document, dict):
        print("FAIL: contract root must be a mapping", file=sys.stderr)
        return 1

    api_version = str(document.get("openapi", ""))
    if not api_version.startswith(EXPECTED_API_VERSION):
        failures.append(f"openapi must be {EXPECTED_API_VERSION}.x, got {api_version or '<missing>'}")

    info = document.get("info")
    if not isinstance(info, dict):
        failures.append("info mapping is required")
    elif info.get("version") != EXPECTED_CONTRACT_VERSION:
        failures.append(
            f"info.version must be {EXPECTED_CONTRACT_VERSION!r} for this draft, "
            f"got {info.get('version')!r}"
        )

    raw_paths = document.get("paths")
    if not isinstance(raw_paths, dict):
        failures.append("paths must be a mapping")
        raw_paths = {}
    operations = collect_operations(raw_paths)
    if not operations:
        failures.append("paths must contain operations")
    for path, method, operation in operations:
        status = operation.get("x-supnum-status")
        if status not in VALID_STATUSES:
            failures.append(f"{method.upper()} {path}: missing/invalid x-supnum-status {status!r}")

    for path in sorted(IMPLEMENTED_EVIDENCE):
        get_op = raw_paths.get(path, {}).get("get") if isinstance(raw_paths, dict) else None
        if not isinstance(get_op, dict):
            failures.append(f"implemented endpoint GET {path} is missing")
        elif get_op.get("x-supnum-status") != "implemented":
            failures.append(f"GET {path}: expected x-supnum-status=implemented")

    schemes = (document.get("components") or {}).get("securitySchemes") or {}
    if "workerBearer" not in schemes:
        failures.append("components.securitySchemes.workerBearer is required")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        print(f"contract validation: FAIL ({contract_path.relative_to(repo_root)})")
        return 1

    implemented = [
        f"{method.upper()} {path}"
        for path, method, operation in operations
        if operation.get("x-supnum-status") == "implemented"
    ]
    planned = [
        f"{method.upper()} {path}"
        for path, method, operation in operations
        if operation.get("x-supnum-status") == "planned"
    ]
    print(f"{contract_path.relative_to(repo_root)}: OpenAPI {api_version}")
    print(f"info.version: {EXPECTED_CONTRACT_VERSION}")
    print(f"operations: {len(implemented)} implemented, {len(planned)} planned")
    print("contract validation: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
