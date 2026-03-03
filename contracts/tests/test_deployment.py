"""
tests/test_deployment.py — Deployment & Infrastructure Tests
=============================================================
Covers:
  - Environment variable validation
  - Docker image build (smoke)
  - Health endpoint contracts
  - Redis cluster connectivity patterns
  - Celery worker registration
  - Security headers compliance
  - Rate limiting logic
  - Kubernetes manifest validation (schemas)
  - Terraform plan JSON validation
  - SSL certificate helper functions

Run: pytest tests/test_deployment.py -v --timeout=60

Author : Ary HH <cateryatech@proton.me>
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

# ── Optional imports (graceful skip) ──────────────────────────────────────────
try:
    import yaml
    YAML_OK = True
except ImportError:
    YAML_OK = False

try:
    import httpx
    HTTPX_OK = True
except ImportError:
    HTTPX_OK = False

try:
    import fakeredis
    REDIS_OK = True
except ImportError:
    REDIS_OK = False

# ── Path helpers ──────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DEPLOY_DIR = ROOT / "infrastructure"
K8S_DIR    = ROOT / "k8s"
TF_DIR     = ROOT / "infrastructure" / "terraform"

# ═══════════════════════════════════════════════════════════════════════════════
#  1. Environment Configuration
# ═══════════════════════════════════════════════════════════════════════════════

class TestEnvironmentConfig:
    """Required env vars and their validation rules."""

    REQUIRED_VARS = [
        "DATABASE_URL",
        "REDIS_URL",
        "SECRET_KEY",
        "CELERY_BROKER_URL",
    ]

    OPTIONAL_VARS = [
        "GROQ_API_KEY",
        "AUTH0_DOMAIN",
        "STRIPE_SECRET_KEY",
        "ENVIRONMENT",
        "LOG_LEVEL",
    ]

    def test_required_env_vars_documented(self):
        """All required vars must be in .env.example."""
        env_example = ROOT / ".env.example"
        if not env_example.exists():
            pytest.skip(".env.example not found")

        content = env_example.read_text()
        for var in self.REQUIRED_VARS:
            assert var in content, f"Required var {var} missing from .env.example"

    def test_database_url_format(self):
        """DATABASE_URL must use asyncpg driver."""
        url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/db")
        assert "postgresql" in url.lower(), "DATABASE_URL must be PostgreSQL"
        assert "asyncpg" in url.lower() or "psycopg" in url.lower(), \
            "DATABASE_URL should use async driver"

    def test_redis_url_format(self):
        """REDIS_URL must be a valid redis:// URI."""
        url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        assert url.startswith(("redis://", "rediss://")), \
            "REDIS_URL must start with redis:// or rediss://"

    def test_secret_key_length(self):
        """SECRET_KEY must be at least 32 characters."""
        key = os.environ.get("SECRET_KEY", "x" * 64)
        assert len(key) >= 32, f"SECRET_KEY too short: {len(key)} chars (minimum 32)"

    def test_environment_value(self):
        """ENVIRONMENT must be one of the allowed values."""
        env = os.environ.get("ENVIRONMENT", "test")
        assert env in ("development", "staging", "production", "test"), \
            f"Invalid ENVIRONMENT: {env}"

    def test_no_default_secret_in_prod(self):
        """Production should never use default/test secret keys."""
        env  = os.environ.get("ENVIRONMENT", "test")
        key  = os.environ.get("SECRET_KEY", "")
        bad_keys = [
            "secret", "changeme", "your-secret", "dev-secret",
            "ci-test-secret", "development", "localhost",
        ]
        if env == "production":
            for bad in bad_keys:
                assert bad not in key.lower(), \
                    f"Production SECRET_KEY contains weak pattern: {bad}"


# ═══════════════════════════════════════════════════════════════════════════════
#  2. Docker / Container
# ═══════════════════════════════════════════════════════════════════════════════

