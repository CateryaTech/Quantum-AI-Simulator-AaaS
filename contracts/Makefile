################################################################################
# Makefile — Quantum-Ethical AI AaaS
#
# Usage:
#   make help            # Show all commands
#   make setup           # First-time local dev setup
#   make up              # docker-compose up
#   make test            # Run all tests
#   make lint            # Lint Python + JS
#   make deploy-staging  # Deploy to staging
#   make deploy-prod     # Deploy to production (requires approval)
#   make tf-plan-aws     # Terraform plan (AWS)
#   make tf-apply-aws    # Terraform apply (AWS)
#   make ssl-setup       # Obtain SSL certificate
#
# Author : Ary HH <cateryatech@proton.me>
################################################################################

SHELL          := /bin/bash
.DEFAULT_GOAL  := help
.PHONY         := help setup up down logs test lint format security build \
                  push deploy-staging deploy-prod tf-init tf-plan-aws tf-plan-gcp \
                  tf-apply-aws tf-apply-gcp ssl-setup k8s-apply k8s-status \
                  migrate seed redis-init clean

# ─── Variables ────────────────────────────────────────────────────────────────
PYTHON         := python3
PIP            := $(PYTHON) -m pip
PYTEST         := $(PYTHON) -m pytest
BLACK          := $(PYTHON) -m black
FLAKE8         := $(PYTHON) -m flake8
ISORT          := $(PYTHON) -m isort
BANDIT         := $(PYTHON) -m bandit

REGISTRY       := ghcr.io/cateryatech/quantum-ethical-ai
IMAGE_TAG      ?= $(shell git rev-parse --short HEAD 2>/dev/null || echo "latest")
CLUSTER_NAME   ?= qe-ai
AWS_REGION     ?= us-east-1
NAMESPACE      := quantum-ethical
DOMAIN         ?= quantum-ai-saas.com
EMAIL          ?= cateryatech@proton.me
ENV            ?= staging

