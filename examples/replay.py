"""Replay synthetic Audit Logs against an in-memory Compute API substitute.

This is a local teaching aid, not a substitute for SDK adapter tests.
Run from the repository root: python examples/replay.py
"""

import base64
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finops_labels.config import Config  # noqa: E402
from finops_labels.event_parser import ResourceRef  # noqa: E402
from finops_labels.handler import handle  # noqa: E402


class MemoryCompute:
    def __init__(self):
        fixtures = json.loads(
            Path(__file__).with_name("resources.json").read_text(encoding="utf-8")
        )
        project, zone = "demo-finops-project", "us-central1-a"
        self.vm = ResourceRef("instances", project, "demo-vm", zone)
        self.disk = ResourceRef("disks", project, "demo-disk", zone)
        self.snapshot = ResourceRef("snapshots", project, "demo-snapshot")
        self.resources = {
            self.vm: SimpleNamespace(
                labels=dict(fixtures["instance"]["labels"]),
                disks=[SimpleNamespace(source=f"projects/{project}/zones/{zone}/disks/demo-disk")],
            ),
            self.disk: SimpleNamespace(labels=dict(fixtures["disk"]["labels"])),
            self.snapshot: SimpleNamespace(labels=dict(fixtures["snapshot"]["labels"])),
        }

    def get(self, ref):
        return self.resources[ref]

    def merge_labels(self, ref, inherited, excluded):
        target = self.get(ref)
        if excluded(ref.name, target.labels):
            return "gke"
        merged = {**target.labels, **inherited}
        changed = merged != target.labels
        target.labels = merged
        return "updated" if changed else "unchanged"


def main():
    api = MemoryCompute()
    for file in sorted(Path(__file__).with_name("sample_events").glob("*.json")):
        encoded = base64.b64encode(file.read_bytes()).decode()
        handle({"message": {"data": encoded}}, api=api, config=Config())
    for ref in (api.disk, api.snapshot):
        print(json.dumps({"kind": ref.kind, "labels": api.get(ref).labels}, sort_keys=True))


if __name__ == "__main__":
    main()