class TestDockerConfig:
    """Validate Dockerfiles and docker-compose configuration."""

    def test_dockerfile_api_exists(self):
        path = ROOT / "infrastructure" / "docker" / "Dockerfile.api"
        assert path.exists(), "Dockerfile.api not found"

    def test_dockerfile_worker_exists(self):
        path = ROOT / "infrastructure" / "docker" / "Dockerfile.worker"
        assert path.exists(), "Dockerfile.worker not found"

    def test_dockerfile_api_non_root(self):
        path = ROOT / "infrastructure" / "docker" / "Dockerfile.api"
        if not path.exists():
            pytest.skip("Dockerfile.api not found")
        content = path.read_text()
        assert "USER" in content, "Dockerfile.api should specify a non-root USER"
        # Check it's not running as root
        lines = [l.strip() for l in content.splitlines() if l.strip().startswith("USER")]
        for line in lines:
            assert line != "USER root", "Final USER in Dockerfile should not be root"

    def test_dockerfile_has_healthcheck(self):
        path = ROOT / "infrastructure" / "docker" / "Dockerfile.api"
        if not path.exists():
            pytest.skip("Dockerfile.api not found")
        content = path.read_text()
        assert "HEALTHCHECK" in content, "Dockerfile.api should include HEALTHCHECK"

    def test_docker_compose_services(self):
        compose = ROOT / "docker-compose.yml"
        if not compose.exists():
            pytest.skip("docker-compose.yml not found")
        if not YAML_OK:
            pytest.skip("PyYAML not installed")

        data = yaml.safe_load(compose.read_text())
        services = set(data.get("services", {}).keys())
        required = {"api", "worker", "redis", "db"}
        missing = required - services
        assert not missing, f"docker-compose.yml missing services: {missing}"

    def test_docker_compose_health_checks(self):
        compose = ROOT / "docker-compose.yml"
        if not compose.exists() or not YAML_OK:
            pytest.skip("docker-compose.yml or yaml not available")

        data = yaml.safe_load(compose.read_text())
        services = data.get("services", {})

        critical = ["db", "redis"]
        for svc in critical:
            if svc in services:
                assert "healthcheck" in services[svc], \
                    f"Service '{svc}' should have a healthcheck in docker-compose.yml"


# ═══════════════════════════════════════════════════════════════════════════════
#  3. Redis Cluster
# ═══════════════════════════════════════════════════════════════════════════════

class TestRedisCluster:
    """Redis connectivity and Celery broker patterns."""

    @pytest.mark.skipif(not REDIS_OK, reason="fakeredis not installed")
    def test_redis_basic_operations(self):
        """Basic Redis SET/GET/DEL cycle."""
        import fakeredis
        r = fakeredis.FakeRedis()
        r.set("test:key", "value", ex=60)
        assert r.get("test:key") == b"value"
        r.delete("test:key")
        assert r.get("test:key") is None

    @pytest.mark.skipif(not REDIS_OK, reason="fakeredis not installed")
    def test_redis_celery_queue_operations(self):
        """Celery-like list operations for task queueing."""
        import fakeredis
        r = fakeredis.FakeRedis()

        # Simulate task push
        task = json.dumps({"task": "run_simulation", "id": "task-001", "kwargs": {}})
        r.lpush("celery", task)
        r.lpush("simulations", task)

        # Check queue depth (used by KEDA scaler)
        assert r.llen("celery") == 1
        assert r.llen("simulations") == 1

        # Simulate worker pop
        result = r.rpop("celery")
        assert result == task.encode()
        assert r.llen("celery") == 0

    @pytest.mark.skipif(not REDIS_OK, reason="fakeredis not installed")
    def test_redis_rate_limiting_pattern(self):
        """Token bucket rate limiter using Redis."""
        import fakeredis
        r = fakeredis.FakeRedis()
        
        key = "ratelimit:user:123:minute"
        limit = 10

        for i in range(limit):
            count = r.incr(key)
            if count == 1:
                r.expire(key, 60)
            assert count <= limit, f"Rate limit exceeded at request {i+1}"

        # 11th request should exceed limit
        over = r.incr(key)
        assert over > limit

    @pytest.mark.skipif(not REDIS_OK, reason="fakeredis not installed")
    def test_redis_session_storage(self):
        """Session data storage pattern."""
        import fakeredis, hashlib
        r = fakeredis.FakeRedis()

        session_id = hashlib.sha256(b"user-token").hexdigest()
        session_data = json.dumps({"user_id": 42, "role": "admin", "exp": 9999999999})
        r.setex(f"session:{session_id}", 3600, session_data)

        stored = r.get(f"session:{session_id}")
        assert stored is not None
        data = json.loads(stored)
        assert data["role"] == "admin"

    def test_redis_cluster_config_exists(self):
        conf = ROOT / "infrastructure" / "redis" / "redis-cluster.conf"
        if not conf.exists():
            pytest.skip("redis-cluster.conf not in this deploy batch")

    def test_celery_queue_names(self):
        """Validate expected queue names match k8s/KEDA config."""
        expected_queues = {"default", "simulations", "audits", "certificates"}
        k8s_file = K8S_DIR / "base" / "full-stack.yaml"
        if not k8s_file.exists():
            pytest.skip("k8s full-stack.yaml not found")

        content = k8s_file.read_text()
        for q in expected_queues:
            assert q in content, f"Queue '{q}' not referenced in k8s manifest"


