"""Two ways for the agent to reach its tools, behind one interface."""

from __future__ import annotations

import json
from typing import Any, Protocol

from aiad.toolkit import Toolkit


class ToolClient(Protocol):
    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]: ...


class LocalTools:
    """Calls the toolkit in-process. Useful in CI and in unit tests."""

    def __init__(self, toolkit: Toolkit) -> None:
        self.toolkit = toolkit

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self.toolkit.call(name, arguments)


class McpTools:
    """Calls the same tools through an MCP client session.

    The session can point at an in-process server (tests), a local stdio server, or a
    remote server published behind the AI gateway.
    """

    def __init__(self, client: Any) -> None:
        self.client = client

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = await self.client.call_tool(name, arguments)
        if getattr(result, "is_error", False) or getattr(result, "isError", False):
            raise RuntimeError(f"Tool {name} failed: {_text(result)}")
        structured = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
        if isinstance(structured, dict):
            # Servers wrap non-object return values as {"result": ...}; ours always return objects.
            return structured.get("result", structured) if set(structured) == {"result"} else structured
        return json.loads(_text(result))


def _text(result: Any) -> str:
    return "".join(getattr(block, "text", "") for block in getattr(result, "content", []))
