# Observability and cost

If AI traffic is not observable it cannot be budgeted, debugged or defended in an audit. Because everything
goes through the AI gateway, one pipeline of logs and metrics covers assistants, agents and pipelines.

## What to collect

| Signal | Used for |
|---|---|
| Tokens and cost per call, tagged with team, user and use case | Budgets, chargeback, spotting runaway loops |
| Latency per model and per tool | Routing decisions and capacity planning |
| Tool calls with arguments (secrets and personal data masked) | Audit and debugging agent runs |
| Guardrail hits by rule | Tuning guardrails and finding teams that need help |
| Agent run logs (one line per graph node) | Reconstructing what an agent did and why |
| Evaluation scores on a fixed question set | Catching regressions when prompts, models or documents change |

Traces follow OpenTelemetry conventions so they land in the existing observability stack (Datadog, Grafana,
ELK or a cloud-native service). LLM-specific tools such as Langfuse add prompt and evaluation views on top.

## Cost controls that work

1. **Budgets per team**, enforced at the gateway, with alerts at 50%, 80% and 100%.
2. **Model routing**: small models for classification, extraction and short answers; larger models only
   where quality needs them.
3. **Caching** of repeated questions and of retrieval results for popular documents.
4. **Output limits** per use case, so a loop cannot generate unbounded text.
5. **Monthly review** of the top use cases by cost and by value. Kill the ones with cost and no value.

## Agent runs as evidence

The migration agent's run log (`aiad migrate ...`) is designed to be attached to the ticket: which export was
read, which standards were used, what governance said, who approved and what the gateway holds now. That log
is the audit trail, not an afterthought.
