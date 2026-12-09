# Knowledge layer (RAG)

Retrieval-augmented generation lets assistants answer from the team's own documentation: standards,
runbooks, integration guides and decision records. The model is not trained on it; it reads the relevant
passages at question time and cites them. See [ADR 0002](../adr/0002-rag-instead-of-fine-tuning.md).

## Pipeline

```mermaid
flowchart LR
    SRC["Sources<br/>standards, runbooks,<br/>ADRs, API docs"] --> DISC["Discovery<br/>owner and freshness"]
    DISC --> CHUNK["Chunking<br/>by section"]
    CHUNK --> EMB["Embeddings"]
    EMB --> VEC["Vector store<br/>with metadata"]
    Q["Question"] --> RET["Retrieval<br/>hybrid search + filters"]
    VEC --> RET
    RET --> ANSWER["Answer with<br/>cited passages"]
```

1. **Discovery.** Decide which sources are authoritative. Every source has an owner and a review date;
   stale documents are worse than missing ones because the model trusts them.
2. **Chunking.** Split by meaning, not by size: one section of a standard is one passage, with its heading
   path kept as metadata (`Policy mapping > Policy mapping table`).
3. **Embeddings and store.** Any embedding model and vector store works (pgvector, a managed vector
   database, or the search service of your cloud). Keep source, heading, owner and date as filterable metadata.
4. **Retrieval.** Combine keyword and vector search, filter by metadata, and return the passages with their
   source so the answer can cite them.

## In this reference

[src/aiad/knowledge.py](../../src/aiad/knowledge.py) keeps the same interface with a small BM25 index over
`docs/standards`, so the agent, the MCP server and the tests run offline and deterministically. Swapping in
embeddings and a vector store means replacing `StandardsIndex.search`; nothing else changes.

Try it:

```bash
aiad search "what if a policy has no mapping"
```

## Keeping answers honest

- Answers cite the passages they used. No citation, no answer.
- Evaluate retrieval with a fixed set of real questions and the passage that should come back first.
- When a document changes, re-index it the same day. Stale passages are the most common RAG failure.