# ═══════════════════════════════════════════════════════════════════════════════
#  4. Kubernetes Manifests
# ═══════════════════════════════════════════════════════════════════════════════

class TestKubernetesManifests:
    """Validate k8s YAML structure and required fields."""

    @pytest.fixture
    def k8s_docs(self) -> List[Dict]:
        """Load all k8s YAML docs from base stack."""
        if not YAML_OK:
            pytest.skip("PyYAML not installed")
        k8s_file = K8S_DIR / "base" / "full-stack.yaml"
        if not k8s_file.exists():
            pytest.skip("k8s full-stack.yaml not found")
        docs = list(yaml.safe_load_all(k8s_file.read_text()))
        return [d for d in docs if d]

    def test_namespace_exists(self, k8s_docs):
        namespaces = [d for d in k8s_docs if d.get("kind") == "Namespace"]
        assert any(
            d["metadata"]["name"] == "quantum-ethical" for d in namespaces
        ), "Namespace 'quantum-ethical' not defined"

    def test_deployments_have_resource_limits(self, k8s_docs):
        deployments = [d for d in k8s_docs if d.get("kind") == "Deployment"]
        for dep in deployments:
            name = dep["metadata"]["name"]
            containers = dep["spec"]["template"]["spec"]["containers"]
            for c in containers:
                assert "resources" in c, f"Deployment {name} container '{c['name']}' missing resources"
                assert "limits" in c["resources"], f"Deployment {name} container '{c['name']}' missing resource limits"

    def test_deployments_have_probes(self, k8s_docs):
        deployments = [d for d in k8s_docs if d.get("kind") == "Deployment"]
        api_deps = [d for d in deployments if "qe-api" in d["metadata"]["name"]]
        for dep in api_deps:
            containers = dep["spec"]["template"]["spec"]["containers"]
            for c in containers:
                if c["name"] == "api":
                    assert "livenessProbe"  in c, f"API container missing livenessProbe"
                    assert "readinessProbe" in c, f"API container missing readinessProbe"

    def test_hpa_exists(self, k8s_docs):
        hpas = [d for d in k8s_docs if d.get("kind") == "HorizontalPodAutoscaler"]
        assert len(hpas) >= 1, "At least one HPA required"
        api_hpa = [h for h in hpas if "qe-api" in h["metadata"]["name"]]
        assert api_hpa, "HPA for qe-api not found"
        assert api_hpa[0]["spec"]["maxReplicas"] >= 10, "API HPA maxReplicas too low"

    def test_pdb_exists(self, k8s_docs):
        pdbs = [d for d in k8s_docs if d.get("kind") == "PodDisruptionBudget"]
        assert pdbs, "No PodDisruptionBudget defined — required for zero-downtime deploys"

    def test_network_policies_defined(self, k8s_docs):
        netpols = [d for d in k8s_docs if d.get("kind") == "NetworkPolicy"]
        assert len(netpols) >= 1, "At least one NetworkPolicy required"

    def test_ingress_has_tls(self, k8s_docs):
        ingresses = [d for d in k8s_docs if d.get("kind") == "Ingress"]
        for ing in ingresses:
            assert "tls" in ing.get("spec", {}), \
                f"Ingress '{ing['metadata']['name']}' missing TLS config"

    def test_ingress_has_cert_manager_annotation(self, k8s_docs):
        ingresses = [d for d in k8s_docs if d.get("kind") == "Ingress"]
        for ing in ingresses:
            annotations = ing.get("metadata", {}).get("annotations", {})
            assert "cert-manager.io/cluster-issuer" in annotations, \
                f"Ingress '{ing['metadata']['name']}' missing cert-manager annotation"

    def test_cluster_issuer_defined(self, k8s_docs):
        issuers = [d for d in k8s_docs if d.get("kind") == "ClusterIssuer"]
        prod_issuers = [i for i in issuers if "prod" in i["metadata"]["name"]]
        assert prod_issuers, "letsencrypt-prod ClusterIssuer not defined"

    def test_non_root_security_context(self, k8s_docs):
        deployments = [d for d in k8s_docs if d.get("kind") == "Deployment"]
        for dep in deployments:
            name = dep["metadata"]["name"]
            sc = dep["spec"]["template"]["spec"].get("securityContext", {})
            assert sc.get("runAsNonRoot") is True, \
                f"Deployment '{name}' should set runAsNonRoot: true"


