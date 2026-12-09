# 0005. The OpenAPI contract and one rule set decide correctness everywhere

- Status: Accepted
- Date: 2026-12-09

## Context

Changes reach the platform from people, from pipelines and from agents. If each path has its own idea of
"valid", the weakest path becomes the real standard.

## Options

1. **Review by convention.** Reviewers remember the rules. Inconsistent, and it does not scale to agents.
2. **Rules per tool.** The linter, the agent and the gateway each implement their own checks.
3. **One contract and one rule set**, applied at every entry point.

## Decision

Option 3. Every API has an OpenAPI 3.1 contract. The governance rules live in one reviewed file
([src/aiad/data/contract.yaml](../../src/aiad/data/contract.yaml)) and are mirrored in the Spectral ruleset used
by pipelines ([templates/governance/spectral-ruleset.yaml](../../templates/governance/spectral-ruleset.yaml)).
Generated tests validate responses against the contract instead of writing their own assertions.

## Consequences

- An agent-made change fails for exactly the same reasons as a human-made one.
- Changing a rule is a pull request with an owner, visible to every team.
- The two rule files must stay in sync; CI runs both against the same example contracts so drift shows up as a
  failing build.
