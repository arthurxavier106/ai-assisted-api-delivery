# Policy mapping

This is the standard the migration agent reads (through the knowledge layer) before it moves any API
from the legacy gateway to the target gateway. Change this table and the next migration follows it.

## Policy mapping table

Each source policy maps to exactly one target policy. Parameters listed in the third column are
copied as they are, so consumers see the same behaviour after the move.

| Source policy | Target policy | Parameters | Notes |
|---|---|---|---|
| `apiKey` | `api-key-validation` | `header` | Keep the same header name so consumers do not change anything. |
| `rateLimit` | `rate-limiting` | `requests`, `per` | Same quota as the source. Raise it in a separate change, never during the migration. |
| `cors` | `cors` | `origins` | Copy the allowed origins. Never widen them to `*` during a migration. |
| `oauth2` | `oauth2-token-validation` | `scopes`, `tokenUrl` | Validate tokens against the corporate identity provider. |
| `ipAllowlist` | `ip-filtering` | `cidrs` | Keep the same ranges; review them with the network team after go-live. |

## Policies without a mapping

A source policy that is not in the table stops the migration ticket. Typical cases are custom scripts,
payload transformations and backend-specific routing. A person decides whether the behaviour belongs
in the gateway, in the backend or nowhere, then adds a row to the table if it should be repeatable.

## Why the mapping lives in documentation

The agent does not carry its own rules. It follows this page, so a reviewer can read exactly why a
policy was mapped the way it was, and the architecture team changes behaviour with a reviewed pull
request instead of a code release.
