"""Entrypoints for modern CloudEvents and legacy Pub/Sub data."""

from finops_labels.config import Config
from finops_labels.event_parser import parse_event
from finops_labels.gcp_client import ComputeClient
from finops_labels.label_service import propagate
from finops_labels.structured_log import log


def handle(event, *, api=None, config=None):
    try:
        parsed = parse_event(event)
        if parsed is None:
            log("INFO", "event_ignored")
            return "ignored"
        config = config or Config.from_env()
        result = propagate(parsed, api if api is not None else ComputeClient(config), config)
        log("INFO", "event_completed", method=parsed.method, result=result)
        return result
    except Exception as error:
        log("ERROR", "event_failed", error_type=type(error).__name__)
        # Framework tracebacks must not reveal API messages or payload fragments.
        if isinstance(error, ValueError):
            raise ValueError("Invalid label propagation input") from None
        raise RuntimeError("Label propagation failed; see structured outcome logs") from None


def pubsub_handler(event, context=None):
    """Legacy background-event adapter; context is not required by the policy."""
    return handle(event)
