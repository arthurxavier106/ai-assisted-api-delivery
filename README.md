# AI-Assisted API Delivery

[![ci](https://github.com/arthurxavier106/ai-assisted-api-delivery/actions/workflows/ci.yml/badge.svg)](https://github.com/arthurxavier106/ai-assisted-api-delivery/actions/workflows/ci.yml)

A reference architecture, with working code, for giving an API platform team AI assistance without losing
control of security, cost or governance: assistants in the IDE, an AI gateway, MCP tools, RAG over the team's
own standards, an AI-assisted delivery pipeline and a ticket-driven migration agent built with LangGraph.

```mermaid
flowchart LR
    IDE["IDE assistants"] --> GW["AI gateway<br/>identity, guardrails,<br/>budgets, logs"]
    PIPE["Delivery pipeline"] --> GW
    AGENT["Migration agent<br/>(LangGraph)"] --> GW
    GW --> LLM["LLM providers"]
    GW --> MCP["MCP tools<br/>catalog, governance,<br/>standards, publishing"]
    MCP --> RAG["Knowledge layer<br/>(RAG)"]
```

## Start here

| If you want to... | Read |
|---|---|
| See the whole picture | [Reference architecture](docs/architecture/overview.md) |
| Understand the migration agent | [Migration agent](docs/architecture/migration-agent.md) |
| Know why it is built this way | [Architecture decision records](docs/adr/README.md) |
| Set up your own machine | [Developer setup](docs/onboarding/developer-setup.md) |
| Review the security model | [Guardrails](docs/security/guardrails.md) |
| Roll it out to a team | [Adoption playbook](docs/playbook/adoption.md) |
| Reuse the pipeline and rules | [templates/](templates/) |

## Run it in two minutes

```bash
make setup      # Python 3.11+, creates .venv
make test       # 34 tests: contract generation, governance, RAG, MCP server, agent paths
make demo       # three migration tickets: one published, two stopped for the right reasons
```

A single ticket, asking you before it publishes:

```bash
.venv/bin/aiad migrate examples/tickets/TCK-101.yaml
```

```text
Run log
  - TCK-101: loaded export for Orders API 1.4.0
  - generated OpenAPI 3.1 with 3 operations
  - spec valid
  - retrieved 4 standards passages: Policy mapping > Policy mapping table; ...
  - policies: 3 mapped using policy-mapping.md > Policy mapping > Policy mapping table
  - governance api-governance 1.0.0: 0 errors, 0 warnings
  - approved by cli
  - published orders-api-v1 rev 1 to production
  - verified on the target gateway

Status: published
```

Add `--via-mcp` to run the same ticket with every tool reached through an MCP session, or start the server
with `make serve` and connect any MCP client to `http://127.0.0.1:8000/mcp`.

## What is inside

| Path | Contents |
|---|---|
| [docs/architecture/](docs/architecture/) | One page per building block, with diagrams |
| [docs/adr/](docs/adr/) | Decisions and their trade-offs |
| [docs/standards/](docs/standards/) | The team standards the agent reads through RAG (policy mapping, API design, migration checklist) |
| [src/aiad/](src/aiad/) | Reference implementation: contract generation, governance rules, retrieval, MCP server, LangGraph agent, contract checks |
| [templates/](templates/) | Azure DevOps and GitHub Actions pipelines, Spectral ruleset, gitleaks rules, MCP client config, contract test |
| [examples/](examples/) | Synthetic legacy gateway exports and migration tickets |
| [tests/](tests/) | Unit and end-to-end tests, including a full migration over MCP |

## Principles

1. **One door.** Every model and tool call goes through the AI gateway, so identity, guardrails, budgets and
   audit cannot be skipped.
2. **Tools over prompts.** Platform capabilities are MCP tools with contracts, not text pasted into prompts.
3. **Documentation is the source of behaviour.** Agents follow the written standards; changing a standard
   changes the next run.
4. **The contract decides.** Generated code, tests and docs are checked against the approved OpenAPI contract
   and one governance rule set.
5. **Humans approve production.** Agents prepare the change and the evidence; a named person approves.

## About

Built by Arthur Salles Xavier, Solutions Architect (integration, API platforms, hybrid cloud and applied AI).
The patterns come from leading API gateway migrations and developer AI enablement for enterprise teams.
Everything in this repository is vendor-neutral, and all data is synthetic.

Licensed under the [MIT License](LICENSE).