# ─── Colours ──────────────────────────────────────────────────────────────────
BLUE  := \033[0;34m
GREEN := \033[0;32m
AMBER := \033[1;33m
RED   := \033[0;31m
NC    := \033[0m

log  = @echo -e "$(BLUE)[make]$(NC) $(1)"
ok   = @echo -e "$(GREEN)[ok]$(NC) $(1)"
warn = @echo -e "$(AMBER)[warn]$(NC) $(1)"

# ═══════════════════════════════════════════════════════════════════════════════
#  Help
# ═══════════════════════════════════════════════════════════════════════════════
help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  $(BLUE)%-25s$(NC) %s\n", $$1, $$2}' | sort
	@echo ""
	@echo "  Variables:"
	@echo "    ENV=$(ENV)   IMAGE_TAG=$(IMAGE_TAG)   DOMAIN=$(DOMAIN)"

# ═══════════════════════════════════════════════════════════════════════════════
#  Local Development
# ═══════════════════════════════════════════════════════════════════════════════
setup: ## First-time local development setup
	$(call log, Installing Python dependencies...)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	$(PIP) install pytest pytest-asyncio pytest-cov pytest-xdist httpx fakeredis
	$(PIP) install black flake8 isort bandit safety mypy
	$(call log, Installing Node dependencies...)
	cd frontend && npm install
	$(call log, Copying .env.example → .env ...)
	@[[ -f .env ]] || cp .env.example .env
	$(call ok, Setup complete! Edit .env then run: make up)

up: ## Start all services with docker-compose
	docker-compose up -d
	$(call ok, Services started. API: http://localhost:8000 | Frontend: http://localhost:3000)

up-build: ## Rebuild images and start services
	docker-compose up -d --build

down: ## Stop all services
	docker-compose down

down-v: ## Stop all services and remove volumes
	docker-compose down -v

logs: ## Tail logs (use SVC=api to filter)
	docker-compose logs -f $(SVC)

ps: ## Show service status
	docker-compose ps

shell-api: ## Open shell in API container
	docker-compose exec api bash

shell-db: ## Open psql shell
	docker-compose exec db psql -U postgres quantum_ethical_ai

redis-cli: ## Open Redis CLI
	docker-compose exec redis redis-cli

# ═══════════════════════════════════════════════════════════════════════════════
#  Database
# ═══════════════════════════════════════════════════════════════════════════════
migrate: ## Run database migrations
	$(call log, Running Alembic migrations...)
	alembic upgrade head
	$(call ok, Migrations complete)

migrate-create: ## Create new migration (MSG=description)
	alembic revision --autogenerate -m "$(MSG)"

seed: ## Seed development data
	$(PYTHON) scripts/seed_dev.py

# ═══════════════════════════════════════════════════════════════════════════════
#  Tests
# ═══════════════════════════════════════════════════════════════════════════════
test: ## Run all tests with coverage
	$(call log, Running test suite...)
	$(PYTEST) tests/ \
	  --cov=backend \
	  --cov-report=term-missing \
	  --cov-fail-under=70 \
	  -n auto \
	  --timeout=60 \
	  -v

test-fast: ## Run tests (skip slow)
	$(PYTEST) tests/ -m "not slow" -n auto -v --timeout=30

test-deployment: ## Run deployment infrastructure tests only
	$(PYTEST) tests/test_deployment.py -v

test-single: ## Run single test (TEST=test_name)
	$(PYTEST) tests/ -k "$(TEST)" -v -s

test-watch: ## Run tests in watch mode (requires pytest-watch)
	ptw -- tests/ -v

coverage-html: ## Generate HTML coverage report
	$(PYTEST) tests/ --cov=backend --cov-report=html:coverage-html -q
	@echo "Coverage report: coverage-html/index.html"

# ═══════════════════════════════════════════════════════════════════════════════
#  Lint & Format
# ═══════════════════════════════════════════════════════════════════════════════
lint: lint-python lint-js ## Run all linters

lint-python: ## Lint Python code
	$(call log, Flake8...)
	$(FLAKE8) backend/ tests/ utils/ --max-line-length=100 --extend-ignore=E203,W503
	$(call log, isort...)
	$(ISORT) --check-only --diff backend/ tests/
	$(call ok, Python lint passed)

lint-js: ## Lint JavaScript/React
	cd frontend && npm run lint

format: format-python format-js ## Auto-format all code

format-python: ## Auto-format Python (Black + isort)
	$(call log, Formatting Python...)
	$(BLACK) backend/ tests/ utils/
	$(ISORT) backend/ tests/
	$(call ok, Python formatted)

format-js: ## Auto-format JavaScript
	cd frontend && npm run format

typecheck: ## Run mypy type checking
	mypy backend/ --ignore-missing-imports --python-version=3.11

# ═══════════════════════════════════════════════════════════════════════════════
#  Security
# ═══════════════════════════════════════════════════════════════════════════════
security: security-bandit security-safety ## Run all security scans

security-bandit: ## SAST scan with Bandit
	$(call log, Running Bandit SAST scan...)
	$(BANDIT) -r backend/ \
	  --severity-level medium \
	  --confidence-level medium \
	  --exclude backend/__pycache__

security-safety: ## Check Python deps for CVEs
	$(call log, Checking dependencies for CVEs...)
	safety check --full-report

security-trivy: ## Container vulnerability scan (requires Docker)
	$(call log, Scanning container with Trivy...)
	trivy image $(REGISTRY):$(IMAGE_TAG) --severity CRITICAL,HIGH

security-npm: ## Audit npm packages
	cd frontend && npm audit --audit-level=high

# ═══════════════════════════════════════════════════════════════════════════════
#  Docker Build & Push
# ═══════════════════════════════════════════════════════════════════════════════
build: build-api build-worker build-frontend ## Build all Docker images

build-api: ## Build API Docker image
	$(call log, Building API image...)
	docker build -t $(REGISTRY):$(IMAGE_TAG) -t $(REGISTRY):latest \
	  -f infrastructure/docker/Dockerfile.api \
	  --build-arg GIT_COMMIT=$(IMAGE_TAG) .
	$(call ok, API image built: $(REGISTRY):$(IMAGE_TAG))

build-worker: ## Build worker Docker image
	docker build -t $(REGISTRY)-worker:$(IMAGE_TAG) \
	  -f infrastructure/docker/Dockerfile.worker .

build-frontend: ## Build frontend Docker image
	docker build -t $(REGISTRY)-frontend:$(IMAGE_TAG) \
	  ./frontend

push: ## Push all images to registry
	docker push $(REGISTRY):$(IMAGE_TAG)
	docker push $(REGISTRY):latest
	docker push $(REGISTRY)-worker:$(IMAGE_TAG)
	docker push $(REGISTRY)-frontend:$(IMAGE_TAG)

# ═══════════════════════════════════════════════════════════════════════════════
#  Kubernetes
# ═══════════════════════════════════════════════════════════════════════════════
kubeconfig-aws: ## Get EKS kubeconfig
	aws eks update-kubeconfig --region $(AWS_REGION) --name $(CLUSTER_NAME)-$(ENV)

k8s-apply: ## Apply k8s manifests to cluster
	$(call log, Applying k8s manifests...)
	kubectl apply -f k8s/base/full-stack.yaml
	$(call ok, Manifests applied)

k8s-status: ## Show pod/service status in namespace
	kubectl get pods,services,ingress,hpa -n $(NAMESPACE)

k8s-logs: ## Show logs for a pod (POD=pod-name)
	kubectl logs -f $(POD) -n $(NAMESPACE)

k8s-restart: ## Rolling restart of API deployment
	kubectl rollout restart deploy/qe-api -n $(NAMESPACE)

k8s-scale: ## Scale API replicas (REPLICAS=5)
	kubectl scale deploy/qe-api --replicas=$(REPLICAS) -n $(NAMESPACE)

k8s-rollback: ## Rollback to previous deployment
	kubectl rollout undo deploy/qe-api -n $(NAMESPACE)

k8s-events: ## Show recent events
	kubectl get events -n $(NAMESPACE) --sort-by='.lastTimestamp' | tail -30

k8s-exec: ## Exec into API pod
	kubectl exec -it -n $(NAMESPACE) deploy/qe-api -- bash

redis-init: ## Initialise Redis cluster (run once after StatefulSet starts)
	$(call log, Initialising Redis cluster...)
	REDIS_NODES=$$(kubectl get pods -n $(NAMESPACE) -l app=redis-cluster \
	  -o jsonpath='{range.items[*]}{.status.podIP}:6379 {end}')
	kubectl exec -it -n $(NAMESPACE) redis-cluster-0 -- \
	  redis-cli --cluster create $$REDIS_NODES \
	  --cluster-replicas 1 --cluster-yes
	$(call ok, Redis cluster initialised)

# ═══════════════════════════════════════════════════════════════════════════════
#  Terraform
# ═══════════════════════════════════════════════════════════════════════════════
tf-init: ## Init Terraform for all providers
	for provider in aws gcp azure; do \
	  echo "--- Init $$provider ---"; \
	  terraform -chdir=infrastructure/terraform/$$provider init; \
	done

tf-plan-aws: ## Terraform plan (AWS)
	terraform -chdir=infrastructure/terraform/aws plan \
	  -var="environment=$(ENV)" \
	  -var="redis_auth_token=$(REDIS_AUTH_TOKEN)"

tf-apply-aws: ## Terraform apply (AWS) — requires confirmation
	terraform -chdir=infrastructure/terraform/aws apply \
	  -var="environment=$(ENV)" \
	  -var="redis_auth_token=$(REDIS_AUTH_TOKEN)"

tf-plan-gcp: ## Terraform plan (GCP)
	terraform -chdir=infrastructure/terraform/gcp plan \
	  -var="project_id=$(GCP_PROJECT_ID)" \
	  -var="environment=$(ENV)" \
	  -var="db_password=$(DB_PASSWORD)"

tf-apply-gcp: ## Terraform apply (GCP)
	terraform -chdir=infrastructure/terraform/gcp apply \
	  -var="project_id=$(GCP_PROJECT_ID)" \
	  -var="environment=$(ENV)" \
	  -var="db_password=$(DB_PASSWORD)"

tf-destroy: ## Terraform destroy (DANGEROUS — asks confirmation)
	@read -p "Destroy $(ENV) infrastructure? [yes/NO] " confirm && \
	[[ "$$confirm" == "yes" ]] || exit 1
	terraform -chdir=infrastructure/terraform/aws destroy \
	  -var="environment=$(ENV)"

# ═══════════════════════════════════════════════════════════════════════════════
#  SSL & Domain
# ═══════════════════════════════════════════════════════════════════════════════
ssl-setup: ## Obtain Let's Encrypt SSL certificate
	$(call log, Setting up SSL for $(DOMAIN)...)
	chmod +x infrastructure/certbot/ssl-setup.sh
	infrastructure/certbot/ssl-setup.sh \
	  --domain $(DOMAIN) \
	  --email $(EMAIL)

ssl-staging: ## Obtain Let's Encrypt STAGING certificate (for testing)
	infrastructure/certbot/ssl-setup.sh \
	  --domain $(DOMAIN) \
	  --email $(EMAIL) \
	  --staging

ssl-renew: ## Manual certificate renewal
	certbot renew --dry-run

# ═══════════════════════════════════════════════════════════════════════════════
#  Deploy
# ═══════════════════════════════════════════════════════════════════════════════
deploy-staging: lint test build push ## Full staging deploy (lint→test→build→push→deploy)
	$(call log, Deploying to staging...)
	@[[ -n "$(HELM_AVAILABLE)" ]] && \
	  helm upgrade --install qe-ai ./infrastructure/helm/qe-ai \
	    --namespace $(NAMESPACE) \
	    --set image.api.tag=$(IMAGE_TAG) \
	    --set environment=staging \
	    --values ./infrastructure/helm/values-staging.yaml \
	    --wait --atomic || \
	  kubectl set image deployment/qe-api api=$(REGISTRY):$(IMAGE_TAG) -n $(NAMESPACE)
	$(call ok, Staging deploy complete)

deploy-prod: ## Deploy to production (requires manual approval)
	$(call warn, This will deploy $(IMAGE_TAG) to PRODUCTION)
	@read -p "Deploy to production? [yes/NO] " confirm && \
	  [[ "$$confirm" == "yes" ]] || exit 1
	@gh workflow run deploy-prod.yml \
	  -f image_tag=$(IMAGE_TAG) \
	  || echo "gh CLI not available — trigger manually in GitHub Actions"

# ═══════════════════════════════════════════════════════════════════════════════
#  Monitoring
# ═══════════════════════════════════════════════════════════════════════════════
monitoring: ## Open Grafana dashboard
	@echo "Grafana: http://localhost:3001 (admin/admin123)"
	@echo "Prometheus: http://localhost:9090"
	@echo "Flower: http://localhost:5555"

port-forward: ## Port forward Grafana and Prometheus from k8s
	kubectl port-forward svc/grafana 3001:3000 -n monitoring &
	kubectl port-forward svc/prometheus 9090:9090 -n monitoring &
	$(call ok, Grafana: http://localhost:3001 | Prometheus: http://localhost:9090)

# ═══════════════════════════════════════════════════════════════════════════════
#  Utilities
# ═══════════════════════════════════════════════════════════════════════════════
clean: ## Remove build artifacts and cache
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf coverage-html/ .coverage coverage.xml dist/ build/
	cd frontend && rm -rf build/ node_modules/.cache 2>/dev/null || true
	$(call ok, Cleaned)

env-check: ## Validate .env file
	$(PYTHON) -c "
import os; from pathlib import Path
example = Path('.env.example').read_text()
env     = Path('.env').read_text() if Path('.env').exists() else ''
for line in example.splitlines():
    if '=' in line and not line.startswith('#'):
        key = line.split('=')[0].strip()
        if key and key not in env:
            print(f'MISSING: {key}')
print('env-check complete')
"

versions: ## Show tool versions
	@echo "Python: $$(python3 --version)"
	@echo "Node:   $$(node --version)"
	@echo "Docker: $$(docker --version 2>/dev/null || echo 'not installed')"
	@echo "kubectl:$$(kubectl version --client --short 2>/dev/null || echo 'not installed')"
	@echo "helm:   $$(helm version --short 2>/dev/null || echo 'not installed')"
	@echo "tf:     $$(terraform --version 2>/dev/null | head -1 || echo 'not installed')"
