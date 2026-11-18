import io
import json
import traceback
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

from finops_labels.config import Config
from finops_labels.handler import handle, pubsub_handler
from tests.helpers import DISK, SNAPSHOT, VM, entry, envelope, path, resource


class HandlerTests(unittest.TestCase):
    def test_every_event_through_transport_and_policy(self):
        for method, ref, request in (
            ("disks.insert", DISK, {"sourceInstance": path(VM)}),
            ("instances.attachDisk", VM, {"source": path(DISK)}),
            ("instances.insert", VM, {}),
            ("snapshots.insert", SNAPSHOT, {"sourceDisk": path(DISK)}),
            ("disks.createSnapshot", DISK, {"name": SNAPSHOT.name}),
        ):
            api = Mock()
            api.merge_labels.return_value = "updated"
            api.get.return_value = resource(
                {"nome_servidor": "demo-vm", "goog-terraform-provisioned": "true"},
                disks=[SimpleNamespace(source=path(DISK))],
            )
            with self.subTest(method=method):
                self.assertEqual(
                    handle(envelope(entry(method, ref, request)), api=api, config=Config()),
                    "processed",
                )

    def test_unsupported_event_does_not_create_clients(self):
        with patch("finops_labels.handler.ComputeClient") as factory:
            self.assertEqual(handle(envelope(entry("instances.delete"))), "ignored")
        factory.assert_not_called()

    def test_legacy_adapter(self):
        with patch("finops_labels.handler.handle", return_value="processed") as handler:
            self.assertEqual(pubsub_handler({"data": "example"}, object()), "processed")
        handler.assert_called_once_with({"data": "example"})

    def test_invalid_event_fails_with_sanitized_log(self):
        stream = io.StringIO()
        with redirect_stdout(stream), self.assertRaises(ValueError):
            handle({"data": "sensitive-payload"})
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload["error_type"], "ValueError")
        self.assertNotIn("sensitive-payload", stream.getvalue())

    def test_api_failure_is_raised_for_redelivery(self):
        api = Mock()
        api.get.side_effect = RuntimeError("sensitive-api-message")
        stream = io.StringIO()
        with redirect_stdout(stream), self.assertRaises(RuntimeError):
            handle(envelope(), api=api, config=Config())
        self.assertNotIn("sensitive-api-message", stream.getvalue())

    def test_env_configuration(self):
        with patch.dict(
            "os.environ", {"FINOPS_LABEL_KEYS": "nome_servidor, equipe", "FINOPS_MAX_ATTEMPTS": "2"}
        ):
            config = Config.from_env()
        self.assertEqual(config.label_keys, ("nome_servidor", "equipe"))
        self.assertEqual(config.max_attempts, 2)

    def test_invalid_configuration(self):
        for kwargs in (
            {"label_keys": ()},
            {"max_attempts": 0},
            {"retry_delay_seconds": -1},
            {"operation_timeout_seconds": 0},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Config(**kwargs)

    def test_api_exception_traceback_does_not_include_sensitive_details(self):
        api = Mock()
        api.get.side_effect = RuntimeError("sensitive-api-message")
        try:
            handle(envelope(), api=api, config=Config())
        except RuntimeError as error:
            rendered = "".join(traceback.format_exception(error))
            self.assertNotIn("sensitive-api-message", rendered)
            self.assertIn("see structured outcome", rendered)
        else:
            self.fail("Expected a retriable handler failure")

    def test_nonfinite_configuration_is_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            for field in ("retry_delay_seconds", "operation_timeout_seconds"):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    Config(**{field: value})

    def test_invalid_label_keys_are_rejected(self):
        for key in ("UpperCase", "bad key", "x" * 64, "", " "):
            with self.subTest(key=key), self.assertRaises(ValueError):
                Config(label_keys=(key,))
