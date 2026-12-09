# Adoption playbook

Tools do not change how a team works; habits do. This is the rollout sequence that takes an integration
team of dozens of developers from "some people use ChatGPT on the side" to governed, everyday use.

## Phase 1: pilot (4 to 6 weeks)

- Pick 5 to 8 developers across seniority levels, including at least one skeptic.
- Give them the gateway, the IDE assistant and one MCP server with read-only tools (standards search,
  governance check).
- Collect real questions and failures every week. They become the evaluation set and the backlog.

**Exit criteria:** the pilot group uses the assistant daily, the guardrails have blocked real secrets at least
once (proof they work), and nobody needed a direct provider key.

## Phase 2: champions (1 to 2 months)

- Each squad gets a champion from the pilot group who pairs with colleagues for the first week.
- Publish the [developer setup](../onboarding/developer-setup.md) and a short "good prompts for our platform"
  page in the knowledge layer.
- Add the AI steps to the delivery pipeline one at a time: contract tests first, documentation second.

## Phase 3: platform (ongoing)

- New capabilities arrive as MCP tools with owners, not as prompt snippets.
- Agents (like the migration agent) take over repetitive programs of work, always with human approval.
- Monthly review of cost, value and guardrail hits per team.

## What to measure

| Metric | Why |
|---|---|
| Weekly active developers using the assistant | Adoption, not licences |
| Share of answers with a cited source | Knowledge layer health |
| Guardrail hits per week | Risk that was stopped, and teams that need coaching |
| Lead time and documentation freshness per release | Delivery impact |
| Cost per team per month | Sustainability |
