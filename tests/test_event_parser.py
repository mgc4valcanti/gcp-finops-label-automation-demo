import base64
import unittest
from pathlib import Path
from types import SimpleNamespace

from finops_labels.event_parser import parse_event, request_field, resource_ref
from tests.helpers import DISK, SNAPSHOT, VM, entry, envelope, path


class ParserTests(unittest.TestCase):
    def test_every_supported_method(self):
        for method, ref in (
            ("disks.insert", DISK),
            ("instances.attachDisk", VM),
            ("instances.insert", VM),
            ("snapshots.insert", SNAPSHOT),
            ("disks.createSnapshot", DISK),
        ):
            with self.subTest(method=method):
                self.assertEqual(parse_event(envelope(entry(method, ref))).resource, ref)

    def test_cloud_event(self):
        self.assertEqual(parse_event(SimpleNamespace(data=envelope())).resource, VM)

    def test_legacy_pubsub(self):
        self.assertEqual(parse_event(envelope()["message"]).resource, VM)

    def test_full_self_link(self):
        self.assertEqual(
            resource_ref("https://www.googleapis.com/compute/v1/" + path(DISK), "disks"), DISK
        )

    def test_short_name_uses_explicit_scope(self):
        self.assertEqual(resource_ref(DISK.name, "disks", DISK.project, DISK.zone), DISK)

    def test_resource_path_takes_precedence_over_metadata(self):
        value = entry()
        value["resource"] = {"labels": {"project_id": "other", "zone": "other"}}
        self.assertEqual(parse_event(envelope(value)).resource, VM)

    def test_regional_disks_are_rejected(self):
        with self.assertRaises(ValueError):
            resource_ref("projects/demo/regions/us-central1/disks/demo", "disks")

    def test_zonal_snapshots_are_rejected(self):
        with self.assertRaises(ValueError):
            resource_ref("projects/demo/zones/us-central1-a/snapshots/demo", "snapshots")

    def test_resource_kind_is_checked(self):
        with self.assertRaises(ValueError):
            resource_ref(path(VM), "disks")

    def test_incomplete_scope(self):
        with self.assertRaises(ValueError):
            resource_ref("demo", "disks", "demo-project")

    def test_unsupported_method(self):
        self.assertIsNone(parse_event(envelope(entry("instances.delete"))))

    def test_final_only_operation(self):
        value = entry()
        value["operation"] = {"last": True}
        self.assertIsNone(parse_event(envelope(value)))

    def test_single_entry_operation(self):
        value = entry()
        value["operation"] = {"last": True, "first": True}
        self.assertIsNotNone(parse_event(envelope(value)))

    def test_failed_api_event(self):
        value = entry()
        value["protoPayload"]["status"] = {"code": 7}
        self.assertIsNone(parse_event(envelope(value)))

    def test_invalid_envelopes(self):
        for value in (
            None,
            [],
            {},
            {"message": None},
            {"data": "%%%"},
            {"data": base64.b64encode(b"not-json").decode()},
            envelope([]),
            envelope({}),
            envelope({"protoPayload": []}),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_event(value)

    def test_incomplete_supported_event(self):
        value = entry()
        del value["protoPayload"]["resourceName"]
        with self.assertRaises(ValueError):
            parse_event(envelope(value))

    def test_request_must_be_an_object(self):
        value = entry(request=["invalid"])
        with self.assertRaises(ValueError):
            parse_event(envelope(value))

    def test_snapshot_request_variants(self):
        for container in (
            None,
            "snapshot",
            "snapshotResource",
            "snapshot_resource",
            "body",
            "resource",
        ):
            for key in ("sourceDisk", "source_disk"):
                request = {key: path(DISK)}
                if container:
                    request = {container: request}
                with self.subTest(container=container, key=key):
                    self.assertEqual(
                        request_field(request, ("sourceDisk", "source_disk")), path(DISK)
                    )

    def test_all_synthetic_examples_are_parseable(self):
        import json

        folder = Path(__file__).resolve().parents[1] / "examples" / "sample_events"
        files = sorted(folder.glob("*.json"))
        self.assertEqual(len(files), 5)
        for file in files:
            with self.subTest(file=file.name):
                self.assertIsNotNone(parse_event(envelope(json.loads(file.read_text()))))

    def test_falsey_nonobject_fields_are_invalid(self):
        for field in ("request", "status", "operation", "resource", "labels"):
            for invalid in ([], False, "", 0):
                value = entry()
                if field in ("request", "status"):
                    parent = value["protoPayload"]
                elif field == "labels":
                    parent = value.setdefault("resource", {})
                else:
                    parent = value
                parent[field] = invalid
                with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                    parse_event(envelope(value))

    def test_non_compute_service_is_ignored(self):
        value = entry()
        value["protoPayload"]["serviceName"] = "demo.example.invalid"
        self.assertIsNone(parse_event(envelope(value)))

    def test_missing_service_is_invalid(self):
        value = entry()
        del value["protoPayload"]["serviceName"]
        with self.assertRaises(ValueError):
            parse_event(envelope(value))

    def test_operation_flags_must_be_boolean(self):
        for flag in ("first", "last"):
            value = entry()
            value["operation"] = {flag: "true"}
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                parse_event(envelope(value))
