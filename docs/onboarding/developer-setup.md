# Developer setup

From zero to an AI assistant that can use the platform tools safely. About 30 minutes.

## 1. Get a gateway identity

Request an AI gateway token for your team through the platform's access request. The token is personal,
scoped to your team's budget and tools, and expires; never share it or put it in a repository.

```bash
export AI_GATEWAY_TOKEN=...   # from your secret manager, not from a file in the repo
```

## 2. Install the pre-commit secret scan

The same rules run on your machine, in the pipeline and in the gateway, so install them locally first:

```bash
# https://github.com/gitleaks/gitleaks
gitleaks git --config templates/guardrails/gitleaks.toml .
```

Add it to your pre-commit hooks so a secret never reaches a commit or an assistant's context.

## 3. Configure the assistant

Copy [templates/mcp/mcp.example.json](../../templates/mcp/mcp.example.json) to your project as `.mcp.json`
(Claude Code) or `.cursor/mcp.json` (Cursor). It points the assistant at the MCP servers published on the
gateway and reads your token from the environment.

Check the connection by asking the assistant: *"Search the standards for how errors must be returned."* It
should call `search_standards` and cite `api-design-standards.md`.

## 4. Run the reference locally

```bash
git clone https://github.com/arthurxavier106/ai-assisted-api-delivery
cd ai-assisted-api-delivery
make setup test
make demo
```

To use the local MCP server instead of the gateway, keep the `api-delivery-tools-local` entry from the example
config; it starts `aiad serve` over stdio.

## 5. Daily habits

- Ask `check_governance` before opening a pull request that changes a contract.
- When the assistant gives an answer without a source, ask for the source. If there is none, the knowledge
  layer is missing a document: open an issue for its owner.
- Review generated code and tests like any other change. Generated tests must assert against the contract,
  not against values the model chose.
- Watch your team's AI cost dashboard once a week.
