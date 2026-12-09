"""Turn a legacy gateway export into an OpenAPI 3.1 contract and validate it.

The export format is deliberately simple and synthetic. Real gateways export far more
detail, but the shape of the problem is the same: operations, schemas and policies that
have to become a standard, reviewable contract before anything moves.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from openapi_spec_validator import OpenAPIV31SpecValidator

ERROR_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["code", "message"],
    "properties": {
        "code": {"type": "string", "description": "Stable, machine-readable error code."},
        "message": {"type": "string", "description": "Human-readable explanation."},
        "traceId": {"type": "string", "description": "Correlation id for support."},
    },
}

# Error responses every operation gets, as required by docs/standards/api-design-standards.md
STANDARD_ERRORS: dict[str, str] = {
    "400": "Invalid request",
    "401": "Missing or invalid credentials",
    "429": "Rate limit exceeded",
    "500": "Unexpected error",
}

_PATH_PARAM = re.compile(r"{([^}]+)}")


def _resolve_refs(node: Any) -> Any:
    """Replace the export's short `{"ref": "Name"}` form with OpenAPI `$ref` pointers."""
    if isinstance(node, dict):
        if set(node) == {"ref"}:
            return {"$ref": f"#/components/schemas/{node['ref']}"}
        return {key: _resolve_refs(value) for key, value in node.items()}
    if isinstance(node, list):
        return [_resolve_refs(item) for item in node]
    return node


def _schema_ref(name: str) -> dict[str, str]:
    return {"$ref": f"#/components/schemas/{name}"}


def _security(policies: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, list[str]]]]:
    schemes: dict[str, Any] = {}
    requirements: list[dict[str, list[str]]] = []
    for policy in policies:
        if policy.get("type") == "apiKey":
            schemes["apiKeyAuth"] = {
                "type": "apiKey",
                "in": "header",
                "name": policy.get("header", "X-API-Key"),
            }
            requirements.append({"apiKeyAuth": []})
        elif policy.get("type") == "oauth2":
            scopes = {scope: scope for scope in policy.get("scopes", [])}
            schemes["oauth2"] = {
                "type": "oauth2",
                "flows": {"clientCredentials": {"tokenUrl": policy["tokenUrl"], "scopes": scopes}},
            }
            requirements.append({"oauth2": list(scopes)})
    return schemes, requirements


def _operation(op: dict[str, Any], secured: bool, tag: str) -> dict[str, Any]:
    parameters: list[dict[str, Any]] = [
        {"name": name, "in": "path", "required": True, "schema": {"type": "string"}}
        for name in _PATH_PARAM.findall(op["path"])
    ]
    for query in op.get("query", []):
        parameters.append(
            {
                "name": query["name"],
                "in": "query",
                "required": bool(query.get("required", False)),
                "schema": {"type": query.get("type", "string")},
            }
        )

    responses: dict[str, Any] = {}
    for status, response in op.get("responses", {}).items():
        entry: dict[str, Any] = {"description": response.get("description", "Response")}
        if response.get("schema"):
            entry["content"] = {"application/json": {"schema": _schema_ref(response["schema"])}}
        elif not status.startswith("2"):
            entry["content"] = {"application/json": {"schema": _schema_ref("Error")}}
        responses[status] = entry
    for status, description in STANDARD_ERRORS.items():
        if status == "401" and not secured:
            continue
        responses.setdefault(
            status,
            {"description": description, "content": {"application/json": {"schema": _schema_ref("Error")}}},
        )

    operation: dict[str, Any] = {"tags": [tag], "responses": responses}
    if op.get("operationId"):
        operation["operationId"] = op["operationId"]
    if op.get("summary"):
        operation["summary"] = op["summary"]
    if op.get("description"):
        operation["description"] = op["description"]
    if parameters:
        operation["parameters"] = parameters
    if op.get("body"):
        operation["requestBody"] = {
            "required": True,
            "content": {"application/json": {"schema": _schema_ref(op["body"])}},
        }
    return operation


def generate_openapi(
    export: dict[str, Any], *, target_base_url: str = "https://api.example.com"
) -> dict[str, Any]:
    """Build an OpenAPI 3.1 document from a legacy gateway export."""
    api = export["api"]
    policies = export.get("policies", [])
    schemes, requirements = _security(policies)

    info: dict[str, Any] = {"title": api["name"], "version": str(api["version"])}
    if api.get("description"):
        info["description"] = api["description"]
    if api.get("owner"):
        info["contact"] = {"email": api["owner"]}

    paths: dict[str, dict[str, Any]] = {}
    for op in export.get("operations", []):
        operation = _operation(op, secured=bool(requirements), tag=api["name"])
        paths.setdefault(op["path"], {})[op["method"].lower()] = operation

    schemas = _resolve_refs(copy.deepcopy(export.get("schemas", {})))
    schemas["Error"] = ERROR_SCHEMA

    spec: dict[str, Any] = {
        "openapi": "3.1.0",
        "info": info,
        "servers": [{"url": f"{target_base_url.rstrip('/')}{api['basePath']}"}],
        "tags": [{"name": api["name"], "description": api.get("description", api["name"])}],
        "paths": paths,
        "components": {"schemas": schemas},
    }
    if schemes:
        spec["components"]["securitySchemes"] = schemes
        spec["security"] = requirements
    return spec


def validate_openapi(spec: dict[str, Any]) -> list[str]:
    """Return every structural error in the document (an empty list means it is valid)."""
    errors = []
    for error in OpenAPIV31SpecValidator(spec).iter_errors():
        location = "/".join(str(part) for part in error.absolute_path) or "(root)"
        errors.append(f"{location}: {error.message}")
    return errors
