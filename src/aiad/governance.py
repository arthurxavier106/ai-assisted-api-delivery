"""Governance contract checks for OpenAPI documents.

Rules and severities come from a YAML contract (src/aiad/data/contract.yaml by default),
so the team changes policy in one reviewed file instead of in code.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
KEBAB_SEGMENT = re.compile(r"^(?:[a-z0-9]+(?:-[a-z0-9]+)*|\{[A-Za-z][A-Za-z0-9]*\})$")
CAMEL_CASE = re.compile(r"^[a-z][a-zA-Z0-9]*$")
VERSIONED_SERVER = re.compile(r"^https://.+/v\d+/?$")
ERROR_REF = "#/components/schemas/Error"


@dataclass(frozen=True)
class Violation:
    rule: str
    severity: str
    location: str
    message: str


@dataclass
class GovernanceReport:
    contract: str
    contract_version: str
    violations: list[Violation] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(v.severity == "error" for v in self.violations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract": self.contract,
            "contract_version": self.contract_version,
            "passed": self.passed,
            "errors": sum(v.severity == "error" for v in self.violations),
            "warnings": sum(v.severity == "warning" for v in self.violations),
            "violations": [asdict(v) for v in self.violations],
        }


def load_contract(path: str | Path | None = None) -> dict[str, Any]:
    if path is None:
        text = resources.files("aiad").joinpath("data/contract.yaml").read_text(encoding="utf-8")
    else:
        text = Path(path).read_text(encoding="utf-8")
    return yaml.safe_load(text)


def _operations(spec: dict[str, Any]):
    for path, item in spec.get("paths", {}).items():
        for method in HTTP_METHODS:
            if method in item:
                yield path, method, item[method]


def check_governance(spec: dict[str, Any], contract: dict[str, Any] | None = None) -> GovernanceReport:
    """Check an OpenAPI document against the governance contract."""
    contract = contract or load_contract()
    rules = contract["rules"]
    verbs = {verb.lower() for verb in contract.get("verbs", [])}
    report = GovernanceReport(contract=contract["contract"], contract_version=str(contract["version"]))

    def flag(rule: str, location: str, message: str) -> None:
        if rule in rules:
            report.violations.append(Violation(rule, rules[rule]["severity"], location, message))

    info = spec.get("info", {})
    if not SEMVER.match(str(info.get("version", ""))):
        flag("INFO-001", "info.version", f"'{info.get('version')}' is not MAJOR.MINOR.PATCH")
    if not info.get("contact", {}).get("email"):
        flag("INFO-002", "info.contact.email", "No owning team email")

    servers = spec.get("servers", [])
    if not servers or not all(VERSIONED_SERVER.match(server.get("url", "")) for server in servers):
        urls = ", ".join(server.get("url", "") for server in servers) or "none"
        flag("SRV-001", "servers", f"Server URL must be https and end with /v<major>: {urls}")

    global_security = spec.get("security")
    for path in spec.get("paths", {}):
        segments = [segment for segment in path.strip("/").split("/") if segment]
        for segment in segments:
            if not KEBAB_SEGMENT.match(segment):
                flag("PATH-001", path, f"Segment '{segment}' is not lowercase kebab-case")
            words = re.split(r"[-_]|(?<=[a-z])(?=[A-Z])", segment.strip("{}"))
            if not segment.startswith("{") and words and words[0].lower() in verbs:
                flag("PATH-002", path, f"Segment '{segment}' starts with the verb '{words[0].lower()}'")

    for path, method, operation in _operations(spec):
        where = f"{method.upper()} {path}"
        operation_id = operation.get("operationId")
        if not operation_id or not CAMEL_CASE.match(operation_id):
            flag("OP-001", where, f"operationId '{operation_id}' is missing or not camelCase")
        if not operation.get("summary"):
            flag("OP-002", where, "Missing summary")

        responses = operation.get("responses", {})
        if not any(code.startswith("4") for code in responses) or "500" not in responses:
            flag("OP-003", where, "Needs at least one 4xx response and a 500 response")
        for code, response in responses.items():
            if code[0] in "45":
                schema = response.get("content", {}).get("application/json", {}).get("schema", {})
                if schema.get("$ref") != ERROR_REF:
                    flag("ERR-001", f"{where} {code}", "Error response does not use the shared Error schema")

        security = operation.get("security", global_security)
        if not security and not operation.get("x-public", False):
            flag("SEC-001", where, "Operation is not secured")

    return report
