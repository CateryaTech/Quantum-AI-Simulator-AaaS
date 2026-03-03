###############################################################################
# Quantum-Ethical AI AaaS — AWS Infrastructure (EKS + RDS + ElastiCache)
#
# Resources:
#   - VPC with public/private subnets across 3 AZs
#   - EKS cluster (v1.29) with managed node groups
#   - RDS PostgreSQL 15 Multi-AZ
#   - ElastiCache Redis 7 Cluster Mode
#   - ECR repositories (api, worker, frontend)
#   - ALB (via AWS Load Balancer Controller in k8s)
#   - ACM certificate for custom domain
#   - S3 + CloudFront CDN for frontend assets
#   - IAM roles (IRSA) for workload identity
#
# Author : Ary HH <cateryatech@proton.me>
# GitHub : https://github.com/cateryatech
###############################################################################

terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.27"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.13"
    }
  }

  backend "s3" {
    bucket         = "qe-ai-terraform-state"
    key            = "aws/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "qe-ai-terraform-lock"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "quantum-ethical-ai"
      Environment = var.environment
      ManagedBy   = "terraform"
      Owner       = "cateryatech"
    }
  }
}

# ─── Data sources ──────────────────────────────────────────────────────────────
data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

# ─── VPC ───────────────────────────────────────────────────────────────────────
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.5"

  name = "${var.cluster_name}-vpc"
  cidr = var.vpc_cidr

  azs             = slice(data.aws_availability_zones.available.names, 0, 3)
  private_subnets = var.private_subnet_cidrs
  public_subnets  = var.public_subnet_cidrs

  enable_nat_gateway     = true
  single_nat_gateway     = var.environment != "prod"   # save cost on staging
  enable_vpn_gateway     = false
  enable_dns_hostnames   = true
  enable_dns_support     = true

  # Required tags for EKS ALB controller
  public_subnet_tags = {
    "kubernetes.io/role/elb"                        = "1"
    "kubernetes.io/cluster/${var.cluster_name}"     = "owned"
  }
  private_subnet_tags = {
    "kubernetes.io/role/internal-elb"               = "1"
    "kubernetes.io/cluster/${var.cluster_name}"     = "owned"
  }
}

# ─── EKS Cluster ───────────────────────────────────────────────────────────────
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.8"

  cluster_name    = var.cluster_name
  cluster_version = "1.29"

  cluster_endpoint_public_access  = true
  cluster_endpoint_private_access = true

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  # Cluster addons
  cluster_addons = {
    coredns = { most_recent = true }
    kube-proxy = { most_recent = true }
    vpc-cni = {
      most_recent    = true
      before_compute = true
      configuration_values = jsonencode({
        env = {
          ENABLE_PREFIX_DELEGATION = "true"
          WARM_PREFIX_TARGET       = "1"
        }
      })
    }
    aws-ebs-csi-driver = { most_recent = true }
  }

  # Managed node groups
  eks_managed_node_groups = {
    # API + Web workloads — general purpose
    api = {
      name           = "${var.cluster_name}-api-ng"
      instance_types = ["m7g.large"]    # ARM Graviton3 — 40% cheaper
      ami_type       = "AL2023_ARM_64_STANDARD"
      capacity_type  = "ON_DEMAND"

      min_size     = 2
      max_size     = 20
      desired_size = 3

      disk_size = 50

      labels = {
        role = "api"
      }

      taints = []
    }

    # Celery workers — compute optimised
    worker = {
      name           = "${var.cluster_name}-worker-ng"
      instance_types = ["c7g.xlarge"]   # ARM compute, 4 vCPU
      ami_type       = "AL2023_ARM_64_STANDARD"
      capacity_type  = "SPOT"           # Spot for workers = 70% savings

      min_size     = 1
      max_size     = 50
      desired_size = 2

      disk_size = 30

      labels = {
        role = "worker"
      }

      taints = [{
        key    = "workload"
        value  = "celery"
        effect = "NO_SCHEDULE"
      }]
    }

    # Monitoring node — dedicated
    monitoring = {
      name           = "${var.cluster_name}-mon-ng"
      instance_types = ["t4g.medium"]
      ami_type       = "AL2023_ARM_64_STANDARD"
      capacity_type  = "ON_DEMAND"

      min_size     = 1
      max_size     = 2
      desired_size = 1

      disk_size = 100

      labels = {
        role = "monitoring"
      }
    }
  }

  # Access entries (replaces aws_auth configmap)
  enable_cluster_creator_admin_permissions = true
}

# ─── RDS PostgreSQL ─────────────────────────────────────────────────────────────
resource "aws_db_subnet_group" "main" {
  name       = "${var.cluster_name}-db-subnet"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_security_group" "rds" {
  name   = "${var.cluster_name}-rds-sg"
  vpc_id = module.vpc.vpc_id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [module.eks.node_security_group_id]
  }
}

resource "aws_rds_cluster" "main" {
  cluster_identifier     = "${var.cluster_name}-aurora"
  engine                 = "aurora-postgresql"
  engine_version         = "15.4"
  database_name          = "quantum_ethical_ai"
  master_username        = "qeadmin"
  manage_master_user_password = true   # AWS Secrets Manager

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]

  backup_retention_period = var.environment == "prod" ? 7 : 1
  preferred_backup_window = "02:00-03:00"
  skip_final_snapshot     = var.environment != "prod"

  serverlessv2_scaling_configuration {
    min_capacity = var.environment == "prod" ? 1.0 : 0.5
    max_capacity = var.environment == "prod" ? 16.0 : 4.0
  }

  deletion_protection = var.environment == "prod"
  storage_encrypted   = true

  tags = { Name = "${var.cluster_name}-aurora" }
}

