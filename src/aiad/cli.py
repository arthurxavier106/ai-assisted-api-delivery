"""Command line entry point.

aiad migrate examples/tickets/TCK-101.yaml            # asks before publishing
aiad migrate examples/tickets/TCK-101.yaml --approve  # demo: approve automatically
aiad migrate examples/tickets/TCK-101.yaml --via-mcp  # same run, tools reached over MCP
aiad search "rate limit policy"
aiad serve [--http] [--port 8000]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from aiad.agent import build_graph, run_ticket
from aiad.clients import LocalTools, McpTools
from aiad.mcp_server import build_server
from aiad.spec import generate_openapi
from aiad.toolkit import Toolkit

DEFAULT_REGISTRY = Path(".aiad") / "registry.json"


def _load_ticket(path: Path) -> dict[str, Any]:
    ticket = yaml.safe_load(path.read_text(encoding="utf-8"))
    ticket["_base_dir"] = str(path.parent)
    return ticket


def _approver(mode: str | None):
    async def decide(request: dict[str, Any]) -> dict[str, Any]:
        print("\nApproval needed")
        print(json.dumps(request, indent=2))
        if mode == "approve":
            print("-> approved (--approve)")
            return {"approved": True, "reviewer": "cli --approve"}
        if mode == "reject":
            print("-> rejected (--reject)")
            return {
                "approved": False,
                "reviewer": "cli --reject",
                "comment": "rejected from the command line",
            }
        answer = input("Publish? [y/N] ").strip().lower()
        return {"approved": answer in {"y", "yes"}, "reviewer": "cli"}

    return decide


async def _migrate(args: argparse.Namespace) -> int:
    toolkit = Toolkit.default(registry_file=args.registry)
    ticket = _load_ticket(Path(args.ticket))
    approver = _approver("approve" if args.approve else "reject" if args.reject else None)

    if args.via_mcp:
        from mcp import Client

        async with Client(build_server(toolkit)) as client:
            result = await run_ticket(build_graph(McpTools(client)), ticket, approver)
    else:
        result = await run_ticket(build_graph(LocalTools(toolkit)), ticket, approver)

    print("\nRun log")
    for line in result.get("log", []):
        print(f"  - {line}")
    status = result.get("status")
    print(f"\nStatus: {status}" + (f" ({result['reason']})" if result.get("reason") else ""))
    if result.get("governance", {}).get("violations"):
        print("Governance findings:")
        for v in result["governance"]["violations"]:
            print(f"  [{v['severity']}] {v['rule']} {v['location']}: {v['message']}")
    return 0 if status == "published" else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aiad", description="AI-assisted API delivery reference")
    sub = parser.add_subparsers(dest="command", required=True)

    migrate = sub.add_parser("migrate", help="run the migration agent for one ticket")
    migrate.add_argument("ticket")
    decision = migrate.add_mutually_exclusive_group()
    decision.add_argument("--approve", action="store_true", help="approve automatically (demo only)")
    decision.add_argument("--reject", action="store_true", help="reject automatically")
    migrate.add_argument("--via-mcp", action="store_true", help="reach the tools through an MCP session")
    migrate.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="target gateway registry file")

    spec = sub.add_parser("spec", help="print the OpenAPI document generated from a source export")
    spec.add_argument("export")

    search = sub.add_parser("search", help="search the team standards")
    search.add_argument("query")
    search.add_argument("-k", type=int, default=3)

    serve = sub.add_parser("serve", help="run the MCP server")
    serve.add_argument("--http", action="store_true", help="Streamable HTTP instead of stdio")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--registry", default=str(DEFAULT_REGISTRY))

    args = parser.parse_args(argv)
    if args.command == "migrate":
        return asyncio.run(_migrate(args))
    if args.command == "spec":
        export = json.loads(Path(args.export).read_text(encoding="utf-8"))
        print(json.dumps(generate_openapi(export), indent=2))
        return 0
    if args.command == "search":
        for passage in Toolkit.default().search_standards(args.query, args.k)["passages"]:
            print(f"[{passage['score']}] {passage['source']} > {passage['heading']}")
        return 0
    server = build_server(Toolkit.default(registry_file=args.registry))
    if args.http:
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run("stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
