"""Propagation policy, independent of transport and Compute request types."""

from finops_labels.event_parser import request_field, resource_ref
from finops_labels.structured_log import log

GKE_KEYS = frozenset(
    {
        "goog-gke-node",
        "goog-gke-volume",
        "goog-k8s-cluster-name",
        "goog-k8s-cluster-location",
        "goog-k8s-node-pool-name",
    }
)


def is_gke(name, labels=None):
    return name.lower().startswith(("gke-", "gk3-")) or bool(GKE_KEYS.intersection(labels or {}))


def propagate(event, api, config):
    ref, request = event.resource, event.request
    if is_gke(ref.name):
        return "gke"
    if event.method.endswith("disks.insert"):
        value = request.get("sourceInstance")
        if not value:
            return "missing_source"
        source = resource_ref(value, "instances", ref.project, ref.zone)
        targets = [ref]
    elif event.method.endswith("instances.attachDisk"):
        value = request.get("source")
        if not value:
            return "missing_source"
        source = ref
        targets = [resource_ref(value, "disks", ref.project, ref.zone)]
    elif event.method.endswith("instances.insert"):
        source, targets = ref, None
    elif event.method.endswith("snapshots.insert"):
        value = request_field(request, ("sourceDisk", "source_disk"))
        if not value:
            return "missing_source"
        source = resource_ref(value, "disks", ref.project)
        targets = [ref]
    elif event.method.endswith("disks.createSnapshot"):
        value = request_field(request, ("name", "snapshotName", "snapshot_name"))
        if not value:
            return "missing_target"
        source = ref
        targets = [resource_ref(value, "snapshots", ref.project)]
    else:
        return "unsupported"

    if is_gke(source.name):
        return "gke"
    origin = api.get(source)
    if is_gke(source.name, origin.labels):
        return "gke"
    if targets is None:
        if str(origin.labels.get("goog-terraform-provisioned", "")).lower() != "true":
            return "non_terraform"
        targets = [
            resource_ref(disk.source, "disks", ref.project, ref.zone)
            for disk in origin.disks
            if disk.source
        ]
    inherited = {key: value for key, value in origin.labels.items() if key in config.label_keys}
    if not inherited:
        return "no_eligible_labels"
    if not targets:
        return "no_targets"

    failures = []
    for target in targets:
        try:
            result = api.merge_labels(target, inherited, is_gke)
            log("INFO", "target_processed", kind=target.kind, result=result)
        except Exception as error:
            # Complete other disks before requesting event redelivery.
            failures.append(error)
            log("ERROR", "target_failed", kind=target.kind, error_type=type(error).__name__)
    if failures:
        raise RuntimeError(f"Propagation failed for {len(failures)} target(s)") from failures[0]
    return "processed"