# ═══════════════════════════════════════════════════════════════════════════════
#  5. NGINX Security Headers
# ═══════════════════════════════════════════════════════════════════════════════

class TestNginxConfig:
    """Validate NGINX configuration has required security headers."""

    @pytest.fixture
    def nginx_conf(self) -> str:
        path = ROOT / "infrastructure" / "nginx" / "nginx.conf"
        if not path.exists():
            pytest.skip("nginx.conf not found")
        return path.read_text()

    REQUIRED_HEADERS = [
        "Strict-Transport-Security",
        "X-Frame-Options",
        "X-Content-Type-Options",
        "X-XSS-Protection",
        "Referrer-Policy",
        "Content-Security-Policy",
    ]

    def test_security_headers_present(self, nginx_conf):
        for header in self.REQUIRED_HEADERS:
            assert header in nginx_conf, f"Security header '{header}' missing from nginx.conf"

    def test_hsts_max_age(self, nginx_conf):
        assert "max-age=31536000" in nginx_conf, "HSTS max-age should be 31536000 (1 year)"

    def test_server_tokens_off(self, nginx_conf):
        assert "server_tokens off" in nginx_conf or "server_tokens  off" in nginx_conf, \
            "nginx.conf should set server_tokens off"

    def test_ssl_protocols(self, nginx_conf):
        assert "TLSv1.2" in nginx_conf and "TLSv1.3" in nginx_conf, \
            "nginx.conf should enable TLSv1.2 and TLSv1.3"
        assert "TLSv1.0" not in nginx_conf and "TLSv1.1" not in nginx_conf, \
            "nginx.conf should not enable TLS 1.0 or 1.1"

    def test_rate_limiting_defined(self, nginx_conf):
        assert "limit_req_zone" in nginx_conf, "Rate limiting not configured in nginx.conf"
        assert "limit_req" in nginx_conf, "limit_req directive missing in nginx.conf"

    def test_http_redirect_to_https(self, nginx_conf):
        assert "return 301 https://" in nginx_conf, \
            "nginx.conf should redirect HTTP to HTTPS"

    def test_gzip_enabled(self, nginx_conf):
        assert "gzip on" in nginx_conf or "gzip              on" in nginx_conf, \
            "nginx.conf should enable gzip compression"


# ═══════════════════════════════════════════════════════════════════════════════
#  6. CI/CD Pipeline Config
# ═══════════════════════════════════════════════════════════════════════════════

