import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from finops_labels.config import Config
from finops_labels.event_parser import ResourceRef
from finops_labels.label_service import GKE_KEYS, is_gke, propagate
from tests.helpers import DISK, SNAPSHOT, VM, event, path, resource


class LabelServiceTests(unittest.TestCase):
    def setUp(self):
        self.config = Config()
        self.api = Mock(spec=["get", "merge_labels"])
        self.api.get.return_value = resource({"nome_servidor": "demo-vm", "owner": "keep-private"})
        self.api.merge_labels.return_value = "updated"

    def test_disk_creation_inherits_vm(self):
        parsed = event("disks.insert", DISK, {"sourceInstance": path(VM)})
        self.assertEqual(propagate(parsed, self.api, self.config), "processed")
        self.api.get.assert_called_once_with(VM)
        self.api.merge_labels.assert_called_once_with(DISK, {"nome_servidor": "demo-vm"}, is_gke)

    def test_attach_including_temporary_backup_disk(self):
        disk = ResourceRef("disks", DISK.project, "demo-backup-temporary", DISK.zone)
        propagate(event(request={"source": path(disk)}), self.api, self.config)
        self.api.merge_labels.assert_called_once_with(disk, {"nome_servidor": "demo-vm"}, is_gke)

    def test_terraform_vm_creation_labels_all_persistent_disks(self):
        other = ResourceRef("disks", DISK.project, "demo-boot", DISK.zone)
        self.api.get.return_value = resource(
            {"nome_servidor": "demo-vm", "goog-terraform-provisioned": "true"},
            disks=[
                SimpleNamespace(source=path(DISK)),
                SimpleNamespace(source=path(other)),
                SimpleNamespace(source=""),
            ],
        )
        propagate(event("instances.insert", VM, {}), self.api, self.config)
        self.assertEqual(self.api.merge_labels.call_count, 2)
        self.api.merge_labels.assert_any_call(other, {"nome_servidor": "demo-vm"}, is_gke)

    def test_non_terraform_vm_creation_is_skipped(self):
        self.assertEqual(
            propagate(event("instances.insert", VM, {}), self.api, self.config), "non_terraform"
        )
        self.api.merge_labels.assert_not_called()

    def test_false_terraform_label_is_skipped(self):
        self.api.get.return_value = resource({"goog-terraform-provisioned": "false"})
        self.assertEqual(
            propagate(event("instances.insert", VM, {}), self.api, self.config), "non_terraform"
        )

    def test_snapshot_insert_reads_source_disk(self):
        propagate(
            event("snapshots.insert", SNAPSHOT, {"snapshot": {"sourceDisk": path(DISK)}}),
            self.api,
            self.config,
        )
        self.api.get.assert_called_once_with(DISK)
        self.api.merge_labels.assert_called_once_with(
            SNAPSHOT, {"nome_servidor": "demo-vm"}, is_gke
        )

    def test_create_snapshot_from_disk(self):
        parsed = event("disks.createSnapshot", DISK, {"snapshotResource": {"name": SNAPSHOT.name}})
        propagate(parsed, self.api, self.config)
        self.api.get.assert_called_once_with(DISK)
        self.api.merge_labels.assert_called_once_with(
            SNAPSHOT, {"nome_servidor": "demo-vm"}, is_gke
        )

    def test_cross_project_source_uses_its_scope(self):
        disk = ResourceRef("disks", "demo-other-project", "demo-source", "europe-west1-b")
        propagate(
            event("snapshots.insert", SNAPSHOT, {"source_disk": path(disk)}), self.api, self.config
        )
        self.api.get.assert_called_once_with(disk)

    def test_no_eligible_labels(self):
        self.api.get.return_value = resource({"owner": "demo"})
        self.assertEqual(propagate(event(), self.api, self.config), "no_eligible_labels")
        self.api.merge_labels.assert_not_called()

    def test_labels_are_configurable(self):
        propagate(event(), self.api, Config(label_keys=("owner",)))
        self.api.merge_labels.assert_called_once_with(DISK, {"owner": "keep-private"}, is_gke)

    def test_missing_optional_references_are_skipped(self):
        for method, ref, expected in (
            ("disks.insert", DISK, "missing_source"),
            ("instances.attachDisk", VM, "missing_source"),
            ("snapshots.insert", SNAPSHOT, "missing_source"),
            ("disks.createSnapshot", DISK, "missing_target"),
        ):
            with self.subTest(method=method):
                self.assertEqual(propagate(event(method, ref, {}), self.api, self.config), expected)
        self.api.get.assert_not_called()

    def test_gke_prefix_excluded_before_read(self):
        for prefix in ("gke-", "gk3-"):
            ref = ResourceRef("instances", VM.project, prefix + "demo", VM.zone)
            self.assertEqual(propagate(event(ref=ref), self.api, self.config), "gke")
        self.api.get.assert_not_called()

    def test_each_gke_label_excluded(self):
        for key in GKE_KEYS:
            self.api.get.return_value = resource({key: "", "nome_servidor": "demo"})
            with self.subTest(key=key):
                self.assertEqual(propagate(event(), self.api, self.config), "gke")
        self.api.merge_labels.assert_not_called()

    def test_gke_snapshot_source_excluded(self):
        self.api.get.return_value = resource({"goog-gke-volume": "true"})
        self.assertEqual(
            propagate(
                event("snapshots.insert", SNAPSHOT, {"sourceDisk": path(DISK)}),
                self.api,
                self.config,
            ),
            "gke",
        )

    def test_failure_on_one_disk_does_not_prevent_others(self):
        self.api.get.return_value = resource(
            {"nome_servidor": "demo", "goog-terraform-provisioned": "true"},
            disks=[SimpleNamespace(source=path(DISK)), SimpleNamespace(source=path(DISK))],
        )
        self.api.merge_labels.side_effect = [RuntimeError("unavailable"), "updated"]
        with self.assertRaisesRegex(RuntimeError, "1 target"):
            propagate(event("instances.insert", VM, {}), self.api, self.config)
        self.assertEqual(self.api.merge_labels.call_count, 2)

    def test_source_api_error_is_propagated(self):
        self.api.get.side_effect = PermissionError("denied")
        with self.assertRaises(PermissionError):
            propagate(event(), self.api, self.config)

    def test_missing_source_zone_is_rejected(self):
        with self.assertRaises(ValueError):
            propagate(
                event("snapshots.insert", SNAPSHOT, {"sourceDisk": "demo-disk"}),
                self.api,
                self.config,
            )

    def test_terraform_vm_with_no_visible_disks_has_explicit_outcome(self):
        self.api.get.return_value = resource(
            {"nome_servidor": "demo-vm", "goog-terraform-provisioned": "true"}
        )
        self.assertEqual(
            propagate(event("instances.insert", VM, {}), self.api, self.config), "no_targets"
        )
        self.api.merge_labels.assert_not_called()
