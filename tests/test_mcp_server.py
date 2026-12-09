from mcp import Client

from aiad.agent import build_graph, run_ticket
from aiad.clients import McpTools
from aiad.mcp_server import build_server
from aiad.spec import generate_openapi
from aiad.toolkit import TOOL_NAMES


async def test_server_lists_the_toolkit(toolkit):
    async with Client(build_server(toolkit)) as client:
        tools = await client.list_tools()

    assert {tool.name for tool in tools.tools} == set(TOOL_NAMES)


async def test_governance_tool_returns_structured_data(toolkit, invoices_export):
    async with Client(build_server(toolkit)) as client:
        report = await McpTools(client).call("check_governance", {"spec": generate_openapi(invoices_export)})

    assert report["passed"] is False
    assert any(v["rule"] == "PATH-002" for v in report["violations"])


async def test_publish_refuses_a_non_compliant_contract(toolkit, invoices_export):
    async with Client(build_server(toolkit)) as client:
        result = await McpTools(client).call(
            "publish_api",
            {"spec": generate_openapi(invoices_export), "policies": [], "environment": "production"},
        )

    assert result["status"] == "refused"
    assert toolkit.gateway.get("invoices-api-v2") is None


async def test_agent_runs_end_to_end_through_mcp(toolkit, orders_export):
    async def approve(request):
        return {"approved": True, "reviewer": "reviewer@example.com"}

    async with Client(build_server(toolkit)) as client:
        result = await run_ticket(
            build_graph(McpTools(client)), {"id": "TCK-MCP", "export": orders_export}, approve
        )

    assert result["status"] == "published"
    assert toolkit.gateway.get("orders-api-v1")["revision"] == 1
