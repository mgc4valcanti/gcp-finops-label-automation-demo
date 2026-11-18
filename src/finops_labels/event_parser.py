"""Decode transport envelopes and normalize the supported Audit Log methods."""

import base64
import json
import re
from dataclasses import dataclass

METHODS = frozenset(
    f"v1.compute.{method}"
    for method in (
        "disks.insert",
        "instances.attachDisk",
        "instances.insert",
        "snapshots.insert",
        "disks.createSnapshot",
    )
)


@dataclass(frozen=True)
class ResourceRef:
    kind: str
    project: str
    name: str
    zone: str | None = None


@dataclass(frozen=True)
class Event:
    method: str
    resource: ResourceRef
    request: dict


def resource_ref(value, kind, project=None, zone=None):
    """Accept Compute self-links, relative paths, or a name with explicit scope."""
    if kind not in {"instances", "disks", "snapshots"}:
        raise ValueError("Unsupported resource kind")
    if not isinstance(value, str) or not value:
        raise ValueError("Missing resource reference")
    path = re.search(r"(?:^|/)projects/([^/]+)/(zones/([^/]+)|global)/([^/]+)/([^/]+)$", value)
    if path:
        project, _, zone, actual_kind, name = path.groups()
        if actual_kind != kind:
            raise ValueError("Unexpected resource kind")
    elif "/" not in value:
        name = value
    else:
        raise ValueError("Unsupported resource scope; only zonal disks and global snapshots")
    if not project or (kind != "snapshots" and not zone):
        raise ValueError("Missing project or zone")
    if kind == "snapshots" and zone:
        raise ValueError("Only global snapshots are supported")
    return ResourceRef(kind, project, name, zone)


def request_field(request, names):
    containers = ("snapshot", "snapshotResource", "snapshot_resource", "resource", "body")
    for part in (request, *(request.get(key) for key in containers)):
        if isinstance(part, dict):
            for name in names:
                if part.get(name):
                    return part[name]
    return None


def object_field(parent, key):
    """Absent/null optional objects are empty; falsey non-objects are invalid."""
    value = parent.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("Expected an object field")
    return value


def parse_event(envelope):
    """Support Pub/Sub CloudEvents and legacy Pub/Sub background-event data.

    Malformed envelopes fail explicitly. Unsupported, failed and final-only audit
    entries have no actionable work and return None.
    """
    payload = envelope.data if hasattr(envelope, "data") else envelope
    try:
        if not isinstance(payload, dict):
            raise ValueError
        message = payload.get("message", payload)
        if not isinstance(message, dict):
            raise ValueError
        raw = base64.b64decode(message["data"], validate=True)
        entry = json.loads(raw)
        if not isinstance(entry, dict):
            raise ValueError
        proto = object_field(entry, "protoPayload")
        method = proto.get("methodName")
        if not method:
            raise ValueError
        if method not in METHODS:
            return None
        if not proto.get("serviceName"):
            raise ValueError
        if proto["serviceName"] != "compute.googleapis.com":
            return None
        operation = object_field(entry, "operation")
        for flag in ("first", "last"):
            if flag in operation and not isinstance(operation[flag], bool):
                raise ValueError
        if operation.get("last") is True and operation.get("first") is not True:
            return None
        if object_field(proto, "status").get("code", 0) != 0:
            return None
        labels = object_field(object_field(entry, "resource"), "labels")
        if method.endswith("snapshots.insert"):
            kind = "snapshots"
        elif ".instances." in method:
            kind = "instances"
        else:
            kind = "disks"
        ref = resource_ref(
            proto.get("resourceName"), kind, labels.get("project_id"), labels.get("zone")
        )
        request = object_field(proto, "request")
        return Event(method, ref, request)
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise ValueError("Invalid Pub/Sub Audit Log event") from error
