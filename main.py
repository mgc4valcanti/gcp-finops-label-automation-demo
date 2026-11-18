"""Cloud Run functions source-deployment entrypoint."""

import functions_framework

from finops_labels.handler import handle


@functions_framework.cloud_event
def process_finops_labels(cloud_event):
    handle(cloud_event)
