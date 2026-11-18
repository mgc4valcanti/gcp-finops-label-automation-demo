# Architecture

## Resource and event flows

An organization-level aggregated sink selects Compute Engine Admin Activity Audit
Logs for an explicit project allowlist and five methods. Its unique writer identity
can publish to one Pub/Sub topic. Eventarc delivers Pub/Sub CloudEvents to a Gen2
function, which uses a dedicated runtime service account to read Compute metadata
and set labels on disks and snapshots.

```mermaid
flowchart TD
    Logs[Cloud Audit Logs] --> Sink[Organization-level Log Sink]
    Sink --> Topic[Pub/Sub topic]
    Topic --> Eventarc[Eventarc delivery]
    Eventarc --> Function[Cloud Run functions — Gen2]
    Function --> Parser[Decode and validate event]
    Parser --> Policy[Resolve source and targets]
    Policy --> API[Compute Engine API adapter]
    API --> Read[Read current source labels]
    Read --> Filter[Filter eligible keys and exclude GKE]
    Filter --> Merge[Read target and merge labels]
    Merge --> Write[Set labels with current fingerprint]
    Write --> Wait[Wait for the Compute operation]
```

No organization-wide Compute administrator role is needed by the runtime. The
Terraform example grants a project-local custom role in each selected target
project, including operation-read permissions so asynchronous writes can be checked.
The sink identity, Eventarc trigger identity, runtime identity and build identity
have separate responsibilities.

## Application boundaries

| Module | Responsibility |
| --- | --- |
| `event_parser.py` | Decode base64 Pub/Sub payloads, validate Audit Logs, normalize references and request variants. |
| `label_service.py` | Select sources/targets, enforce Terraform and GKE policy, filter labels, process each target. |
| `gcp_client.py` | Lazy SDK clients, timed reads, fresh-fingerprint merges, writes, operation waits and retries. |
| `handler.py` | Invoke the parser/policy and emit bounded structured outcomes without raw payloads. |
| `config.py` | Environment settings and retry bounds. |

`main.py` registers the CloudEvent entrypoint. SDK clients are created only when
needed. Injected clients and a sleep function allow network-free SDK adapter tests.
The separate replay adapter exists only to illustrate the behavior locally.

## Failure and delivery semantics

1. Unsupported methods, failed audit requests and final-only operation records
   are acknowledged without API calls.
2. Optional source fields absent from supported audit requests produce a skip.
   They are not inferred from arbitrary resource names or disk users.
3. Resource reads retry `NotFound` to accommodate eventual consistency, plus
   `ServiceUnavailable`, `TooManyRequests`, `DeadlineExceeded` and
   `InternalServerError`, gateway errors and timeouts. Permission failures propagate immediately.
4. Writes use those transient errors plus `Conflict`, `PreconditionFailed` and
   `Aborted` as retry signals. Every retry reads the target again and uses the
   latest labels and fingerprint. A write is complete only after the operation
   succeeds. SDK automatic request retries are disabled to keep application retry
   counts explicit; operation polling remains bounded by its timeout.
5. Delays are exponential and bounded by the configured attempt count. There is
   no jitter in this small demonstration; add it for high-volume production use.
   Read retries occur within each write attempt, so the total work can exceed one
   attempt budget. The function timeout bounds an invocation, not an entire event's
   lifetime across redelivery.
6. For a Terraform VM with several disks, the policy tries every target and then
   raises if any failed. Redelivery can safely process targets already updated.

Pub/Sub/Eventarc delivery is at least once. Idempotency means the desired label
merge causes no additional write once the target is correct. It does not mean
exactly-once delivery or globally ordered VM/disk/snapshot events.

## Operational boundaries

The Terraform example enables event retries but does not configure a dead-letter
destination for the Eventarc-managed subscription. Before deployment, decide how
to inspect and quarantine malformed or permanently failing events, monitor retry
volume, and limit retention. The example topic retains messages for one day; this
does not define the managed subscription's full delivery policy.

JSON logs record the event method, outcome, resource kind, retry attempt and error
class. They deliberately omit names, project IDs, label values, payloads and API
error strings. The handler raises a sanitized error with suppressed exception
chaining so framework tracebacks do not print underlying API messages. It still
fails the invocation to request redelivery. Control access and retention for
platform logs independently.

Only resources present in Audit Logs and readable by the runtime can be processed.
Events alone cannot repair resources that were already unlabeled before deployment,
nor guarantee billing export label visibility for every SKU. An independent
inventory/backfill and reporting process remains necessary for the full initiative.
