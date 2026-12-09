# 0001. All LLM and MCP traffic goes through the AI gateway

- Status: Accepted
- Date: 2026-12-09

## Context

Developers, pipelines and agents all want to call models and internal tools. Left alone, each team wires its
own provider key and its own MCP servers. That spreads credentials, makes cost invisible and leaves no single
place to enforce guardrails or to answer "who sent what to which model?".

## Options

1. **Direct access with guidelines.** Fast to start; no enforcement, no shared audit, keys everywhere.
2. **Per-team proxies.** Some control, but every team rebuilds identity, budgets and guardrails.
3. **One AI gateway for models and MCP servers.** Central identity, guardrails, budgets, routing and logs.
   Needs an owner and becomes critical infrastructure.

## Decision

Option 3. Model providers and MCP servers are backends of the AI gateway. Clients hold gateway tokens tied
to their identity, never provider keys or internal credentials.

## Consequences

- Guardrails, budgets and audit cannot be skipped, and they are implemented once.
- MCP servers are not reachable from developer machines; tool permissions are enforced at the door.
- The gateway is a dependency of every AI use case. It needs high availability, a clear owner and a
  fallback route per model.
- Watch: gateway latency added per call, and teams trying to work around it (a sign the gateway is missing
  something they need).
