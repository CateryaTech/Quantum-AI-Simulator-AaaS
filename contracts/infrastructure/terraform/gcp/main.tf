###############################################################################
# Quantum-Ethical AI AaaS — GCP Infrastructure
#
# Resources:
#   - Cloud Run services (api, worker as jobs)
#   - Cloud SQL PostgreSQL 15 (private IP)
#   - Memorystore Redis 7
#   - Artifact Registry (Docker images)
#   - Cloud CDN + Cloud Load Balancer (HTTPS)
#   - Cloud Armor WAF
#   - Secret Manager
#   - VPC Serverless Connector
#
# Author : Ary HH <cateryatech@proton.me>
###############################################################################

terraform {
  required_version = ">= 1.7.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.20"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.20"
    }
  }

  backend "gcs" {
    bucket = "qe-ai-terraform-state-gcp"
    prefix = "gcp/terraform.tfstate"
  }
}

provider "google" {
  project = var.project_id
  region  = var.gcp_region
}

provider "google-beta" {
  project = var.project_id
  region  = var.gcp_region
}

# ─── Variables ────────────────────────────────────────────────────────────────
variable "project_id"   { type = string }
variable "gcp_region"   { type = string; default = "us-central1" }
variable "environment"  { type = string; default = "staging" }
variable "domain_name"  { type = string; default = "quantum-ai-saas.com" }
variable "db_password"  { type = string; sensitive = true }

locals {
  name_prefix = "qe-ai-${var.environment}"
  is_prod     = var.environment == "prod"
}

# ─── Enable APIs ──────────────────────────────────────────────────────────────
resource "google_project_service" "required_apis" {
  for_each = toset([
    "run.googleapis.com",
    "sqladmin.googleapis.com",
    "redis.googleapis.com",
    "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "vpcaccess.googleapis.com",
    "compute.googleapis.com",
    "cloudarmor.googleapis.com",
  ])
  service            = each.key
  disable_on_destroy = false
}

# ─── VPC ───────────────────────────────────────────────────────────────────────
resource "google_compute_network" "main" {
  name                    = "${local.name_prefix}-vpc"
  auto_create_subnetworks = false
  depends_on              = [google_project_service.required_apis]
}

resource "google_compute_subnetwork" "main" {
  name          = "${local.name_prefix}-subnet"
  ip_cidr_range = "10.10.0.0/24"
  region        = var.gcp_region
  network       = google_compute_network.main.id

  private_ip_google_access = true
}

# Serverless VPC connector (Cloud Run → VPC)
resource "google_vpc_access_connector" "main" {
  name          = "${local.name_prefix}-connector"
  region        = var.gcp_region
  ip_cidr_range = "10.10.1.0/28"
  network       = google_compute_network.main.name
  min_instances = 2
  max_instances = local.is_prod ? 10 : 3
}

# ─── Cloud SQL (PostgreSQL 15) ─────────────────────────────────────────────────
resource "google_sql_database_instance" "main" {
  name             = "${local.name_prefix}-postgres"
  database_version = "POSTGRES_15"
  region           = var.gcp_region

  settings {
    tier              = local.is_prod ? "db-custom-4-16384" : "db-f1-micro"
    availability_type = local.is_prod ? "REGIONAL" : "ZONAL"
    disk_autoresize   = true
    disk_size         = local.is_prod ? 100 : 20

    backup_configuration {
      enabled                        = true
      start_time                     = "02:00"
      point_in_time_recovery_enabled = local.is_prod
      transaction_log_retention_days = local.is_prod ? 7 : 1
    }

    ip_configuration {
      ipv4_enabled                                  = false
      private_network                               = google_compute_network.main.id
      enable_private_path_for_google_cloud_services = true
    }

    insights_config {
      query_insights_enabled  = true
      query_string_length     = 1024
      record_application_tags = true
    }
  }

  deletion_protection = local.is_prod
}

resource "google_sql_database" "app" {
  name     = "quantum_ethical_ai"
  instance = google_sql_database_instance.main.name
}

resource "google_sql_user" "app" {
  name     = "qeadmin"
  instance = google_sql_database_instance.main.name
  password = var.db_password
}

# ─── Memorystore Redis ─────────────────────────────────────────────────────────
resource "google_redis_cluster" "main" {
  provider           = google-beta
  name               = "${local.name_prefix}-redis"
  region             = var.gcp_region
  shard_count        = local.is_prod ? 3 : 1
  replica_count      = local.is_prod ? 1 : 0
  redis_version      = "REDIS_7_0"
  transit_encryption_mode = "SERVER_AUTHENTICATION"
  authorization_mode      = "AUTH_DISABLED"

  psc_configs {
    network = google_compute_network.main.id
  }

  depends_on = [google_project_service.required_apis]
}

