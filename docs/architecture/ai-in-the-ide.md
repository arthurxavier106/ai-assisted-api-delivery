# AI in the IDE

Developers use assistants such as Claude Code or Cursor every day. The goal is to make that use safe
by default and useful for platform work, not to ban it or let it run unmanaged.

## What the assistant can reach

The assistant talks to models and tools only through the AI gateway. Its MCP configuration lists remote
servers published on the gateway, never direct credentials to internal systems:

```json
{
  "mcpServers": {
    "api-delivery-tools": {
      "type": "http",
      "url": "https://ai-gateway.example.com/mcp/api-delivery-tools",
      "headers": { "Authorization": "Bearer ${AI_GATEWAY_TOKEN}" }
    }
  }
}
```

The full example is in [templates/mcp/mcp.example.json](../../templates/mcp/mcp.example.json). Each developer
gets a personal gateway token tied to their team, so access, budgets and audit are per person.

## What it is good for on an API platform team

- Drafting OpenAPI changes and asking `check_governance` before opening a pull request.
- Explaining an unfamiliar policy or integration by searching the team standards.
- Writing contract test cases that the pipeline then runs against the approved contract.
- Reviewing a pull request for consistency with the API design standards.

## Rules of use

- Code the assistant reads passes the same secret scan as a commit (see [guardrails](../security/guardrails.md)).
  A token in a config file is caught before it reaches a model.
- No production data in prompts. Debugging uses synthetic or masked samples.
- Generated code is reviewed like any other code. The assistant is an author, not a reviewer of its own work.
- Prefer tools to pasted context. If the same context gets pasted every week, it should become an MCP tool
  or a document in the knowledge layer.

## Setting it up

The step-by-step setup for a new developer is in [onboarding/developer-setup.md](../onboarding/developer-setup.md).
