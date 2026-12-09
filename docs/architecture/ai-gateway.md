# AI gateway

The AI gateway is an API gateway whose backends are model providers and MCP servers. Teams that already run
an API management platform usually extend it (most vendors now ship AI gateway features), while others put
an open-source LLM proxy such as LiteLLM in front of the providers. The capabilities matter more than the
product.

## Responsibilities

| Capability | Why it lives in the gateway |
|---|---|
| Identity per person and team | Every call is attributable. Budgets, tool permissions and audit all hang off identity. |
| Tool authorization | A developer may search standards but not publish to production; the agent may publish only after approval. |
| Guardrails | Secrets and personal data are removed or blocked before a request leaves the company. |
| Token budgets and rate limits | Cost is capped per team and per use case, and runaway loops are cut off. |
| Model routing | Cheap models for simple tasks, stronger ones for hard ones, with a fallback when a provider is down. |
| Logging and tracing | Prompts, tool calls, latency and cost land in one place for audit and tuning. |

## MCP behind the gateway

MCP servers are published on the gateway like any other API: they get a route, an authentication policy,
rate limits and logs. Clients connect to `https://ai-gateway.example.com/mcp/<server>`; the server itself is
not reachable from developer machines. See [ADR 0001](../adr/0001-ai-gateway-in-front-of-llms-and-mcp.md).

## Guardrails at the door

Guardrails run on the way in and on the way out:

- **In:** secret patterns (the same rules as [templates/guardrails/gitleaks.toml](../../templates/guardrails/gitleaks.toml)),
  personal data patterns, and prompt-injection markers in content fetched by tools.
- **Out:** responses that contain secrets or personal data are blocked, and tool calls that the caller is not
  allowed to make are refused even if the model asks for them.

## Starting small

1. Route all model traffic through the gateway with identity and logging. Nothing else yet.
2. Add budgets per team once a month of cost data exists.
3. Add the secret guardrail, then personal data, then tool authorization as MCP servers arrive.