# ─── Artifact Registry ─────────────────────────────────────────────────────────
resource "google_artifact_registry_repository" "main" {
  location      = var.gcp_region
  repository_id = "${local.name_prefix}-images"
  description   = "Docker images for QE-AI platform"
  format        = "DOCKER"

  cleanup_policies {
    id     = "keep-recent-10"
    action = "KEEP"
    most_recent_versions { keep_count = 10 }
  }
}

# ─── Secret Manager ───────────────────────────────────────────────────────────
locals {
  secrets = {
    db_url        = "postgresql+asyncpg://qeadmin:${var.db_password}@${google_sql_database_instance.main.private_ip_address}/quantum_ethical_ai"
    redis_url     = "redis://${google_redis_cluster.main.discovery_endpoints[0].address}:${google_redis_cluster.main.discovery_endpoints[0].port}/0"
  }
}

resource "google_secret_manager_secret" "main" {
  for_each  = { db_url = "", redis_url = "" }
  secret_id = "${local.name_prefix}-${replace(each.key, "_", "-")}"

  replication {
    auto {}
  }
}

# ─── Cloud Run — API ──────────────────────────────────────────────────────────
resource "google_cloud_run_v2_service" "api" {
  name     = "${local.name_prefix}-api"
  location = var.gcp_region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.cloud_run.email

    vpc_access {
      connector = google_vpc_access_connector.main.id
      egress    = "PRIVATE_RANGES_ONLY"
    }

    scaling {
      min_instance_count = local.is_prod ? 2 : 0
      max_instance_count = local.is_prod ? 100 : 10
    }

    containers {
      image = "${var.gcp_region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.main.repository_id}/api:latest"

      resources {
        limits = {
          cpu    = local.is_prod ? "4" : "1"
          memory = local.is_prod ? "2Gi" : "512Mi"
        }
        startup_cpu_boost = true
        cpu_idle          = false   # Always-on CPU for low-latency
      }

      ports {
        container_port = 8000
      }

      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.main["db_url"].secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "REDIS_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.main["redis_url"].secret_id
            version = "latest"
          }
        }
      }
      env { name = "ENVIRONMENT"; value = var.environment }

      liveness_probe {
        http_get { path = "/api/v1/health" }
        initial_delay_seconds = 30
        period_seconds        = 10
        failure_threshold     = 3
      }
    }
  }
}

# ─── Service Account ──────────────────────────────────────────────────────────
resource "google_service_account" "cloud_run" {
  account_id   = "${local.name_prefix}-run-sa"
  display_name = "QE-AI Cloud Run Service Account"
}

resource "google_project_iam_member" "secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.cloud_run.email}"
}

# ─── Cloud Armor WAF ──────────────────────────────────────────────────────────
resource "google_compute_security_policy" "main" {
  name = "${local.name_prefix}-waf"

  rule {
    action   = "deny(403)"
    priority = 1000
    match {
      expr { expression = "evaluatePreconfiguredExpr('sqli-stable')" }
    }
    description = "Block SQL injection"
  }

  rule {
    action   = "deny(403)"
    priority = 1001
    match {
      expr { expression = "evaluatePreconfiguredExpr('xss-stable')" }
    }
    description = "Block XSS"
  }

  rule {
    action   = "throttle"
    priority = 2000
    match {
      versioned_expr = "SRC_IPS_V1"
      config { src_ip_ranges = ["*"] }
    }
    rate_limit_options {
      conform_action = "allow"
      exceed_action  = "deny(429)"
      rate_limit_threshold {
        count        = 1000
        interval_sec = 60
      }
    }
    description = "Rate limit 1000 req/min per IP"
  }

  rule {
    action   = "allow"
    priority = 2147483647
    match {
      versioned_expr = "SRC_IPS_V1"
      config { src_ip_ranges = ["*"] }
    }
    description = "Default allow"
  }
}

# ─── Outputs ──────────────────────────────────────────────────────────────────
output "api_url"              { value = google_cloud_run_v2_service.api.uri }
output "registry_url"         { value = "${var.gcp_region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.main.repository_id}" }
output "db_private_ip"        { value = google_sql_database_instance.main.private_ip_address; sensitive = true }
output "redis_discovery_endpoint" { value = google_redis_cluster.main.discovery_endpoints[0].address; sensitive = true }
