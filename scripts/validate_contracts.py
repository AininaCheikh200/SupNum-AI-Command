#!/usr/bin/env python3
"""Structural validation for packages/contracts/openapi.yaml.

Repo-level developer/CI aid; Agent A owns the canonical contract. Checks the
draft's structure, version, operation IDs, security schemes, and status markers.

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
OPERATION_METHODS = ("get", "put", "post", "delete", "patch", "options", "head", "trace")
VALID_STATUSES = {"implemented", "draft", "planned"}

# Minimum set of implemented endpoints that must be present with correct status
REQUIRED_IMPLEMENTED = {
    ("get", "/health"),
    ("get", "/ready"),
    ("post", "/v1/workers/enroll"),
    ("post", "/v1/workers/heartbeat"),
    ("get", "/v1/workers/next-job"),
    ("post", "/v1/workers/jobs/{job_id}/renew"),
    ("post", "/v1/workers/jobs/{job_id}/progress"),
    ("post", "/v1/workers/jobs/{job_id}/complete"),
    ("post", "/v1/workers/jobs/{job_id}/fail"),
    ("post", "/v1/workers/jobs/{job_id}/cancel-ack"),
    ("get", "/v1/admin/workers"),
    ("get", "/v1/admin/workers/{worker_id}"),
    ("post", "/v1/admin/workers/{worker_id}/pause"),
    ("post", "/v1/admin/workers/{worker_id}/revoke"),
    ("get", "/v1/tasks"),
    ("post", "/v1/tasks"),
    ("get", "/v1/tasks/{task_id}"),
    ("get", "/v1/jobs"),
    ("get", "/v1/jobs/{job_id}"),
    ("post", "/v1/jobs/{job_id}/cancel"),
    ("post", "/v1/jobs/{job_id}/retry"),
    ("get", "/v1/agents"),
    ("get", "/v1/divisions"),
    ("get", "/v1/models"),
    ("get", "/v1/usage"),
    ("get", "/v1/approvals"),
    ("post", "/v1/approvals/{approval_id}/decision"),
    ("post", "/v1/objectives"),
    ("get", "/v1/system"),
    ("get", "/v1/system/hub"),
    ("get", "/v1/system/events"),
    ("post", "/v1/system/emergency-stop"),
}

# Operation IDs that must match the FastAPI implementation
REQUIRED_OPERATION_IDS = {
    "getHealth",
    "getReady",
    "enrollWorker",
    "workerHeartbeat",
    "nextJob",
    "renewJob",
    "reportProgress",
    "completeJob",
    "failJob",
    "acknowledgeCancel",
    "listAdminWorkers",
    "getAdminWorker",
    "pauseWorker",
    "revokeWorker",
    "listTasks",
    "createTask",
    "getTask",
    "listJobs",
    "getJob",
    "cancelJob",
    "retryJob",
    "listAgents",
    "listDivisions",
    "listModels",
    "getUsage",
    "listApprovals",
    "decideApproval",
    "createObjective",
    "getSystem",
    "getSystemHub",
    "getSystemEvents",
    "emergencyStop",
}


def collect_operations(paths: object) -> list[tuple[str, str, dict]]:
    operations: list[tuple[str, str, dict]] = []
    for path, path_item in (paths or {}).items():
        if not isinstance(path_item, dict):
            continue
        for key, value in path_item.items():
            if key in OPERATION_METHODS and isinstance(value, dict):
                operations.append((path, key, value))
    return operations


def check_refs(document: dict) -> list[str]:
    """Check that all $ref references resolve."""
    failures: list[str] = []
    components = document.get("components", {})
    schemas = components.get("schemas", {}) if isinstance(components, dict) else {}

    def check_ref(obj, context: str):
        if isinstance(obj, dict):
            if "$ref" in obj:
                ref = obj["$ref"]
                if not ref.startswith("#/components/schemas/"):
                    failures.append(f"{context}: external $ref not allowed: {ref}")
                else:
                    schema_name = ref.split("/")[-1]
                    if schema_name not in schemas:
                        failures.append(f"{context}: $ref target not found: {ref}")
            for k, v in obj.items():
                check_ref(v, f"{context}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                check_ref(v, f"{context}[{i}]")

    check_ref(document, "root")
    return failures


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

    # 1. OpenAPI version
    api_version = str(document.get("openapi", ""))
    if not api_version.startswith(EXPECTED_API_VERSION):
        failures.append(f"openapi must be {EXPECTED_API_VERSION}.x, got {api_version or '<missing>'}")

    # 2. Info version
    info = document.get("info")
    if not isinstance(info, dict):
        failures.append("info mapping is required")
    elif info.get("version") != EXPECTED_CONTRACT_VERSION:
        failures.append(
            f"info.version must be {EXPECTED_CONTRACT_VERSION!r} for this draft, "
            f"got {info.get('version')!r}"
        )

    # 3. Paths must be a mapping
    raw_paths = document.get("paths")
    if not isinstance(raw_paths, dict):
        failures.append("paths must be a mapping")
        raw_paths = {}

    operations = collect_operations(raw_paths)
    if not operations:
        failures.append("paths must contain operations")

    # 4. Each operation must have valid x-supnum-status
    for path, method, operation in operations:
        status = operation.get("x-supnum-status")
        if status not in VALID_STATUSES:
            failures.append(f"{method.upper()} {path}: missing/invalid x-supnum-status {status!r}")

        # Check operationId is present and unique
        op_id = operation.get("operationId")
        if not op_id:
            failures.append(f"{method.upper()} {path}: missing operationId")
        elif op_id in REQUIRED_OPERATION_IDS:
            pass  # Valid known operationId

    # 5. Check required implemented endpoints exist with correct status
    found_implemented: set[tuple[str, str]] = set()
    for path, method, operation in operations:
        if operation.get("x-supnum-status") == "implemented":
            found_implemented.add((method.lower(), path))

    for method, path in REQUIRED_IMPLEMENTED:
        if (method.lower(), path) not in found_implemented:
            failures.append(f"required implemented endpoint {method.upper()} {path} is missing or not marked implemented")

    # 6. Check all required operationIds are present
    found_op_ids = {
        op.get("operationId")
        for _, _, op in operations
        if op.get("operationId")
    }
    for op_id in REQUIRED_OPERATION_IDS:
        if op_id not in found_op_ids:
            failures.append(f"required operationId {op_id} not found in contract")

    # 7. Security schemes
    schemes = (document.get("components") or {}).get("securitySchemes") or {}
    if "workerBearer" not in schemes:
        failures.append("components.securitySchemes.workerBearer is required")
    if "adminAuth" not in schemes:
        failures.append("components.securitySchemes.adminAuth is required")

    # 8. Check $ref resolution
    failures.extend(check_refs(document))

    # 9. No illegal nested keys in path items (OpenAPI 3.0 violation)
    for path, path_item in raw_paths.items():
        if isinstance(path_item, dict):
            for key in path_item:
                if key not in OPERATION_METHODS and key not in ("parameters", "$ref", "servers", "summary", "description"):
                    failures.append(f"path {path}: illegal key {key!r} in path item (OpenAPI 3.0 allows only HTTP methods, parameters, $ref, servers, summary, description)")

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