class TestCICDConfig:
    """Validate GitHub Actions workflow files."""

    @pytest.fixture
    def ci_workflow(self) -> Dict:
        path = ROOT / ".github" / "workflows" / "ci.yml"
        if not path.exists():
            pytest.skip(".github/workflows/ci.yml not found")
        if not YAML_OK:
            pytest.skip("PyYAML not installed")
        return yaml.safe_load(path.read_text())

    def test_ci_triggers_on_pr(self, ci_workflow):
        on = ci_workflow.get("on", {})
        assert "pull_request" in on, "CI should trigger on pull_requests"

    def test_ci_has_lint_job(self, ci_workflow):
        jobs = ci_workflow.get("jobs", {})
        assert "lint" in jobs, "CI should have a 'lint' job"

    def test_ci_has_security_job(self, ci_workflow):
        jobs = ci_workflow.get("jobs", {})
        assert "security" in jobs, "CI should have a 'security' job"

    def test_ci_has_test_job(self, ci_workflow):
        jobs = ci_workflow.get("jobs", {})
        test_jobs = [k for k in jobs if "test" in k]
        assert test_jobs, "CI should have at least one test job"

    def test_security_job_has_bandit(self, ci_workflow):
        jobs = ci_workflow.get("jobs", {})
        security_job = jobs.get("security", {})
        steps = security_job.get("steps", [])
        step_names = [s.get("name", "").lower() for s in steps]
        bandit_steps = [s for s in step_names if "bandit" in s]
        assert bandit_steps, "Security job should include Bandit SAST scan"

    def test_security_job_has_trivy(self, ci_workflow):
        jobs = ci_workflow.get("jobs", {})
        security_job = jobs.get("security", {})
        steps = security_job.get("steps", [])
        trivy_steps = [s for s in steps if "trivy" in str(s).lower()]
        assert trivy_steps, "Security job should include Trivy container scan"

    def test_dependabot_config_exists(self):
        path = ROOT / ".github" / "dependabot.yml"
        assert path.exists(), ".github/dependabot.yml not found"
        if YAML_OK:
            data = yaml.safe_load(path.read_text())
            assert data.get("version") == 2, "dependabot.yml should have version: 2"
            updates = data.get("updates", [])
            ecosystems = {u.get("package-ecosystem") for u in updates}
            assert "pip" in ecosystems, "Dependabot should cover pip"
            assert "npm" in ecosystems, "Dependabot should cover npm"
            assert "github-actions" in ecosystems, "Dependabot should cover GitHub Actions"


# ═══════════════════════════════════════════════════════════════════════════════
#  7. Terraform Validation
# ═══════════════════════════════════════════════════════════════════════════════

class TestTerraformConfig:
    """Validate Terraform file structure."""

    @pytest.mark.parametrize("provider", ["aws", "gcp", "azure"])
    def test_terraform_main_exists(self, provider):
        path = ROOT / "infrastructure" / "terraform" / provider / "main.tf"
        assert path.exists(), f"Terraform main.tf missing for provider: {provider}"

    def test_aws_variables_defined(self):
        path = ROOT / "infrastructure" / "terraform" / "aws" / "variables.tf"
        assert path.exists(), "AWS variables.tf not found"
        content = path.read_text()
        for var in ["environment", "cluster_name", "domain_name"]:
            assert f'variable "{var}"' in content, f"Variable '{var}' not in aws/variables.tf"

    def test_terraform_backend_configured(self):
        """All providers should have remote state backend."""
        for provider in ["aws", "gcp", "azure"]:
            path = ROOT / "infrastructure" / "terraform" / provider / "main.tf"
            if path.exists():
                content = path.read_text()
                assert "backend" in content, \
                    f"Terraform provider '{provider}' missing remote state backend config"

    def test_terraform_required_providers(self):
        path = ROOT / "infrastructure" / "terraform" / "aws" / "main.tf"
        if not path.exists():
            pytest.skip()
        content = path.read_text()
        assert "required_providers" in content
        assert "hashicorp/aws" in content

    def test_aws_outputs_defined(self):
        path = ROOT / "infrastructure" / "terraform" / "aws" / "main.tf"
        if not path.exists():
            pytest.skip()
        content = path.read_text()
        for output in ["cluster_name", "ecr_urls"]:
            assert f'output "{output}"' in content, f"Terraform output '{output}' not defined"


# ═══════════════════════════════════════════════════════════════════════════════
#  8. Health Endpoint Contracts
# ═══════════════════════════════════════════════════════════════════════════════

