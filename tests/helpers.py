import base64
import json
from types import SimpleNamespace

from finops_labels.event_parser import Event, ResourceRef

PROJECT = "demo-finops-project"
ZONE = "us-central1-a"
VM = ResourceRef("instances", PROJECT, "demo-vm", ZONE)
DISK = ResourceRef("disks", PROJECT, "demo-disk", ZONE)
SNAPSHOT = ResourceRef("snapshots", PROJECT, "demo-snapshot")


def path(ref):
    scope = f"zones/{ref.zone}" if ref.zone else "global"
    return f"projects/{ref.project}/{scope}/{ref.kind}/{ref.name}"


def event(method="instances.attachDisk", ref=VM, request=None):
    return Event(
        f"v1.compute.{method}", ref, request if request is not None else {"source": path(DISK)}
    )


def entry(method="instances.attachDisk", ref=VM, request=None):
    parsed = event(method, ref, request)
    return {
        "protoPayload": {
            "serviceName": "compute.googleapis.com",
            "methodName": parsed.method,
            "resourceName": path(ref),
            "request": parsed.request,
        }
    }


def envelope(value=None):
    raw = json.dumps(entry() if value is None else value).encode()
    return {"message": {"data": base64.b64encode(raw).decode()}}


def resource(labels=None, fingerprint="first", disks=()):
    return SimpleNamespace(labels=labels or {}, label_fingerprint=fingerprint, disks=list(disks))
