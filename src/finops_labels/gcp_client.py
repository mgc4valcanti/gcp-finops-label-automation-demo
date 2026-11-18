"""Compute API adapter; clients are injected and credentials are resolved lazily."""

import time

from finops_labels.structured_log import log


class ComputeClient:
    """Read/merge/write with bounded recovery and a fresh fingerprint on retry."""

    def __init__(self, config, *, clients=None, sleep=time.sleep):
        from google.api_core import exceptions as errors
        from google.cloud import compute_v1

        self.compute = compute_v1
        self.retryable = (
            errors.NotFound,
            errors.ServiceUnavailable,
            errors.BadGateway,
            errors.GatewayTimeout,
            errors.TooManyRequests,
            errors.DeadlineExceeded,
            errors.InternalServerError,
            TimeoutError,
        )
        self.write_retryable = (
            *self.retryable,
            errors.Conflict,
            errors.PreconditionFailed,
            errors.Aborted,
        )
        self.config = config
        self.clients = clients if clients is not None else {}
        self.sleep = sleep

    def _client(self, kind):
        if kind not in self.clients:
            factory = {
                "instances": self.compute.InstancesClient,
                "disks": self.compute.DisksClient,
                "snapshots": self.compute.SnapshotsClient,
            }[kind]
            self.clients[kind] = factory()
        return self.clients[kind]

    def _pause(self, attempt, error):
        log("WARNING", "api_retry", attempt=attempt, error_type=type(error).__name__)
        self.sleep(self.config.retry_delay_seconds * (2 ** (attempt - 1)))

    def get(self, ref):
        args = {"project": ref.project, ref.kind[:-1]: ref.name}
        if ref.zone:
            args["zone"] = ref.zone
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                return self._client(ref.kind).get(
                    **args, retry=None, timeout=self.config.operation_timeout_seconds
                )
            except self.retryable as error:
                if attempt == self.config.max_attempts:
                    raise
                self._pause(attempt, error)

    def merge_labels(self, ref, inherited, excluded):
        for attempt in range(1, self.config.max_attempts + 1):
            current = self.get(ref)
            if excluded(ref.name, current.labels):
                return "gke"
            merged = dict(current.labels)
            merged.update(inherited)
            if merged == dict(current.labels):
                return "unchanged"
            args = {"project": ref.project, "resource": ref.name}
            if ref.kind == "disks":
                args["zone"] = ref.zone
                args["zone_set_labels_request_resource"] = self.compute.ZoneSetLabelsRequest(
                    labels=merged, label_fingerprint=current.label_fingerprint
                )
            else:
                args["global_set_labels_request_resource"] = self.compute.GlobalSetLabelsRequest(
                    labels=merged, label_fingerprint=current.label_fingerprint
                )
            try:
                operation = self._client(ref.kind).set_labels(
                    **args, retry=None, timeout=self.config.operation_timeout_seconds
                )
                operation.result(timeout=self.config.operation_timeout_seconds)
                return "updated"
            except self.write_retryable as error:
                if attempt == self.config.max_attempts:
                    raise
                self._pause(attempt, error)
