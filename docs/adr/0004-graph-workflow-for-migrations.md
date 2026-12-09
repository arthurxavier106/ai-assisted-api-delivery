# 0004. Migrations run as an explicit LangGraph workflow, not a free-form agent

- Status: Accepted
- Date: 2026-12-09

## Context

Migrating an API between gateways has a known sequence: generate the contract, validate it, map policies,
check governance, get approval, publish, verify. Some steps need judgement; the order and the stop conditions
do not.

## Options

1. **Free-form tool-calling agent.** The model decides which tool to call next. Flexible, but runs are hard to
   predict, test and audit, and a skipped governance check is one bad decision away.
2. **Plain script.** Predictable, but no clean place for human approval, resumable state or model-assisted steps.
3. **Explicit graph (LangGraph).** Nodes for each step, conditional edges for the stop conditions, a
   checkpointer for state and interrupts for human approval. Models are used inside nodes, not to choose
   the route.

## Decision

Option 3. The route is code; judgement lives inside nodes. Each ticket is one thread with its own checkpointed
state, so a run paused for approval resumes exactly where it stopped.

## Consequences

- Every run follows the same path and can be tested end to end, including the failure paths.
- Approval is a first-class step (interrupt and resume), not a polling hack.
- Adding a step means editing the graph and its tests, which is slower than editing a prompt and is the point.
- Watch: nodes growing too large. A node should do one thing that can be named in the run log.
