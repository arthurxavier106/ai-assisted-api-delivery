# Reference architecture

How to give an API platform team AI assistance without losing control of security, cost or
governance. Six building blocks, one rule: every AI call and every tool call goes through the
same gateway, and nothing reaches production without the same contract checks a human change gets.

```mermaid
flowchart LR
    subgraph clients["Who asks"]
        IDE["Developers<br/>IDE assistants"]
        PIPE["Delivery pipeline<br/>docs and test steps"]
        AGENT["Migration agent<br/>LangGraph"]
    end

    subgraph gateway["AI gateway"]
        AUTH["Identity and<br/>access per team"]
        GUARD["Guardrails<br/>secrets, PII, injection"]
        BUDGET["Token budgets<br/>and cost per team"]
        ROUTE["Model routing"]
    end

    subgraph tools["MCP layer"]
        CATALOG["API catalog"]
        GOV["Governance<br/>contract checks"]
        DOCS["Standards search"]
        PUBLISH["Gateway<br/>management API"]
    end

    LLM["LLM providers"]
    KNOW["Knowledge layer<br/>chunks, embeddings,<br/>vector store"]
    OBS["Observability<br/>traces, cost, evals"]

    IDE --> gateway
    PIPE --> gateway
    AGENT --> gateway
    gateway --> LLM
    gateway --> tools
    DOCS --> KNOW
    gateway -. logs and metrics .-> OBS
```

## The building blocks

| Block | What it does | Page |
|---|---|---|
| AI in the IDE | Assistants help developers write, review and document code, with access only to approved tools. | [ai-in-the-ide.md](ai-in-the-ide.md) |
| AI gateway | Single door for LLM and MCP traffic: identity, guardrails, budgets, routing and logs. | [ai-gateway.md](ai-gateway.md) |
| MCP layer | Turns platform capabilities (catalog, governance, publishing, docs) into tools an assistant can call. | [mcp-layer.md](mcp-layer.md) |
| Knowledge layer | RAG over the team's own documentation, so answers follow internal standards without training a model. | [knowledge-rag.md](knowledge-rag.md) |
| Delivery pipeline | Contract gate, AI-generated contract tests, AI-drafted docs and a human approval before production. | [delivery-pipeline.md](delivery-pipeline.md) |
| Migration agent | Ticket-driven agent that moves APIs between gateways by following the written standards. | [migration-agent.md](migration-agent.md) |

Cross-cutting: [observability and cost](observability-and-cost.md), [security guardrails](../security/guardrails.md)
and the [architecture decision records](../adr/README.md) that explain why it is built this way.

## Design principles

1. **One door.** Assistants, agents and pipelines never call a model provider or an internal system directly.
   The gateway is where identity, guardrails, budgets and audit live, so they cannot be skipped.
2. **Tools over prompts.** Anything an assistant needs from the platform is an MCP tool with a contract,
   not a paragraph pasted into a prompt. Tools can be versioned, permissioned and tested.
3. **Documentation is the source of behaviour.** Agents read the same standards people read. Changing the
   standard is a reviewed pull request, and the next run follows it.
4. **The contract decides.** Generated code, tests and docs are welcome, but the approved OpenAPI contract
   and the governance rules decide what is correct.
5. **Humans approve production.** Agents prepare changes and evidence. A named person approves anything that
   reaches production, and the approval is stored with the change.

## Request flows

**A developer asks the IDE assistant how to publish an API.** The assistant calls the model through the
gateway; the gateway strips secrets from the context, checks the team's budget and logs the call. The model
asks for the `search_standards` tool; the gateway authorizes the tool for that developer and the MCP server
answers from the knowledge layer. The answer cites the standard it used.

**A pipeline deploys a new version.** The contract gate lints the OpenAPI document with the governance rules.
After the dev deploy, contract tests (including AI-generated cases) check real responses against the
contract. An LLM drafts the consumer documentation through the gateway and opens a pull request. The
production stage waits for the governance approval, deploys, and compares the published contract with the
approved one.

**A migration ticket arrives.** The [migration agent](migration-agent.md) generates the contract from the
legacy export, maps policies by reading the policy mapping standard, checks governance and stops for a
human approval before it publishes through the gateway's management API.
