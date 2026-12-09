# MCP layer

The Model Context Protocol (MCP) is how assistants and agents call platform capabilities. Think of it as
"APIs for AI": each server exposes tools with typed inputs and outputs, and any MCP client can use them.

## Servers in this reference

The reference implementation ships one server, `api-delivery-tools` ([src/aiad/mcp_server.py](../../src/aiad/mcp_server.py)):

| Tool | Purpose | Who may call it |
|---|---|---|
| `search_standards` | Search the team standards (knowledge layer). | Everyone |
| `validate_spec` | Structural validation of an OpenAPI 3.1 document. | Everyone |
| `check_governance` | Check a contract against the governance rules. | Everyone |
| `publish_api` | Publish a contract and its policies to the target gateway. | Pipelines and the migration agent, after approval |
| `get_published_api` | Read back what the gateway has for an API. | Everyone |

Run it locally with `aiad serve` (stdio) or `aiad serve --http` (Streamable HTTP on port 8000).

## Design rules for tools

1. **Task-shaped, not endpoint-shaped.** `check_governance(spec)` is one tool, even if it wraps several
   internal calls. Assistants pick tools by description; fewer, clearer tools work better.
2. **Structured results.** Tools return JSON objects with stable fields, never prose to be parsed.
3. **Safe by default.** Read tools are open; write tools are few, authorized at the gateway and refuse
   unsafe input themselves (for example, `publish_api` refuses a contract that fails governance even if the
   caller skipped the check).
4. **One server per domain.** Catalog, governance and publishing can live together for a platform team;
   unrelated domains get their own servers and owners.
5. **Generated where possible.** Many gateways can expose an existing API as MCP tools from its OpenAPI
   contract. Hand-written servers are for logic that does not exist as an API yet.

## Testing tools

Every tool is tested in-process through a real MCP client session
([tests/test_mcp_server.py](../../tests/test_mcp_server.py)), including an end-to-end migration that reaches
all tools over MCP. Before publishing a server, also run 20 to 30 real questions from the team and check that
the assistant picks the right tool.
