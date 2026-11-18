"""Bounded structured logging fields for application outcomes."""

import json


def log(severity, action, **fields):
    # Do not pass resource names, label values, payloads or API error messages.
    print(json.dumps({"severity": severity, "action": action, **fields}), flush=True)
