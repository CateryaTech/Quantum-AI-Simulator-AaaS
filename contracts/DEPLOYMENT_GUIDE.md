# DEPLOYMENT_GUIDE.md
# Quantum-Ethical AI AaaS v2 — Production Deployment

> **Author:** Ary HH · cateryatech@proton.me  
> **Repo:** https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS  
> **Branch:** feature/deployment-v1  
> **Last updated:** 2026-03-02

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Local Development](#2-local-development)
3. [Infrastructure (Terraform)](#3-infrastructure-terraform)
4. [Kubernetes Cluster Setup](#4-kubernetes-cluster-setup)
5. [SSL / Domain Setup](#5-ssl--domain-setup)
6. [CI/CD Pipeline](#6-cicd-pipeline)
7. [Monitoring & Observability](#7-monitoring--observability)
8. [Scaling & Performance](#8-scaling--performance)
9. [Security & Vulnerability Management](#9-security--vulnerability-management)
10. [Rollback Procedures](#10-rollback-procedures)
11. [Troubleshooting](#11-troubleshooting)
12. [Cost Estimates](#12-cost-estimates)

---

## 1. Prerequisites

### Required Tools

```bash
# Check versions
python3 --version       # >= 3.11
node --version           # >= 20 LTS
docker --version         # >= 25
kubectl version --client # >= 1.29
helm version             # >= 3.14
terraform --version      # >= 1.7
aws --version            # >= 2 (AWS CLI)
certbot --version        # >= 2.9
```

Install all at once (Ubuntu/Debian):

```bash
# Python 3.11
sudo apt-get install -y python3.11 python3.11-venv python3-pip

# Node 20 (via nvm)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
nvm install 20 && nvm use 20

# Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl && sudo mv kubectl /usr/local/bin/

# Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Terraform
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform

# AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip && sudo ./aws/install

# certbot
sudo apt install -y certbot python3-certbot-nginx
```

### Required Accounts / Credentials

| Service | Purpose | Where to get |
|---------|---------|--------------|
| AWS / GCP / Azure | Cloud infrastructure | Cloud provider console |
| Auth0 | JWT authentication | auth0.com |
| Stripe | Payment processing | stripe.com |
| Groq | LLM explanations | console.groq.com |
| NOWPayments | Crypto payments | nowpayments.io |
| Infura / Alchemy | Blockchain RPC | infura.io |
| Sentry | Error tracking | sentry.io |
| Codecov | Coverage reports | codecov.io |
| Cloudflare / Route53 | DNS management | DNS provider |

---

## 2. Local Development

```bash
# 1. Clone repo
git clone https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS.git
cd Quantum-AI-Simulator-AaaS
git checkout -b feature/deployment-v1

# 2. Setup
make setup

# 3. Configure environment
cp .env.example .env
# Edit .env with your local values

# 4. Start services
make up

# 5. Run migrations
make migrate

# 6. Verify
curl http://localhost:8000/api/v1/health
# → {"status":"ok","version":"2.0.0"}

# 7. Run tests
make test
```

**Available at:**
- API:        http://localhost:8000
- Frontend:   http://localhost:3000
- Grafana:    http://localhost:3001 (admin/admin123)
- Prometheus: http://localhost:9090
- Flower:     http://localhost:5555
- pgAdmin:    http://localhost:5050 (optional)

---

## 3. Infrastructure (Terraform)

### Option A — AWS (EKS + Aurora + ElastiCache)

```bash
# 1. Configure AWS credentials
aws configure
# AWS Access Key ID: ...
# AWS Secret Access Key: ...
# Default region: us-east-1

# 2. Create S3 state bucket (one-time)
aws s3 mb s3://qe-ai-terraform-state --region us-east-1
aws dynamodb create-table \
  --table-name qe-ai-terraform-lock \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST

# 3. Init Terraform
cd infrastructure/terraform/aws
terraform init

# 4. Plan staging
terraform plan \
  -var="environment=staging" \
  -var="redis_auth_token=your-32char-redis-secret"

# 5. Apply staging
terraform apply \
  -var="environment=staging" \
  -var="redis_auth_token=your-32char-redis-secret"

# 6. Get kubeconfig
aws eks update-kubeconfig \
  --region us-east-1 \
  --name qe-ai-staging

# 7. Verify
kubectl get nodes
```

**Cost estimate (staging):** ~$180/month (EKS: $72, RDS Serverless: $30, Redis t4g.micro: $15, other: $63)

### Option B — GCP (Cloud Run)

```bash
cd infrastructure/terraform/gcp
terraform init
terraform plan \
  -var="project_id=your-project" \
  -var="environment=staging" \
  -var="db_password=secure-password"
terraform apply ...
```

**Cost estimate (staging):** ~$120/month (Cloud Run: $40, Cloud SQL: $50, Memorystore: $30)

### Option C — Azure (AKS)

```bash
az login
cd infrastructure/terraform/azure
terraform init
terraform apply \
  -var="environment=staging" \
  -var="db_admin_password=Secure-Password-123!"
```

---

## 4. Kubernetes Cluster Setup

### Install Core Components

```bash
# Set kubeconfig
export KUBECONFIG=~/.kube/config

# 1. NGINX Ingress Controller
helm upgrade --install ingress-nginx ingress-nginx \
  --repo https://kubernetes.github.io/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.replicaCount=2 \
  --set controller.metrics.enabled=true \
  --wait

# 2. cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/latest/download/cert-manager.yaml
kubectl wait --namespace cert-manager --for=condition=ready pod \
  --selector=app.kubernetes.io/instance=cert-manager --timeout=120s

# 3. KEDA (Celery auto-scaling)
helm repo add kedacore https://kedacore.github.io/charts
helm repo update
helm upgrade --install keda kedacore/keda \
  --namespace keda --create-namespace --wait

# 4. AWS Load Balancer Controller (AWS only)
helm repo add eks https://aws.github.io/eks-charts
helm upgrade --install aws-load-balancer-controller eks/aws-load-balancer-controller \
  --namespace kube-system \
  --set clusterName=qe-ai-staging \
  --set serviceAccount.annotations."eks\.amazonaws\.com/role-arn"=arn:aws:iam::ACCOUNT:role/qe-ai-api-irsa

# 5. Prometheus + Grafana monitoring stack
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace \
  --set grafana.adminPassword=admin123 \
  --wait

# 6. Create secrets
kubectl create secret generic qe-secrets \
  --namespace quantum-ethical \
  --from-literal=database-url="$DATABASE_URL" \
  --from-literal=redis-url="$REDIS_URL" \
  --from-literal=secret-key="$SECRET_KEY" \
  --from-literal=celery-broker-url="$CELERY_BROKER_URL" \
  --from-literal=groq-api-key="$GROQ_API_KEY"

# 7. Apply application manifests
kubectl apply -f k8s/base/full-stack.yaml

# 8. Initialise Redis cluster
make redis-init

# 9. Verify
kubectl get pods -n quantum-ethical
kubectl get svc -n quantum-ethical
kubectl get ingress -n quantum-ethical
```

### Deploy Application

```bash
# Build and push images
IMAGE_TAG=$(git rev-parse --short HEAD)
make build IMAGE_TAG=$IMAGE_TAG
make push IMAGE_TAG=$IMAGE_TAG

# Deploy with Helm
helm upgrade --install qe-ai ./infrastructure/helm/qe-ai \
  --namespace quantum-ethical \
  --set image.api.tag=$IMAGE_TAG \
  --set image.worker.tag=$IMAGE_TAG \
  --set environment=staging \
  --values ./infrastructure/helm/values-staging.yaml \
  --wait --atomic
```

---

## 5. SSL / Domain Setup

### DNS Configuration

Point these DNS records to your load balancer IP/hostname:

```
Type  Name                          Value
A     quantum-ai-saas.com           → <LOAD_BALANCER_IP>
A     www.quantum-ai-saas.com       → <LOAD_BALANCER_IP>
A     api.quantum-ai-saas.com       → <LOAD_BALANCER_IP>
A     staging.quantum-ai-saas.com   → <STAGING_LB_IP>
```

Get your load balancer address:
```bash
kubectl get svc -n ingress-nginx ingress-nginx-controller \
  -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'
```

### Let's Encrypt (VM/VPS)

```bash
# Obtain certificate
make ssl-setup DOMAIN=quantum-ai-saas.com EMAIL=cateryatech@proton.me

# Test renewal
sudo certbot renew --dry-run

# Check expiry
openssl s_client -connect quantum-ai-saas.com:443 2>/dev/null | openssl x509 -noout -dates
```

### cert-manager (Kubernetes)

cert-manager automatically handles certificate issuance and renewal when you apply `k8s/base/full-stack.yaml`. The `ClusterIssuer` uses Let's Encrypt with HTTP-01 challenge via NGINX Ingress.

```bash
# Check certificate status
kubectl get certificates -n quantum-ethical
kubectl describe certificate qe-tls -n quantum-ethical

# Check ClusterIssuer
kubectl describe clusterissuer letsencrypt-prod
```

### AWS ACM (AWS-specific)

```bash
# Certificate is created by Terraform
# Validate via Route53 (auto-done by Terraform if manage_dns=true)
aws acm describe-certificate \
  --certificate-arn $(terraform output -raw certificate_arn) \
  --query 'Certificate.Status'
```

---

## 6. CI/CD Pipeline

### GitHub Secrets Required

Add these in **GitHub → Settings → Secrets → Actions**:

| Secret | Value |
|--------|-------|
| `AWS_ACCESS_KEY_ID` | IAM access key (staging) |
| `AWS_SECRET_ACCESS_KEY` | IAM secret key (staging) |
| `AWS_ACCESS_KEY_ID_PROD` | IAM access key (prod) |
| `AWS_SECRET_ACCESS_KEY_PROD` | IAM secret key (prod) |
| `REDIS_AUTH_TOKEN` | 32+ char random string |
| `GROQ_API_KEY_TEST` | Groq key for CI tests |
| `CODECOV_TOKEN` | Codecov upload token |
| `SLACK_WEBHOOK` | Slack incoming webhook URL |

### Environment Protection Rules

In **GitHub → Settings → Environments**:

1. Create environment **`production`**
2. Add **Required reviewers** (your username)
3. Add **Deployment branches**: only `main`
4. Add secret: `AWS_ACCESS_KEY_ID_PROD`, `AWS_SECRET_ACCESS_KEY_PROD`

### Pipeline Flow

```
Push to branch → CI (lint + security + test + build)
                       ↓ (main branch only)
              Deploy to Staging → Smoke tests
                       ↓ (manual trigger)
              Manual Approval Gate
                       ↓
              Canary Deploy (10% traffic)
                       ↓ (5 min monitoring)
              Full Production Deploy
```

### Running Tests Locally (matches CI)

```bash
# Lint
make lint

# Security scan
make security

# Full test suite
make test

# Match exact CI command
pytest tests/ \
  --cov=backend \
  --cov-report=term-missing \
  --cov-fail-under=70 \
  -n auto \
  --timeout=60 \
  -v
```

---

## 7. Monitoring & Observability

### Grafana Dashboards

Access at `http://localhost:3001` (local) or `https://grafana.quantum-ai-saas.com` (prod).

Pre-built dashboards:
- **QE-AI Platform Overview** — request rate, latency, error rate, active users
- **Celery Worker Health** — queue depth, task success/failure, worker count
- **Kubernetes Resource Usage** — CPU/memory per pod/namespace
- **PostgreSQL** — query latency, connections, cache hit rate
- **Redis Cluster** — memory usage, commands/sec, replication lag
- **Green Metrics** — CO₂ per audit, energy trend, grade distribution

### Key Alerts

```yaml
# High error rate alert (already in prometheus config)
- alert: HighErrorRate5xx
  expr:  rate(http_requests_total{status=~"5.."}[5m]) > 0.01
  for:   2m
  labels:
    severity: critical

- alert: WorkerQueueDepth
  expr:  redis_list_length{key="celery"} > 500
  for:   5m
  labels:
    severity: warning
```

### Log Access

```bash
# API logs
kubectl logs -f deploy/qe-api -n quantum-ethical --tail=100

# Worker logs
kubectl logs -f deploy/qe-worker -n quantum-ethical --tail=100

# NGINX access logs
kubectl logs -f -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx --tail=50

# CloudWatch (AWS)
aws logs tail /aws/eks/qe-ai-prod/cluster --follow
```

---

## 8. Scaling & Performance

### Manual Scaling

```bash
# Scale API immediately
make k8s-scale REPLICAS=10

# Scale workers
kubectl scale deploy/qe-worker --replicas=20 -n quantum-ethical
```

### HPA Configuration

API scales automatically based on CPU (65%), memory (75%), and HTTP RPS (300/pod).
Workers scale via **KEDA** based on Redis queue depth (1 worker per 10 tasks).

```bash
# Check HPA status
kubectl get hpa -n quantum-ethical
kubectl describe hpa qe-api-hpa -n quantum-ethical

# Check KEDA scaler
kubectl get scaledobject -n quantum-ethical
```

### Redis Cluster Performance

The Redis StatefulSet uses cluster mode with 3 shards × 1 replica.
Celery queues are distributed across shards:
- `celery`      → default tasks
- `simulations` → quantum simulation tasks (higher priority)
- `audits`      → ethical audit tasks
- `certificates`→ NFT certificate issuance

---

## 9. Security & Vulnerability Management

### Dependabot

Dependabot is configured in `.github/dependabot.yml` and automatically:
- Scans Python (pip), JavaScript (npm), Docker, GitHub Actions, Terraform weekly
- Groups minor/patch updates to reduce PR noise
- Opens PRs with security patches

Enable at: **GitHub → Settings → Security → Dependabot alerts**

### Penetration Testing Plan

Schedule regular security assessments:

**Quarterly (every 3 months):**
- [ ] OWASP ZAP automated scan against staging
- [ ] Burp Suite API security testing
- [ ] npm audit + pip safety check
- [ ] Trivy container scan
- [ ] Bandit SAST scan on all new code

**Semi-Annual:**
- [ ] External pen test (recommended vendors: HackerOne, Bugcrowd)
- [ ] Social engineering assessment
- [ ] Cloud misconfiguration review (AWS Trusted Advisor / Security Hub)
- [ ] Secret scanning (GitHub secret scanning + truffleHog)

**Before each major release:**
- [ ] Full CI security scan passes
- [ ] Dependency vulnerability scan clean (no CRITICAL/HIGH)
- [ ] OWASP Top 10 checklist review

**Run security scan now:**
```bash
# SAST
make security-bandit

# Dependency CVEs
make security-safety

# Container scan
make security-trivy

# npm audit
make security-npm

# All in one
make security
```

### WAF Rules

Cloud Armor (GCP) / AWS WAF rules cover:
- SQL injection (SQLi-stable ruleset)
- XSS (xss-stable ruleset)
- Rate limiting (1000 req/min per IP)
- Bot detection

---

## 10. Rollback Procedures

### Helm Rollback (immediate)

```bash
# View history
helm history qe-ai -n quantum-ethical

# Rollback to previous version
helm rollback qe-ai 0 -n quantum-ethical --wait

# Rollback to specific revision
helm rollback qe-ai 3 -n quantum-ethical --wait
```

### kubectl Rollback

```bash
# Rollback API deployment
kubectl rollout undo deploy/qe-api -n quantum-ethical

# Rollback to specific revision
kubectl rollout undo deploy/qe-api --to-revision=5 -n quantum-ethical

# Check rollout history
kubectl rollout history deploy/qe-api -n quantum-ethical
```

### Database Rollback (Alembic)

```bash
# Downgrade one step
alembic downgrade -1

# Downgrade to specific revision
alembic downgrade abc123

# Show current revision
alembic current
```

### Terraform Rollback

```bash
# View state history in S3
aws s3 ls s3://qe-ai-terraform-state/aws/

# Restore previous state (from S3 versioning)
aws s3api get-object --bucket qe-ai-terraform-state \
  --key aws/terraform.tfstate \
  --version-id PREVIOUS_VERSION \
  terraform.tfstate.backup

# Apply previous state
terraform apply -target=resource.name
```

---

## 11. Troubleshooting

### Pod won't start

```bash
kubectl describe pod <pod-name> -n quantum-ethical
kubectl logs <pod-name> -n quantum-ethical --previous
kubectl get events -n quantum-ethical --sort-by='.lastTimestamp' | tail -20
```

### Redis cluster not forming

```bash
# Check pods are all running
kubectl get pods -n quantum-ethical -l app=redis-cluster

# Re-run cluster init
make redis-init

# Manual check
kubectl exec -it redis-cluster-0 -n quantum-ethical -- redis-cli cluster info
```

### Certificate not issuing

```bash
# Check ClusterIssuer
kubectl describe clusterissuer letsencrypt-prod

# Check certificate object
kubectl describe certificate qe-tls -n quantum-ethical

# Check ACME challenge
kubectl get challenges -n quantum-ethical

# Ensure DNS is pointing to ingress
dig quantum-ai-saas.com
```

### CI pipeline failing

```bash
# Run locally to debug
make lint         # Check lint errors
make test         # Check test failures
make security     # Check security issues

# Check specific test
make test-single TEST=test_name
```

### High memory usage

```bash
# Check per-pod memory
kubectl top pods -n quantum-ethical

# Check HPA is scaling
kubectl describe hpa qe-api-hpa -n quantum-ethical

# Force scale up
make k8s-scale REPLICAS=5
```

---

## 12. Cost Estimates

### AWS (Production, 3 AZs)

| Resource | Spec | Monthly Cost |
|----------|------|-------------|
| EKS Control Plane | - | $72 |
| EKS Node Group (API) | 3× m7g.large (Graviton3) | $180 |
| EKS Node Group (Worker) | 2× c7g.xlarge Spot | $60 |
| Aurora PostgreSQL | Serverless v2, max 8 ACU | $120 |
| ElastiCache Redis | 3 shards × r7g.large | $320 |
| ALB | 1 ALB + data | $25 |
| CloudFront + S3 | CDN + frontend | $20 |
| NAT Gateway | 3 AZs | $100 |
| Data transfer | ~100GB | $9 |
| **Total** | | **~$906/month** |

### AWS (Staging)

| Resource | Spec | Monthly Cost |
|----------|------|-------------|
| EKS + 1 Node Group | t4g.medium × 2 | $90 |
| Aurora PostgreSQL | Serverless v2, min 0.5 ACU | $20 |
| ElastiCache Redis | 1 shard t4g.micro | $15 |
| Other | NAT, ALB | $30 |
| **Total** | | **~$155/month** |

### GCP (Production)

~$750/month (Cloud Run: $200, Cloud SQL: $200, Memorystore: $200, other: $150)

### Cost Optimisations Applied

- ARM/Graviton3 instances (40% cheaper than x86)
- Spot instances for Celery workers (70% cheaper)
- Aurora Serverless (scales to 0 on staging)
- CloudFront CDN reduces backend load
- Redis Cluster mode avoids single large instance

---

*Questions? cateryatech@proton.me · github.com/cateryatech*
