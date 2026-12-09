"""Ticket-driven API migration agent built as a LangGraph state machine.

One ticket, one run. Every step is a node with a clear input and output, so the run can be
replayed, audited and stopped at any point:

    load_ticket -> generate_spec -> validate_spec -> retrieve_standards -> map_policies
        -> check_governance -> human_approval -> publish -> verify

The agent never publishes on its own: `human_approval` pauses the graph with an interrupt
and only an explicit approval resumes it towards `publish`.
"""

from __future__ import annotations

import json
import operator
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from aiad.clients import ToolClient
from aiad.knowledge import Passage
from aiad.policies import map_policies
from aiad.spec import generate_openapi

STANDARDS_QUERIES = (
    "policy mapping source policy target policy",
    "error responses shared error schema",
)


def _count(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


class MigrationState(TypedDict, total=False):
    ticket: dict[str, Any]
    export: dict[str, Any]
    spec: dict[str, Any]
    spec_errors: list[str]
    standards: list[dict[str, Any]]
    policies: list[dict[str, Any]]
    unmapped: list[dict[str, Any]]
    governance: dict[str, Any]
    approval: dict[str, Any]
    deployment: dict[str, Any]
    verification: dict[str, Any]
    status: str
    reason: str
    log: Annotated[list[str], operator.add]


def _load_export(ticket: dict[str, Any]) -> dict[str, Any]:
    if "export" in ticket:
        return ticket["export"]
    path = Path(ticket["source_export"])
    if not path.is_absolute():
        path = Path(ticket.get("_base_dir", ".")) / path
    return json.loads(path.read_text(encoding="utf-8"))


def build_graph(tools: ToolClient, *, target_base_url: str = "https://api.example.com", checkpointer=None):
    async def load_ticket(state: MigrationState) -> dict[str, Any]:
        ticket = state["ticket"]
        export = _load_export(ticket)
        return {
            "export": export,
            "status": "running",
            "log": [f"{ticket['id']}: loaded export for {export['api']['name']} {export['api']['version']}"],
        }

    async def generate_spec(state: MigrationState) -> dict[str, Any]:
        spec = generate_openapi(state["export"], target_base_url=target_base_url)
        operations = sum(len(item) for item in spec["paths"].values())
        return {"spec": spec, "log": [f"generated OpenAPI 3.1 with {_count(operations, 'operation')}"]}

    async def validate_spec(state: MigrationState) -> dict[str, Any]:
        result = await tools.call("validate_spec", {"spec": state["spec"]})
        if not result["valid"]:
            return {
                "spec_errors": result["errors"],
                "status": "blocked",
                "reason": "invalid OpenAPI document",
                "log": [f"spec invalid: {len(result['errors'])} errors"],
            }
        return {"spec_errors": [], "log": ["spec valid"]}

    async def retrieve_standards(state: MigrationState) -> dict[str, Any]:
        passages: list[dict[str, Any]] = []
        for query in STANDARDS_QUERIES:
            found = await tools.call("search_standards", {"query": query, "k": 2})
            for passage in found["passages"]:
                if passage not in passages:
                    passages.append(passage)
        headings = "; ".join(p["heading"] for p in passages)
        return {
            "standards": passages,
            "log": [f"retrieved {_count(len(passages), 'standards passage')}: {headings}"],
        }

    async def map_policies_node(state: MigrationState) -> dict[str, Any]:
        passages = [
            Passage(p["source"], p["heading"], p["text"], p.get("score", 0.0)) for p in state["standards"]
        ]
        result = map_policies(state["export"].get("policies", []), passages)
        update: dict[str, Any] = {"policies": result.mapped, "unmapped": result.unmapped}
        if not result.complete:
            kinds = ", ".join(p.get("type", "?") for p in result.unmapped)
            update |= {
                "status": "blocked",
                "reason": f"no mapping in the standards for: {kinds}",
                "log": [f"policies: {len(result.mapped)} mapped, unmapped {kinds}"],
            }
        else:
            update["log"] = [f"policies: {len(result.mapped)} mapped using {', '.join(result.references)}"]
        return update

    async def check_governance(state: MigrationState) -> dict[str, Any]:
        report = await tools.call("check_governance", {"spec": state["spec"]})
        summary = f"governance {report['contract']} {report['contract_version']}: "
        summary += f"{_count(report['errors'], 'error')}, {_count(report['warnings'], 'warning')}"
        update: dict[str, Any] = {"governance": report, "log": [summary]}
        if not report["passed"]:
            rules = sorted({v["rule"] for v in report["violations"] if v["severity"] == "error"})
            update |= {"status": "blocked", "reason": f"governance violations: {', '.join(rules)}"}
        return update

    async def human_approval(state: MigrationState) -> dict[str, Any]:
        spec = state["spec"]
        decision = interrupt(
            {
                "ticket": state["ticket"]["id"],
                "api": f"{spec['info']['title']} {spec['info']['version']}",
                "environment": state["ticket"].get("target_environment", "production"),
                "operations": sorted(f"{m.upper()} {p}" for p, item in spec["paths"].items() for m in item),
                "policies": state["policies"],
                "governance": {k: state["governance"][k] for k in ("passed", "errors", "warnings")},
                "question": "Publish this API to the target gateway?",
            }
        )
        approved = bool(decision.get("approved"))
        approval = {
            "approved": approved,
            "reviewer": decision.get("reviewer", "unknown"),
            "comment": decision.get("comment", ""),
        }
        update: dict[str, Any] = {
            "approval": approval,
            "log": [f"{'approved' if approved else 'rejected'} by {approval['reviewer']}"],
        }
        if not approved:
            update |= {"status": "rejected", "reason": approval["comment"] or "rejected by reviewer"}
        return update

    async def publish(state: MigrationState) -> dict[str, Any]:
        environment = state["ticket"].get("target_environment", "production")
        deployment = await tools.call(
            "publish_api", {"spec": state["spec"], "policies": state["policies"], "environment": environment}
        )
        update: dict[str, Any] = {"deployment": deployment}
        if deployment.get("status") != "published":
            update |= {"status": "failed", "reason": f"gateway refused: {deployment.get('reason')}"}
            update["log"] = ["publish refused by the target gateway"]
        else:
            update["log"] = [
                f"published {deployment['api_id']} rev {deployment['revision']} to {environment}"
            ]
        return update

    async def verify(state: MigrationState) -> dict[str, Any]:
        found = await tools.call("get_published_api", {"api_id": state["deployment"]["api_id"]})
        api = found.get("api") or {}
        checks = {
            "found": bool(found.get("found")),
            "version_matches": api.get("version") == state["spec"]["info"]["version"],
            "policies_match": api.get("policies") == state["policies"],
        }
        if all(checks.values()):
            return {"verification": checks, "status": "published", "log": ["verified on the target gateway"]}
        failed = ", ".join(name for name, ok in checks.items() if not ok)
        return {
            "verification": checks,
            "status": "failed",
            "reason": f"verification failed: {failed}",
            "log": [f"verification failed: {failed}"],
        }

    def proceed_unless_stopped(state: MigrationState) -> str:
        return "stop" if state.get("status") in {"blocked", "rejected", "failed"} else "next"

    graph = StateGraph(MigrationState)
    graph.add_node("load_ticket", load_ticket)
    graph.add_node("generate_spec", generate_spec)
    graph.add_node("validate_spec", validate_spec)
    graph.add_node("retrieve_standards", retrieve_standards)
    graph.add_node("map_policies", map_policies_node)
    graph.add_node("check_governance", check_governance)
    graph.add_node("human_approval", human_approval)
    graph.add_node("publish", publish)
    graph.add_node("verify", verify)

    graph.add_edge(START, "load_ticket")
    graph.add_edge("load_ticket", "generate_spec")
    graph.add_edge("generate_spec", "validate_spec")
    graph.add_conditional_edges(
        "validate_spec", proceed_unless_stopped, {"next": "retrieve_standards", "stop": END}
    )
    graph.add_edge("retrieve_standards", "map_policies")
    graph.add_conditional_edges(
        "map_policies", proceed_unless_stopped, {"next": "check_governance", "stop": END}
    )
    graph.add_conditional_edges(
        "check_governance", proceed_unless_stopped, {"next": "human_approval", "stop": END}
    )
    graph.add_conditional_edges("human_approval", proceed_unless_stopped, {"next": "publish", "stop": END})
    graph.add_conditional_edges("publish", proceed_unless_stopped, {"next": "verify", "stop": END})
    graph.add_edge("verify", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


Approver = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


async def run_ticket(graph, ticket: dict[str, Any], approver: Approver) -> dict[str, Any]:
    """Run one ticket to completion, asking `approver` whenever the graph pauses for a human."""
    config = {"configurable": {"thread_id": ticket["id"]}}
    result = await graph.ainvoke({"ticket": ticket, "log": []}, config)
    while result.get("__interrupt__"):
        decision = await approver(result["__interrupt__"][0].value)
        result = await graph.ainvoke(Command(resume=decision), config)
    return result
