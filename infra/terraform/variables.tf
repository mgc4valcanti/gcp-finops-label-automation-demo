variable "project_id" {
  description = "Project hosting Pub/Sub, the function, and its build artifacts."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "Use a 6 to 30 character Google Cloud project ID."
  }
}

variable "organization_id" {
  description = "Numeric organization ID for the aggregated Audit Log sink."
  type        = string
  validation {
    condition     = can(regex("^[0-9]+$", var.organization_id))
    error_message = "Use a numeric organization ID."
  }
}

variable "target_project_ids" {
  description = "Explicit allowlist of projects where Compute metadata may be read and updated."
  type        = set(string)
  validation {
    condition     = length(var.target_project_ids) > 0 && alltrue([for project in var.target_project_ids : can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", project))])
    error_message = "Supply at least one valid Google Cloud project ID."
  }
}

variable "region" {
  description = "Function, Eventarc trigger and artifact location."
  type        = string
  default     = "us-central1"
}

variable "name" {
  description = "Short resource prefix. Use a unique prefix per deployment."
  type        = string
  default     = "finops-labels-demo"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,20}[a-z0-9]$", var.name))
    error_message = "Use 3 to 22 lowercase letters, digits or hyphens; start with a letter and end with a letter or digit."
  }
}

variable "label_keys" {
  description = "Allowlisted financial metadata keys; values are inherited from the source."
  type        = list(string)
  default     = ["nome_servidor", "area_negocio", "centro_custo", "equipe"]
  validation {
    condition     = length(var.label_keys) > 0 && alltrue([for key in var.label_keys : can(regex("^[a-z][a-z0-9_-]{0,62}$", key))])
    error_message = "Supply at least one valid Google Cloud label key."
  }
}
