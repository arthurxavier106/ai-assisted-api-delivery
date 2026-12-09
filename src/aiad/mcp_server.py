"""MCP server that exposes the delivery toolkit.

Run it locally over stdio (for an IDE assistant) or over Streamable HTTP behind the AI
gateway, which adds authentication, guardrails, rate limits and cost tracking:

    aiad serve                # stdio
    aiad serve --http         # http://127.0.0.1:8000/mcp
"""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer

from aiad.toolkit import Toolkit

INSTRUCTIONS = (
    "Tools for migrating and publishing APIs. Search the team standards before deciding how to "
    "map a policy, validate every OpenAPI document, and never publish a contract that fails governance."
)


def build_server(toolkit: Toolkit | None = None) -> MCPServer:
    tk = toolkit or Toolkit.default()
    server = MCPServer(name="api-delivery-tools", instructions=INSTRUCTIONS)

    @server.tool()
    def search_standards(query: str, k: int = 3) -> dict[str, Any]:
        """Search the team's API and migration standards. Returns the best matching passages."""
        return tk.search_standards(query, k)

    @server.tool()
    def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
        """Validate an OpenAPI 3.1 document and list every structural error."""
        return tk.validate_spec(spec)

    @server.tool()
    def check_governance(spec: dict[str, Any]) -> dict[str, Any]:
        """Check an OpenAPI document against the governance contract."""
        return tk.check_governance(spec)

    @server.tool()
    def publish_api(
        spec: dict[str, Any], policies: list[dict[str, Any]], environment: str = "production"
    ) -> dict[str, Any]:
        """Publish an approved API and its policies to the target gateway."""
        return tk.publish_api(spec, policies, environment)

    @server.tool()
    def get_published_api(api_id: str) -> dict[str, Any]:
        """Read back what the target gateway has for an API id."""
        return tk.get_published_api(api_id)

    return server