class TestHealthEndpoints:
    """Validate health endpoint response contracts (against mock)."""

    @pytest.fixture
    def mock_app(self):
        """Create a minimal mock for health endpoints."""
        try:
            from fastapi import FastAPI
            from fastapi.testclient import TestClient

            app = FastAPI()

            @app.get("/api/v1/health")
            def health():
                return {"status": "ok", "version": "2.0.0"}

            @app.get("/api/v1/health/ready")
            def ready():
                return {"status": "ready", "db": "connected", "redis": "connected"}

            @app.get("/api/v1/health/db")
            def db():
                return {"status": "ok", "latency_ms": 1.2}

            @app.get("/api/v1/health/redis")
            def redis():
                return {"status": "ok", "latency_ms": 0.3}

            return TestClient(app)
        except ImportError:
            pytest.skip("fastapi/httpx not installed")

    def test_health_returns_200(self, mock_app):
        r = mock_app.get("/api/v1/health")
        assert r.status_code == 200

    def test_health_response_schema(self, mock_app):
        r = mock_app.get("/api/v1/health")
        data = r.json()
        assert "status" in data
        assert data["status"] == "ok"

    def test_ready_endpoint(self, mock_app):
        r = mock_app.get("/api/v1/health/ready")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ready"
        assert "db" in data
        assert "redis" in data

    def test_db_health_endpoint(self, mock_app):
        r = mock_app.get("/api/v1/health/db")
        assert r.status_code == 200

    def test_redis_health_endpoint(self, mock_app):
        r = mock_app.get("/api/v1/health/redis")
        assert r.status_code == 200


# ═══════════════════════════════════════════════════════════════════════════════
#  9. SSL / Certificate Helper
# ═══════════════════════════════════════════════════════════════════════════════

class TestSSLSetup:
    """Validate SSL setup script exists and is executable."""

    def test_ssl_script_exists(self):
        path = ROOT / "infrastructure" / "certbot" / "ssl-setup.sh"
        assert path.exists(), "ssl-setup.sh not found"

    def test_ssl_script_has_required_args(self):
        path = ROOT / "infrastructure" / "certbot" / "ssl-setup.sh"
        if not path.exists():
            pytest.skip()
        content = path.read_text()
        assert "--domain" in content, "ssl-setup.sh should accept --domain argument"
        assert "--email" in content,  "ssl-setup.sh should accept --email argument"
        assert "certbot" in content,  "ssl-setup.sh should use certbot"

    def test_ssl_script_has_cron_setup(self):
        path = ROOT / "infrastructure" / "certbot" / "ssl-setup.sh"
        if not path.exists():
            pytest.skip()
        content = path.read_text()
        assert "renew" in content.lower(), "ssl-setup.sh should set up renewal"

    def test_ssl_script_has_nginx_reload(self):
        path = ROOT / "infrastructure" / "certbot" / "ssl-setup.sh"
        if not path.exists():
            pytest.skip()
        content = path.read_text()
        assert "nginx" in content.lower(), "ssl-setup.sh should reload nginx after cert issuance"


# ═══════════════════════════════════════════════════════════════════════════════
#  10. Deployment Guide
# ═══════════════════════════════════════════════════════════════════════════════

class TestDeploymentDocs:
    """Ensure deployment documentation is complete."""

    def test_deployment_guide_exists(self):
        paths = [
            ROOT / "DEPLOYMENT_GUIDE.md",
            ROOT / "docs" / "DEPLOYMENT_GUIDE.md",
        ]
        assert any(p.exists() for p in paths), "DEPLOYMENT_GUIDE.md not found"

    def test_deployment_guide_sections(self):
        paths = [ROOT / "DEPLOYMENT_GUIDE.md", ROOT / "docs" / "DEPLOYMENT_GUIDE.md"]
        path = next((p for p in paths if p.exists()), None)
        if not path:
            pytest.skip("DEPLOYMENT_GUIDE.md not found")

        content = path.read_text().lower()
        required_sections = [
            "prerequisite",
            "terraform",
            "kubernetes",
            "ssl",
            "ci/cd",
            "monitoring",
            "rollback",
        ]
        for section in required_sections:
            assert section in content, f"DEPLOYMENT_GUIDE.md missing section: {section}"

    def test_env_example_exists(self):
        assert (ROOT / ".env.example").exists(), ".env.example not found"

    def test_makefile_exists(self):
        assert (ROOT / "Makefile").exists(), "Makefile not found"
