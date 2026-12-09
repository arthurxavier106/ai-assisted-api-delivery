# 0002. Answer from internal documentation with RAG, not a fine-tuned model

- Status: Accepted
- Date: 2026-12-09

## Context

Assistants need to answer with the team's standards, integration guides and decisions. Those documents change
every week, some are restricted, and answers must be traceable to a source.

## Options

1. **Fine-tune a model on the documents.** Knowledge is baked in; every change means retraining, answers
   cannot cite a source, and restricted content becomes part of the model.
2. **Paste documents into prompts.** Works for one document; does not scale and wastes tokens.
3. **Retrieval-augmented generation.** Index the documents, retrieve the relevant passages per question,
   and answer with citations.

## Decision

Option 3, exposed as an MCP tool (`search_standards`) so every assistant and agent uses the same retrieval.

## Consequences

- A document change is live as soon as it is re-indexed; no training cycle.
- Answers cite passages, so a reviewer can check them and owners can fix the source.
- Access control can filter passages by the caller's permissions.
- Retrieval quality becomes the main risk: stale or badly chunked documents produce confident wrong answers.
  Watch it with a fixed evaluation set and document owners with review dates.