resource "aws_rds_cluster_instance" "main" {
  count               = var.environment == "prod" ? 2 : 1
  identifier          = "${var.cluster_name}-aurora-${count.index}"
  cluster_identifier  = aws_rds_cluster.main.id
  instance_class      = "db.serverless"
  engine              = aws_rds_cluster.main.engine
  engine_version      = aws_rds_cluster.main.engine_version
  publicly_accessible = false
}

# ─── ElastiCache Redis Cluster ─────────────────────────────────────────────────
resource "aws_elasticache_subnet_group" "main" {
  name       = "${var.cluster_name}-redis-subnet"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_security_group" "redis" {
  name   = "${var.cluster_name}-redis-sg"
  vpc_id = module.vpc.vpc_id

  ingress {
    from_port       = 6379
    to_port         = 6380
    protocol        = "tcp"
    security_groups = [module.eks.node_security_group_id]
  }
}

resource "aws_elasticache_replication_group" "main" {
  replication_group_id = "${var.cluster_name}-redis"
  description          = "Redis cluster for QE-AI platform"

  node_type            = var.environment == "prod" ? "cache.r7g.large" : "cache.t4g.micro"
  port                 = 6379
  parameter_group_name = "default.redis7.cluster.on"
  engine_version       = "7.1"

  # Cluster mode — 3 shards × 1 replica = 6 nodes (prod)
  num_node_groups         = var.environment == "prod" ? 3 : 1
  replicas_per_node_group = var.environment == "prod" ? 1 : 0

  subnet_group_name  = aws_elasticache_subnet_group.main.name
  security_group_ids = [aws_security_group.redis.id]

  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  auth_token                 = var.redis_auth_token

  automatic_failover_enabled = var.environment == "prod"
  multi_az_enabled           = var.environment == "prod"

  snapshot_retention_limit = var.environment == "prod" ? 5 : 0
  snapshot_window          = "03:00-05:00"

  tags = { Name = "${var.cluster_name}-redis" }
}

# ─── ECR Repositories ──────────────────────────────────────────────────────────
locals {
  ecr_repos = ["api", "worker", "frontend"]
}

resource "aws_ecr_repository" "main" {
  for_each = toset(local.ecr_repos)
  name     = "${var.cluster_name}/${each.key}"

  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true    # Vulnerability scan on every push
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_ecr_lifecycle_policy" "main" {
  for_each   = aws_ecr_repository.main
  repository = each.value.name

  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep last 10 images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
      action = { type = "expire" }
    }]
  })
}

# ─── ACM Certificate ───────────────────────────────────────────────────────────
resource "aws_acm_certificate" "main" {
  domain_name               = var.domain_name
  subject_alternative_names = ["*.${var.domain_name}"]
  validation_method         = "DNS"

  lifecycle {
    create_before_destroy = true
  }
}

# ─── S3 + CloudFront CDN for frontend ─────────────────────────────────────────
resource "aws_s3_bucket" "frontend" {
  bucket = "${var.cluster_name}-frontend-assets"
}

resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = aws_s3_bucket.frontend.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_cloudfront_origin_access_control" "frontend" {
  name                              = "${var.cluster_name}-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  default_root_object = "index.html"
  aliases             = [var.domain_name, "www.${var.domain_name}"]
  price_class         = "PriceClass_100"   # US + Europe + Asia

  origin {
    domain_name              = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id                = "S3-frontend"
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend.id
  }

  default_cache_behavior {
    allowed_methods        = ["GET", "HEAD", "OPTIONS"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "S3-frontend"
    viewer_protocol_policy = "redirect-to-https"
    compress               = true

    forwarded_values {
      query_string = false
      cookies { forward = "none" }
    }

    min_ttl     = 0
    default_ttl = 3600
    max_ttl     = 86400
  }

  # SPA — serve index.html for 403/404
  custom_error_response {
    error_code         = 403
    response_code      = 200
    response_page_path = "/index.html"
  }
  custom_error_response {
    error_code         = 404
    response_code      = 200
    response_page_path = "/index.html"
  }

  viewer_certificate {
    acm_certificate_arn      = aws_acm_certificate.main.arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }

  restrictions {
    geo_restriction { restriction_type = "none" }
  }
}

# ─── Route53 DNS ───────────────────────────────────────────────────────────────
resource "aws_route53_zone" "main" {
  count = var.manage_dns ? 1 : 0
  name  = var.domain_name
}

# ─── IAM IRSA for workloads ────────────────────────────────────────────────────
module "irsa_api" {
  source    = "terraform-aws-modules/iam/aws//modules/iam-role-for-service-accounts-eks"
  version   = "~> 5.37"

  role_name = "${var.cluster_name}-api-irsa"

  oidc_providers = {
    main = {
      provider_arn               = module.eks.oidc_provider_arn
      namespace_service_accounts = ["quantum-ethical:qe-api-sa"]
    }
  }

  role_policy_arns = {
    SecretsManager = "arn:aws:iam::aws:policy/SecretsManagerReadWrite"
  }
}

# ─── Outputs ──────────────────────────────────────────────────────────────────
output "cluster_name" {
  value = module.eks.cluster_name
}
output "cluster_endpoint" {
  value     = module.eks.cluster_endpoint
  sensitive = true
}
output "ecr_urls" {
  value = { for k, v in aws_ecr_repository.main : k => v.repository_url }
}
output "rds_cluster_endpoint" {
  value     = aws_rds_cluster.main.endpoint
  sensitive = true
}
output "redis_primary_endpoint" {
  value     = aws_elasticache_replication_group.main.primary_endpoint_address
  sensitive = true
}
output "cloudfront_domain" {
  value = aws_cloudfront_distribution.frontend.domain_name
}
output "certificate_arn" {
  value = aws_acm_certificate.main.arn
}
