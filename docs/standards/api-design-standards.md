# API design standards

The rules every API must meet before production. The governance contract
(`src/aiad/data/contract.yaml`) and the Spectral ruleset (`templates/governance/spectral-ruleset.yaml`)
enforce the same list.

## Contracts first

Every API is described by an OpenAPI 3.1 document that lives next to the code and goes through review.
Generated documents are welcome, but they are reviewed like code before anything is published.

## Naming and paths

Paths name resources, not actions: `/orders/{orderId}` instead of `/getOrder`. Segments are lowercase
kebab-case. The major version lives in the server URL (`https://api.example.com/orders/v1`), never in
individual paths.

## Versioning

`info.version` follows semantic versioning (`MAJOR.MINOR.PATCH`). Breaking changes create a new major
version and a new base path; the previous major version stays live until its consumers have moved.

## Ownership

`info.contact.email` names the owning team. An API without an owner is not published.

## Error responses and the shared error schema

Every operation declares the errors it can return. At minimum: one 4xx response and a 500 response.
Error bodies use the shared `Error` schema with a stable `code`, a human-readable `message` and a
`traceId` for support. Standard error responses: 400 for invalid requests, 401 for missing or invalid
credentials, 429 when the rate limit is exceeded and 500 for unexpected errors.

## Security

Every operation is secured by an API key or OAuth 2.0. The only exception is an operation explicitly
marked `x-public: true`, which needs an architecture decision record explaining why.
