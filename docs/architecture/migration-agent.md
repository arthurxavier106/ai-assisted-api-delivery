# Migration agent

Moving hundreds of APIs from one gateway to another is repetitive, error-prone work: read the legacy
definition, write the contract, translate policies, check standards, publish, verify. The migration agent
does it one ticket at a time, following the written standards, and stops for a person whenever it should.

## Flow

```mermaid
flowchart TD
    T["Ticket"] --> L["load_ticket"]
    L --> G["generate_spec<br/>OpenAPI 3.1 from the export"]
    G --> V["validate_spec<br/>MCP tool"]
    V -- invalid --> X["blocked<br/>with errors"]
    V -- valid --> S["retrieve_standards<br/>RAG through MCP"]
    S --> M["map_policies<br/>from the documented table"]
    M -- policy not documented --> X
    M -- all mapped --> C["check_governance<br/>MCP tool"]
    C -- violations --> X
    C -- passed --> H["human_approval<br/>interrupt"]
    H -- rejected --> R["rejected"]
    H -- approved --> P["publish<br/>gateway management API via MCP"]
    P --> F["verify<br/>read back and compare"]
    F --> D["published"]
```

The graph is built with LangGraph in [src/aiad/agent.py](../../src/aiad/agent.py). Every node is a small
function with explicit state, so a run can be inspected, replayed and audited step by step. See
[ADR 0004](../adr/0004-graph-workflow-for-migrations.md) for why it is a graph and not a free-form agent.

## What makes it safe

- **It follows the documentation, not its own memory.** Policy translation comes from the
  [policy mapping standard](../standards/policy-mapping.md), retrieved through the knowledge layer. A policy
  with no documented mapping stops the ticket for a human decision.
- **Governance is checked twice.** The agent calls `check_governance` before asking for approval, and the
  `publish_api` tool refuses non-compliant contracts on its own.
- **Nothing publishes without a person.** `human_approval` pauses the graph with a LangGraph interrupt and
  only resumes with an explicit decision from a named reviewer.
- **It verifies its own work.** After publishing it reads the API back from the gateway and compares the
  version and policies with what was approved.

## Run it

```bash
make setup
.venv/bin/aiad migrate examples/tickets/TCK-101.yaml            # asks before publishing
.venv/bin/aiad migrate examples/tickets/TCK-101.yaml --via-mcp  # same run, tools over MCP
make demo                                                       # all three example tickets
```

| Ticket | What happens |
|---|---|
| `TCK-101` Orders API | Clean export: contract generated, 3 policies mapped, governance passed, approved, published and verified. |
| `TCK-102` Invoices API | Blocked by governance: version not semver, no owner, verb in the path, operationId not camelCase. |
| `TCK-103` Shipments API | Blocked for a person: a `customScript` policy has no row in the policy mapping standard. |

## Where the model fits

The reference runs deterministically so it can be tested offline. In production, an LLM helps in the steps
that need judgement: translating unusual policies by reading the standards, explaining governance failures
to the requesting team, and drafting the ticket summary. It reaches the same MCP tools through the AI gateway,
and the graph keeps it inside the same checks and the same approval step.
