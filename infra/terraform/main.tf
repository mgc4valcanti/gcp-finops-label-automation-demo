locals {
  source_root = abspath("${path.module}/../..")
  deployment_files = toset([
    for filename in split("\n", trimspace(file("${path.module}/../../deployment-manifest.txt"))) :
    trimspace(filename) if trimspace(filename) != ""
  ])
  methods = [
    "v1.compute.disks.insert",
    "v1.compute.instances.attachDisk",
    "v1.compute.instances.insert",
    "v1.compute.snapshots.insert",
    "v1.compute.disks.createSnapshot",
  ]
  apis = toset([
    "artifactregistry.googleapis.com", "cloudbuild.googleapis.com",
    "cloudfunctions.googleapis.com", "compute.googleapis.com",
    "eventarc.googleapis.com", "logging.googleapis.com",
    "pubsub.googleapis.com", "run.googleapis.com", "storage.googleapis.com",
  ])
}

data "google_project" "host" {
  project_id = var.project_id
}

resource "google_project_service" "required" {
  for_each           = local.apis
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_service_account" "runtime" {
  project      = var.project_id
  account_id   = "${var.name}-runtime"
  display_name = "FinOps metadata propagation runtime"
}

resource "google_service_account" "trigger" {
  project      = var.project_id
  account_id   = "${var.name}-trigger"
  display_name = "FinOps Eventarc delivery"
}

resource "google_service_account" "build" {
  project      = var.project_id
  account_id   = "${var.name}-build"
  display_name = "FinOps function source build"
}

resource "google_project_iam_custom_role" "metadata" {
  project     = var.project_id
  role_id     = "${replace(var.name, "-", "_")}_metadata"
  title       = "FinOps Compute metadata"
  description = "Read label sources and update only disk and snapshot labels."
  permissions = [
    "compute.instances.get", "compute.disks.get", "compute.disks.setLabels",
    "compute.snapshots.get", "compute.snapshots.setLabels",
    "compute.zoneOperations.get", "compute.globalOperations.get",
  ]
}

# Custom project roles can only be granted within the project that defines them.
resource "google_project_iam_custom_role" "target_metadata" {
  for_each    = setsubtract(var.target_project_ids, toset([var.project_id]))
  project     = each.value
  role_id     = google_project_iam_custom_role.metadata.role_id
  title       = google_project_iam_custom_role.metadata.title
  permissions = google_project_iam_custom_role.metadata.permissions
}

resource "google_project_iam_member" "metadata" {
  for_each = var.target_project_ids
  project  = each.value
  role     = each.value == var.project_id ? google_project_iam_custom_role.metadata.name : google_project_iam_custom_role.target_metadata[each.value].name
  member   = "serviceAccount:${google_service_account.runtime.email}"
}

resource "google_project_iam_member" "event_receiver" {
  project = var.project_id
  role    = "roles/eventarc.eventReceiver"
  member  = "serviceAccount:${google_service_account.trigger.email}"
}

resource "google_project_iam_member" "build_logs" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.build.email}"
}

resource "google_project_iam_member" "build_source_reader" {
  project = var.project_id
  role    = "roles/storage.objectViewer"
  member  = "serviceAccount:${google_service_account.build.email}"
  condition {
    title       = "function_source_objects_only"
    description = "Read only the explicit source bucket and regional function staging objects."
    expression = join("", [
      "resource.type == 'storage.googleapis.com/Object' && (",
      "resource.name.startsWith('projects/_/buckets/${google_storage_bucket.source.name}/objects/') || ",
      "resource.name.startsWith('projects/_/buckets/gcf-v2-sources-${data.google_project.host.number}-${var.region}/objects/') || ",
      "resource.name.startsWith('projects/_/buckets/gcf-v2-uploads-${data.google_project.host.number}-${var.region}.cloudfunctions.appspot.com/objects/'))",
    ])
  }
}

resource "google_artifact_registry_repository" "function" {
  project       = var.project_id
  location      = var.region
  repository_id = var.name
  format        = "DOCKER"
  depends_on    = [google_project_service.required]
}

