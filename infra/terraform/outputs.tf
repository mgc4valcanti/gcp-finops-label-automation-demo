output "function_name" {
  description = "Deployed Gen2 function resource name."
  value       = google_cloudfunctions2_function.labels.id
}

output "sink_writer_identity" {
  description = "Sink identity granted publisher on this topic only."
  value       = google_logging_organization_sink.compute.writer_identity
}

output "audit_topic" {
  description = "Pub/Sub topic receiving filtered Audit Logs."
  value       = google_pubsub_topic.audit.id
}
