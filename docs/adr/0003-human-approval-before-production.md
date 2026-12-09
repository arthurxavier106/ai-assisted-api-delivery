# 0003. A named person approves every production change made with AI

- Status: Accepted
- Date: 2026-12-09

## Context

Agents and AI-assisted pipelines can now prepare complete changes: contracts, policies, documentation,
deployments. Some steps are cheap to undo; publishing an API that partners call is not.

## Options

1. **Full autonomy for low-risk changes.** Faster, but "low risk" is hard to define and drifts over time.
2. **Approval only when checks fail.** Assumes the checks catch everything that matters.
3. **Always a named human approval before production**, with the evidence prepared by the agent.

## Decision

Option 3. Agents and pipelines prepare the change and the evidence (contract, governance report, policy
mapping, run log). A named reviewer approves before production; the decision and the reviewer are stored with
the change. In the migration agent this is a LangGraph interrupt in the `human_approval` node.

## Consequences

- Accountability stays with people; the agent cannot publish by itself, even when every check passes.
- Approval becomes the bottleneck if the evidence is poor. The approval request must be short and complete:
  what changes, what was checked, what the risk is.
- Watch: time waiting for approval, and approvals given without reading (very fast approvals on large changes).
