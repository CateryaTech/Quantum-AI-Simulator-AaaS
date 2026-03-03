"""
Quantum-Ethical AI AaaS - Main FastAPI Application
CATERYA Tech | Author: Ary HH | aryhharyanto@proton.me
"""

import os
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from prometheus_client import Counter, Histogram, generate_latest
from fastapi.responses import PlainTextResponse
import logging

from backend.api.routes import simulate, audit, certify, auth, billing, health, export, pipeline
from backend.core.config import settings
from backend.core.database import init_db
from backend.core.redis_client import init_redis

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter("http_requests_total", "Total HTTP Requests", ["method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP Request Latency", ["endpoint"])

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    logger.info("Starting Quantum-Ethical AI AaaS...")
    await init_db()
    await init_redis()
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Quantum-Ethical AI AaaS",
    description="""
    ## Quantum-Ethical AI Platform by CATERYA Tech
    
    Simulate quantum AI models and audit them for ethics, bias, and compliance.
    
    ### Features
    - 🔬 Quantum Circuit Simulations (QuTiP + QAOA)
    - ⚖️ Ethical AI Auditing (Bias, Fairness, Privacy)
    - 🔗 Blockchain Certificates (Ethereum NFTs)
    - 🤖 Multi-Agent Autonomous Workflows
    - 🔐 EU AI Act & GDPR Compliance
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Security middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    REQUEST_COUNT.labels(request.method, request.url.path, response.status_code).inc()
    REQUEST_LATENCY.labels(request.url.path).observe(duration)
    return response


# Register routers
app.include_router(health.router, prefix="/health", tags=["Health"])
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(simulate.router, prefix="/api/v1/simulate", tags=["Quantum Simulation"])
app.include_router(audit.router, prefix="/api/v1/audit", tags=["Ethical Audit"])
app.include_router(certify.router, prefix="/api/v1/certify", tags=["Blockchain Certificate"])
app.include_router(billing.router, prefix="/api/v1/billing", tags=["Billing"])
app.include_router(export.router, prefix="/api/v1/export", tags=["Export Reports"])
app.include_router(pipeline.router, prefix="/api/v1/pipeline", tags=["Multi-Agent Pipeline"])


@app.get("/metrics", response_class=PlainTextResponse)
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
