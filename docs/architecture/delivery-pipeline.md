# Delivery pipeline

AI makes three steps of API delivery faster: writing contract tests, keeping documentation current and
explaining failures. It does not get to decide what is correct (the contract does) or what reaches
production (a person does).

```mermaid
flowchart LR
    B["Build and<br/>unit tests"] --> G["Contract gate<br/>Spectral rules"]
    G --> D["Deploy to dev"]
    D --> T["Contract tests<br/>hand-written and<br/>AI-generated"]
    T --> DOC["AI drafts docs<br/>opens a PR"]
    DOC --> A{"Governance<br/>approval"}
    A -- approved --> P["Deploy to<br/>production"]
    P --> V{"Published contract<br/>= approved?"}
    V -- no --> R["Rollback PR"]
```

Templates: [Azure DevOps](../../templates/azure-pipelines/ai-assisted-delivery.yml) and
[GitHub Actions](../../templates/github-actions/ai-assisted-delivery.yml).

## Stages

**Contract gate.** The OpenAPI document is linted with
[templates/governance/spectral-ruleset.yaml](../../templates/governance/spectral-ruleset.yaml), which mirrors the
governance contract used by the migration agent. Same rules, same failures, whether a person or an agent
made the change.

**Contract tests with AI-generated cases.** An assistant proposes test cases (requests and expected status
codes) from the contract and the change. The check itself is not generated: every response is validated
against the approved schema by [src/aiad/contract_check.py](../../src/aiad/contract_check.py), as in
[templates/testing/test_api_contract.py](../../templates/testing/test_api_contract.py). A generated test can
miss a case, but it cannot redefine what "correct" means.

**AI-drafted documentation.** After dev passes, an LLM (through the AI gateway) updates the consumer
documentation from the contract and the change log and opens a pull request in the docs repository. The
governance team reviews it like code. Documentation stops drifting because updating it is part of the deploy.

**Approval and verification.** Production waits for a governance approval on the environment. After the
deploy, the pipeline compares the contract published on the gateway with the approved artifact; any drift
opens a rollback pull request automatically.

## What to measure

- Lead time from merge to production, before and after.
- Share of releases with documentation updated in the same deploy.
- Contract test failures caught in dev versus incidents in production.
