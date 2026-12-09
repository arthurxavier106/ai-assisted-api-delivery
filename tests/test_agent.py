from aiad.agent import build_graph, run_ticket
from aiad.clients import LocalTools


def approve(reviewer="reviewer@example.com"):
    requests = []

    async def decide(request):
        requests.append(request)
        return {"approved": True, "reviewer": reviewer}

    decide.requests = requests
    return decide


async def reject(request):
    return {"approved": False, "reviewer": "reviewer@example.com", "comment": "wait for the freeze to end"}


async def never_called(request):
    raise AssertionError("the agent asked for approval on a ticket that should have stopped earlier")


async def test_happy_path_waits_for_approval_then_publishes_and_verifies(toolkit, orders_export):
    approver = approve()
    graph = build_graph(LocalTools(toolkit))

    result = await run_ticket(graph, {"id": "TCK-1", "export": orders_export}, approver)

    assert result["status"] == "published"
    assert result["deployment"]["api_id"] == "orders-api-v1"
    assert result["verification"] == {"found": True, "version_matches": True, "policies_match": True}
    assert len(approver.requests) == 1
    assert approver.requests[0]["governance"] == {"passed": True, "errors": 0, "warnings": 0}
    assert toolkit.gateway.get("orders-api-v1")["policies"][0]["type"] == "api-key-validation"


async def test_rejection_stops_before_anything_is_published(toolkit, orders_export):
    result = await run_ticket(
        build_graph(LocalTools(toolkit)), {"id": "TCK-2", "export": orders_export}, reject
    )

    assert result["status"] == "rejected"
    assert result["reason"] == "wait for the freeze to end"
    assert "deployment" not in result
    assert toolkit.gateway.get("orders-api-v1") is None


async def test_governance_failure_blocks_the_ticket_without_asking_anyone(toolkit, invoices_export):
    result = await run_ticket(
        build_graph(LocalTools(toolkit)), {"id": "TCK-3", "export": invoices_export}, never_called
    )

    assert result["status"] == "blocked"
    assert result["reason"].startswith("governance violations:")
    assert "PATH-002" in result["reason"]
    assert toolkit.gateway.get("invoices-api-v2") is None


async def test_undocumented_policy_blocks_the_ticket(toolkit, shipments_export):
    result = await run_ticket(
        build_graph(LocalTools(toolkit)), {"id": "TCK-4", "export": shipments_export}, never_called
    )

    assert result["status"] == "blocked"
    assert result["reason"] == "no mapping in the standards for: customScript"
    assert "governance" not in result


async def test_run_log_tells_the_story_in_order(toolkit, orders_export):
    result = await run_ticket(
        build_graph(LocalTools(toolkit)), {"id": "TCK-5", "export": orders_export}, approve()
    )

    log = result["log"]
    assert log[0].startswith("TCK-5: loaded export for Orders API")
    assert [line.split(" ")[0] for line in log[1:]] == [
        "generated",
        "spec",
        "retrieved",
        "policies:",
        "governance",
        "approved",
        "published",
        "verified",
    ]
