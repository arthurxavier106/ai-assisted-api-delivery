# Architecture decision records

Each record explains one decision: the context, the options, what was chosen and what it costs. Diagrams
show what was built; ADRs show why, which is what a reviewer, a new team member or an auditor actually needs.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-ai-gateway-in-front-of-llms-and-mcp.md) | All LLM and MCP traffic goes through the AI gateway | Accepted |
| [0002](0002-rag-instead-of-fine-tuning.md) | Answer from internal documentation with RAG, not a fine-tuned model | Accepted |
| [0003](0003-human-approval-before-production.md) | A named person approves every production change made with AI | Accepted |
| [0004](0004-graph-workflow-for-migrations.md) | Migrations run as an explicit LangGraph workflow, not a free-form agent | Accepted |
| [0005](0005-contract-first-governance.md) | The OpenAPI contract and one rule set decide correctness everywhere | Accepted |

## Template

```markdown
# NNNN. Title

- Status: Proposed | Accepted | Superseded by NNNN
- Date: YYYY-MM-DD

## Context
What forces are at play, including constraints that are not technical.

## Options
The real alternatives considered, with their trade-offs.

## Decision
What we will do, in one or two sentences.

## Consequences
What gets easier, what gets harder, and what we will watch to know if this was wrong.
```
