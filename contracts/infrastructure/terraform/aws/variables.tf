###############################################################################
# variables.tf — AWS Infrastructure Variables
###############################################################################

variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment (staging | prod)"
  type        = string
  validation {
    condition     = contains(["staging", "prod"], var.environment)
    error_message = "environment must be 'staging' or 'prod'."
  }
}

variable "cluster_name" {
  description = "EKS cluster name (also used as prefix for all resources)"
  type        = string
  default     = "qe-ai"
}

variable "domain_name" {
  description = "Primary domain (e.g. quantum-ai-saas.com)"
  type        = string
  default     = "quantum-ai-saas.com"
}

variable "manage_dns" {
  description = "Whether Terraform should manage Route53 zone (false if zone pre-exists)"
  type        = bool
  default     = false
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "private_subnet_cidrs" {
  description = "Private subnet CIDRs (one per AZ)"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
}

variable "public_subnet_cidrs" {
  description = "Public subnet CIDRs (one per AZ)"
  type        = list(string)
  default     = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
}

variable "redis_auth_token" {
  description = "Redis AUTH token (min 16 chars). Set via TF_VAR_redis_auth_token env var."
  type        = string
  sensitive   = true
}