resource "google_artifact_registry_repository_iam_member" "build_writer" {
  project    = var.project_id
  location   = var.region
  repository = google_artifact_registry_repository.function.name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.build.email}"
}

resource "google_pubsub_topic" "audit" {
  project                    = var.project_id
  name                       = "${var.name}-audit"
  message_retention_duration = "86400s"
  depends_on                 = [google_project_service.required]
}

resource "google_logging_organization_sink" "compute" {
  name             = var.name
  org_id           = var.organization_id
  include_children = true
  destination      = "pubsub.googleapis.com/${google_pubsub_topic.audit.id}"
  filter = join("\n", [
    "log_id(\"cloudaudit.googleapis.com/activity\")",
    "protoPayload.serviceName=\"compute.googleapis.com\"",
    "protoPayload.methodName=(${join(" OR ", [for method in local.methods : "\"${method}\""])})",
    "resource.labels.project_id=(${join(" OR ", [for project in sort(tolist(var.target_project_ids)) : "\"${project}\""])})",
    "(NOT operation.last=true OR operation.first=true)",
  ])
}

resource "google_pubsub_topic_iam_member" "sink_publisher" {
  project = var.project_id
  topic   = google_pubsub_topic.audit.name
  role    = "roles/pubsub.publisher"
  member  = google_logging_organization_sink.compute.writer_identity
}

resource "google_storage_bucket" "source" {
  project                     = var.project_id
  name                        = "${var.project_id}-${var.name}-source"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  depends_on                  = [google_project_service.required]
}

# Explicit source allowlist: do not zip the workspace or Git history.
data "archive_file" "source" {
  type        = "zip"
  output_path = "${path.module}/function-source.zip"
  dynamic "source" {
    for_each = local.deployment_files
    content {
      content  = file("${local.source_root}/${source.value}")
      filename = source.value
    }
  }
  lifecycle {
    precondition {
      condition = alltrue([
        for filename in local.deployment_files :
        can(regex("^(main\\.py|pyproject\\.toml|requirements\\.txt|src/finops_labels/[a-z_]+\\.py)$", filename))
      ])
      error_message = "The deployment manifest must contain only approved application paths."
    }
  }
}

resource "google_storage_bucket_object" "source" {
  name   = "function-${data.archive_file.source.output_sha256}.zip"
  bucket = google_storage_bucket.source.name
  source = data.archive_file.source.output_path
}

resource "google_cloudfunctions2_function" "labels" {
  project  = var.project_id
  name     = var.name
  location = var.region

  build_config {
    runtime           = "python313"
    entry_point       = "process_finops_labels"
    service_account   = google_service_account.build.id
    docker_repository = google_artifact_registry_repository.function.id
    source {
      storage_source {
        bucket = google_storage_bucket.source.name
        object = google_storage_bucket_object.source.name
      }
    }
  }

  service_config {
    service_account_email            = google_service_account.runtime.email
    available_memory                 = "256M"
    timeout_seconds                  = 540
    min_instance_count               = 0
    max_instance_count               = 3
    max_instance_request_concurrency = 1
    ingress_settings                 = "ALLOW_INTERNAL_ONLY"
    environment_variables = {
      FINOPS_LABEL_KEYS = join(",", var.label_keys)
    }
  }

  event_trigger {
    trigger_region        = var.region
    event_type            = "google.cloud.pubsub.topic.v1.messagePublished"
    pubsub_topic          = google_pubsub_topic.audit.id
    service_account_email = google_service_account.trigger.email
    retry_policy          = "RETRY_POLICY_RETRY"
  }

  depends_on = [
    google_project_iam_member.metadata,
    google_project_iam_member.event_receiver,
    google_project_iam_member.build_logs,
    google_project_iam_member.build_source_reader,
    google_artifact_registry_repository_iam_member.build_writer,
    google_pubsub_topic_iam_member.sink_publisher,
  ]
}

resource "google_cloud_run_v2_service_iam_member" "trigger_invoker" {
  project  = var.project_id
  location = var.region
  name     = google_cloudfunctions2_function.labels.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.trigger.email}"
}
