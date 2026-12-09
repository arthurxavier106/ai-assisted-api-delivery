# Migration checklist

What has to be true before an API moves from the legacy gateway to the target gateway.

## Before the ticket

The source API has an owner, a list of known consumers and its traffic profile for the last 30 days
(peak calls per minute and error rate). Without consumers and traffic there is no way to prove the
migration did not break anything.

## During the run

The agent generates the OpenAPI contract, validates it, maps policies using the policy mapping table,
and checks the governance contract. Any failure stops the ticket with a report instead of guessing.
Nothing is published without a named reviewer approving the run.

## Cutover

Publish to the target gateway, compare responses for a sample of real requests in both gateways, then
move consumers in waves, starting with internal ones. Keep the legacy route live until traffic on it
reaches zero.

## After go-live

Watch error rate and latency on the new route for one week. Close the ticket with the run log, the
governance report and the reviewer's approval attached, so the audit trail lives with the change.
