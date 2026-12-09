"""The tools the agent (and any MCP client) can use.

Each tool returns plain JSON-ready data. The same functions back the MCP server and the
in-process client, so the agent behaves the same whether it runs inside the pipeline or
talks to the tools through the AI gateway.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aiad.gateway import TargetGateway
from aiad.governance import check_governance, load_contract
from aiad.knowledge import StandardsIndex
from aiad.spec import validate_openapi

TOOL_NAMES = ("search_standards", "validate_spec", "check_governance", "publish_api", "get_published_api")


@dataclass
class Toolkit:
    index: StandardsIndex
    gateway: TargetGateway
    contract: dict[str, Any] = field(default_factory=load_contract)

    @classmethod
    def default(
        cls,
        standards_dir: str | Path | None = None,
        registry_file: str | Path | None = None,
        contract_file: str | Path | None = None,
    ) -> Toolkit:
        return cls(
            index=StandardsIndex.from_directory(standards_dir),
            gateway=TargetGateway(registry_file),
            contract=load_contract(contract_file),
        )

    def search_standards(self, query: str, k: int = 3) -> dict[str, Any]:
        return {"query": query, "passages": [p.to_dict() for p in self.index.search(query, k)]}

    def validate_spec(self, spec: dict[str, Any]) -> dict[str, Any]:
        errors = validate_openapi(spec)
        return {"valid": not errors, "errors": errors}

    def check_governance(self, spec: dict[str, Any]) -> dict[str, Any]:
        return check_governance(spec, self.contract).to_dict()

    def publish_api(
        self, spec: dict[str, Any], policies: list[dict[str, Any]], environment: str = "production"
    ) -> dict[str, Any]:
        report = check_governance(spec, self.contract)
        if not report.passed:  # the gateway side refuses non-compliant contracts too
            return {"status": "refused", "reason": "governance", "governance": report.to_dict()}
        return self.gateway.publish(spec, policies, environment)

    def get_published_api(self, api_id: str) -> dict[str, Any]:
        api = self.gateway.get(api_id)
        return {"found": api is not None, "api": api}

    def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in TOOL_NAMES:
            raise ValueError(f"Unknown tool: {name}")
        return getattr(self, name)(**arguments)
