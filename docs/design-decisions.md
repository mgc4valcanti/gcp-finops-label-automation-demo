# Design decisions

## Label ownership

The default allowlist is `nome_servidor`, `area_negocio`, `centro_custo` and `equipe`.
All supplied values are fictional. `examples/resources.json` describes the source
and target metadata used by the local replay; the VM creation sample uses the same
label set. Runtime behavior uses the current resource returned by the API, not the
request's label values.

An eligible source key replaces that key at the target. Other labels remain
unchanged. Absent source keys do not delete existing target values, and an empty
eligible set results in no write. `FINOPS_LABEL_KEYS` can override the default.

## Terraform and backup disks

`instances.insert` requires `goog-terraform-provisioned=true` on the current VM,
with a case-insensitive value check. It processes persistent disks with a source
reference, including boot disks, and skips local SSD entries without a source.
This platform label is a workflow convention, not proof of resource ownership.

`disks.insert` uses `request.sourceInstance`. Without it, the disk waits for a later
`instances.attachDisk` event, which uses `request.source`. These two methods do not
require the Terraform label. Temporary backup disks follow the same attachment
policy. A shared disk or backup attachment can therefore receive the current VM's
eligible values; agree an ownership policy before any operational use.

## Snapshot methods

`snapshots.insert` reads `sourceDisk` or `source_disk` from the request or supported
`snapshot`, `snapshotResource`, `snapshot_resource`, `resource` and `body` objects.
`disks.createSnapshot` reads `name`, `snapshotName` or `snapshot_name` from the request
or those nested objects. Only global snapshots and zonal disks are supported.

## GKE exclusion

Sources and targets are excluded when their names start with `gke-` or `gk3-`,
case-insensitively, or contain any of these platform label keys:

- `goog-gke-node`
- `goog-gke-volume`
- `goog-k8s-cluster-name`
- `goog-k8s-cluster-location`
- `goog-k8s-node-pool-name`

Presence of a key is enough, including an empty value. These are explicit platform
heuristics, not exhaustive discovery of Kubernetes ownership. Snapshot targets are
checked consistently with disks.

## Idempotency, failure and ordering

Targets are read before writes and compared with the desired merged labels.
Duplicate events converge without a persistent event ledger. On a fingerprint
conflict, the adapter reads the current fingerprint and labels again, preserving
concurrent unrelated keys. Temporary read/write failures have bounded retries;
permissions failures are not retried inside the adapter.

Source values are read at processing time. A snapshot can arrive before its disk
has eligible labels. A newly visible VM can still have incomplete metadata; empty
labels or a Terraform VM with no disks produce an explicit skip outcome. There is
no periodic reconciliation, backfill, regional disk support or billing query.
Invocation retries do not guarantee ordering or exactly-once delivery.

## Release boundaries

The deployment manifest lists each input file explicitly. It does not glob the
package directory. The release guard checks manifest inputs, extra local files and
tracked generated files, and the ZIP helper writes only manifest members.
Generated directories are excluded from release, not certified as safe storage.
These controls reduce accidental inclusion. Pattern matching does not detect every
secret or confidential value. See [packaging controls](sanitization.md).
