"""Adapter tests use real SDK request objects, with mocked network clients."""

import importlib.util
import unittest
from unittest.mock import Mock

from finops_labels.config import Config
from finops_labels.gcp_client import ComputeClient
from finops_labels.label_service import is_gke
from tests.helpers import DISK, SNAPSHOT, resource

try:
    SDK_AVAILABLE = importlib.util.find_spec("google.cloud.compute_v1") is not None
except ModuleNotFoundError:
    SDK_AVAILABLE = False


@unittest.skipUnless(SDK_AVAILABLE, "google-cloud-compute is not installed")
class ComputeClientTests(unittest.TestCase):
    def setUp(self):
        from google.api_core import exceptions
        from google.cloud import compute_v1

        self.errors = exceptions
        self.disk = Mock(spec=compute_v1.DisksClient)
        self.snapshot = Mock(spec=compute_v1.SnapshotsClient)
        self.sleep = Mock()
        self.api = ComputeClient(
            Config(max_attempts=3),
            clients={
                "disks": self.disk,
                "snapshots": self.snapshot,
            },
            sleep=self.sleep,
        )
        self.disk.get.return_value = resource({"owner": "demo", "nome_servidor": "stale"})
        self.snapshot.get.return_value = resource({"retention": "demo"})

    def test_disk_merges_and_waits_for_operation(self):
        self.assertEqual(
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "updated"
        )
        args = self.disk.set_labels.call_args.kwargs
        request = args["zone_set_labels_request_resource"]
        self.assertEqual(dict(request.labels), {"owner": "demo", "nome_servidor": "demo-vm"})
        self.assertEqual(request.label_fingerprint, "first")
        self.assertEqual(args["zone"], DISK.zone)
        self.disk.set_labels.return_value.result.assert_called_once_with(timeout=30)

    def test_snapshot_uses_global_request(self):
        self.api.merge_labels(SNAPSHOT, {"nome_servidor": "demo-vm"}, is_gke)
        args = self.snapshot.set_labels.call_args.kwargs
        self.assertNotIn("zone", args)
        self.assertEqual(
            dict(args["global_set_labels_request_resource"].labels),
            {"retention": "demo", "nome_servidor": "demo-vm"},
        )

    def test_duplicate_event_does_not_write_again(self):
        self.disk.get.side_effect = [resource({}), resource({"nome_servidor": "demo-vm"})]
        self.assertEqual(
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "updated"
        )
        self.assertEqual(
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "unchanged"
        )
        self.disk.set_labels.assert_called_once()

    def test_target_gke_label_is_preserved_without_mutation(self):
        self.disk.get.return_value = resource({"goog-gke-volume": "true"})
        self.assertEqual(self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "gke")
        self.disk.set_labels.assert_not_called()

    def test_conflict_refreshes_fingerprint_and_concurrent_labels(self):
        for error in (self.errors.Conflict, self.errors.PreconditionFailed, self.errors.Aborted):
            with self.subTest(error=error):
                self.disk.reset_mock()
                self.disk.get.side_effect = [
                    resource({}, "old"),
                    resource({"concurrent": "keep"}, "fresh"),
                ]
                self.disk.set_labels.side_effect = [error("conflict"), Mock()]
                self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke)
                request = self.disk.set_labels.call_args.kwargs["zone_set_labels_request_resource"]
                self.assertEqual(request.label_fingerprint, "fresh")
                self.assertEqual(request.labels["concurrent"], "keep")

    def test_read_retries_eventual_consistency_and_transient_errors(self):
        for error in (
            self.errors.NotFound,
            self.errors.ServiceUnavailable,
            self.errors.TooManyRequests,
            self.errors.DeadlineExceeded,
            self.errors.InternalServerError,
        ):
            with self.subTest(error=error):
                self.disk.get.side_effect = [error("temporary"), resource({})]
                self.assertEqual(self.api.get(DISK).labels, {})

    def test_read_retries_are_bounded(self):
        self.disk.get.side_effect = self.errors.NotFound("not yet visible")
        with self.assertRaises(self.errors.NotFound):
            self.api.get(DISK)
        self.assertEqual(self.disk.get.call_count, 3)
        self.assertEqual([call.args[0] for call in self.sleep.call_args_list], [1, 2])

    def test_permission_denied_is_not_retried(self):
        self.disk.get.side_effect = self.errors.Forbidden("denied")
        with self.assertRaises(self.errors.Forbidden):
            self.api.get(DISK)
        self.disk.get.assert_called_once()
        self.sleep.assert_not_called()

    def test_write_retries_are_bounded(self):
        self.disk.set_labels.side_effect = self.errors.PreconditionFailed("conflict")
        with self.assertRaises(self.errors.PreconditionFailed):
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke)
        self.assertEqual(self.disk.set_labels.call_count, 3)

    def test_write_transient_failure_reloads_resource(self):
        self.disk.set_labels.side_effect = [self.errors.ServiceUnavailable("temporary"), Mock()]
        self.assertEqual(
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "updated"
        )
        self.assertEqual(self.disk.get.call_count, 2)

    def test_operation_failure_is_retried(self):
        operation = self.disk.set_labels.return_value
        operation.result.side_effect = [self.errors.PreconditionFailed("conflict"), None]
        self.assertEqual(
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "updated"
        )
        self.assertEqual(self.disk.get.call_count, 2)

    def test_operation_timeout_rereads_state_before_repeating_write(self):
        self.disk.get.side_effect = [resource({}), resource({"nome_servidor": "demo-vm"})]
        self.disk.set_labels.return_value.result.side_effect = TimeoutError("temporary")
        self.assertEqual(
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke), "unchanged"
        )
        self.disk.set_labels.assert_called_once()
        self.assertEqual(self.disk.get.call_count, 2)

    def test_gateway_errors_are_retried(self):
        for error in (self.errors.BadGateway, self.errors.GatewayTimeout):
            with self.subTest(error=error):
                self.disk.get.side_effect = [error("temporary"), resource({})]
                self.assertEqual(self.api.get(DISK).labels, {})

    def test_snapshot_conflict_preserves_concurrent_labels(self):
        self.snapshot.get.side_effect = [
            resource({}, "old"),
            resource({"retention": "keep"}, "fresh"),
        ]
        self.snapshot.set_labels.side_effect = [self.errors.PreconditionFailed("conflict"), Mock()]
        self.api.merge_labels(SNAPSHOT, {"nome_servidor": "demo-vm"}, is_gke)
        request = self.snapshot.set_labels.call_args.kwargs["global_set_labels_request_resource"]
        self.assertEqual(request.label_fingerprint, "fresh")
        self.assertEqual(dict(request.labels), {"retention": "keep", "nome_servidor": "demo-vm"})

    def test_snapshot_gke_indicator_is_excluded(self):
        self.snapshot.get.return_value = resource({"goog-gke-volume": "true"})
        self.assertEqual(
            self.api.merge_labels(SNAPSHOT, {"nome_servidor": "demo-vm"}, is_gke), "gke"
        )
        self.snapshot.set_labels.assert_not_called()

    def test_write_permission_denied_is_not_retried(self):
        self.disk.set_labels.side_effect = self.errors.Forbidden("denied")
        with self.assertRaises(self.errors.Forbidden):
            self.api.merge_labels(DISK, {"nome_servidor": "demo-vm"}, is_gke)
        self.disk.set_labels.assert_called_once()
        self.sleep.assert_not_called()
