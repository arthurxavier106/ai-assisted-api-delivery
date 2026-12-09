"""Check real responses against the OpenAPI contract.

AI-generated API tests stay honest when the assertion is not written by the model: the model
writes the request, and this helper checks the response body against the schema the
governance team approved. Used by templates/testing/test_api_contract.py in dev and staging.
"""

from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator


def response_schema(spec: dict[str, Any], path: str, method: str, status: int | str) -> dict[str, Any]:
    operation = spec["paths"][path][method.lower()]
    response = operation["responses"].get(str(status))
    if response is None:
        raise KeyError(f"{method.upper()} {path} does not declare a {status} response")
    return response.get("content", {}).get("application/json", {}).get("schema", {})


def validate_response(
    spec: dict[str, Any], path: str, method: str, status: int | str, body: Any
) -> list[str]:
    """Return contract violations for one response (an empty list means it matches)."""
    try:
        schema = response_schema(spec, path, method, status)
    except KeyError as error:
        return [str(error.args[0])]
    root = {**schema, "components": spec.get("components", {})}
    errors = []
    for error in Draft202012Validator(root).iter_errors(body):
        location = "/".join(str(part) for part in error.absolute_path) or "(body)"
        errors.append(f"{location}: {error.message}")
    return errors
