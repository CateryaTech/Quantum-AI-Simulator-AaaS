# 🔬⚖️ Quantum-Ethical AI AaaS

**Production-grade platform for quantum AI simulation + ethical auditing + blockchain certification**

> By [Ary HH](mailto:aryhharyanto@proton.me) · [CATERYA Tech](https://cateryatech.com) · MIT License

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![EU AI Act Ready](https://img.shields.io/badge/EU%20AI%20Act-Ready-blue.svg)](docs/compliance.md)

---

## 🚀 What Is This?

A B2B SaaS platform that **merges quantum AI simulation with automatic ethical auditing**, designed for high-stakes sectors:

| Sector | Use Case | Quantum Algorithm |
|--------|----------|-------------------|
| 💰 Finance | Portfolio optimization, credit scoring audit | QAOA |
| 🏥 Healthcare | Drug discovery, diagnostic fairness | VQE, Quantum NN |
| 🔗 DeFi | Liquidity routing, fraud detection | QAOA |
| 🏛️ Enterprise | Regulatory AI compliance | All |

**Core workflow:**
```
Quantum Simulation → Auto Ethical Audit → Compliance Check → Blockchain Certificate
```

---

## ✨ Features

### 🔬 Quantum Simulations
- **QAOA** – Quantum Approximate Optimization (finance, logistics)
- **VQE** – Variational Quantum Eigensolver (drug discovery)
- **Quantum Neural Networks** – Variational quantum circuits (ML)
- Async processing via Celery for large circuits (12+ qubits)

### ⚖️ Ethical AI Auditing
- **Bias Detection**: Demographic parity, equalized odds, disparate impact (80% rule)
- **Privacy Assessment**: k-anonymity, l-diversity, differential privacy (ε)
- **EU AI Act Compliance**: Risk classification (prohibited/high-risk/limited/minimal)
- **GDPR/HIPAA**: Automated compliance scoring
- **NIST AI RMF**: Framework alignment scoring
- **SHAP Explainability**: Feature importance for quantum circuits

### 🔗 Blockchain Certificates
- ERC-721 NFT certificates on Ethereum/Polygon
- On-chain audit hash anchoring (tamper-proof)
- IPFS metadata storage
- Self-mint option with fee (0.01 ETH)

### 🤖 Multi-Agent Automation
- CrewAI orchestration: Simulate → Audit → Certify → Report
- LLM-powered analysis (Groq Mixtral)
- Natural language audit queries

### 💳 Monetization
- Stripe subscriptions (fiat)
- NOWPayments (350+ cryptocurrencies)
- Crypto wallet payments (BTC/ETH/SOL)

---

## 📦 Quickstart

### Prerequisites
- Python 3.10+
- Docker + Docker Compose
- Node.js 18+ (frontend)
- PostgreSQL 15 + Redis 7

### 1. Clone & Setup

```bash
git clone https://github.com/CateryaTech/quantum-ethical-ai.git
cd quantum-ethical-ai

cp .env.example .env
# Edit .env with your API keys
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run with Docker (Recommended)

```bash
docker-compose up -d
```

Services started:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Frontend: http://localhost:3000
- Grafana: http://localhost:3001
- Flower (Celery): http://localhost:5555

### 4. Run Locally (Dev)

```bash
# Start DB and Redis
docker-compose up -d db redis

# Run API
uvicorn backend.main:app --reload

# Run Celery worker (separate terminal)
celery -A backend.core.celery_app worker --loglevel=info

# Run frontend (separate terminal)
cd frontend && npm install && npm start
```

---

## 🔌 API Reference

Full Swagger docs at `/docs` · ReDoc at `/redoc`

### Quick Examples

#### Run QAOA Simulation + Auto Audit
```bash
curl -X POST http://localhost:8000/api/v1/simulate/qaoa \
  -H "Authorization: Bearer YOUR_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "n_qubits": 6,
    "gamma": 0.5,
    "beta": 0.3,
    "sector": "finance",
    "auto_audit": true
  }'
```

#### Get Audit Report
```bash
curl http://localhost:8000/api/v1/audit/{audit_id} \
  -H "Authorization: Bearer YOUR_JWT"
```

#### Mint Blockchain Certificate
```bash
curl -X POST http://localhost:8000/api/v1/certify/{audit_id} \
  -H "Authorization: Bearer YOUR_JWT" \
  -d '{"recipient": "0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81"}'
```

#### Subscribe (Stripe)
```bash
curl -X POST http://localhost:8000/api/v1/billing/subscribe/stripe \
  -H "Authorization: Bearer YOUR_JWT" \
  -d '{"tier": "premium"}'
```

---

## 💰 Pricing

| Plan | Price/mo | Simulations | Audits | Certificates | API |
|------|----------|-------------|--------|--------------|-----|
| Free | $0 | 5 | ✓ | ✗ | ✗ |
| Basic | **$29** | 100 | ✓ | ✗ | ✗ |
| Premium | **$99** | Unlimited | ✓ | ✓ | ✓ |
| Institutional | **$499** | Unlimited | ✓ | ✓ | ✓ Custom |

**Crypto payments accepted**: BTC, ETH, SOL, USDT, and 350+ others

Payment Wallets:
- BTC: `bc1qxwq5uwlpmjcjcq8h0ylmvzjktu8mtpe33cslk8`
- ETH: `0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81`
- SOL: `9GfH2m7foUKceYKV927EknXpK8HLnxqQzNevar1kPizU`

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend                        │
│              (Dashboard, Visualizations)                 │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────┐
│                  FastAPI Backend                         │
│  /simulate  /audit  /certify  /billing  /auth           │
└──────┬──────────┬──────────┬────────────────────────────┘
       │          │          │
  ┌────▼────┐ ┌──▼──────┐ ┌─▼──────────┐
  │ QuTiP   │ │ Ethics  │ │ Blockchain │
  │ Quantum │ │ Auditor │ │  (Web3.py) │
  │  Sims   │ │ (SHAP)  │ │ NFT Certs  │
  └────┬────┘ └──┬──────┘ └─┬──────────┘
       │         │           │
  ┌────▼─────────▼───────────▼──────────┐
  │        Celery + Redis               │
  │     (Async task queue)              │
  └──────────────┬──────────────────────┘
                 │
  ┌──────────────▼──────────────────────┐
  │  PostgreSQL (structured data)       │
  │  MongoDB (audit reports/metadata)   │
  └─────────────────────────────────────┘
```

---

## 🔐 Security & Compliance

- **Authentication**: Auth0 JWT (RS256) + Google/GitHub OAuth
- **Rate Limiting**: Tier-based (10-1000 req/min)
- **Encryption**: TLS 1.3 in transit, AES-256 at rest
- **Secrets**: Never in code – environment variables only
- **GDPR**: Data minimization, right to erasure endpoint
- **EU AI Act**: Risk classification for all simulations
- **Code Scanning**: Bandit security analysis in CI/CD
- **Smart Contract**: Audited ERC-721 (OpenZeppelin base)

---

## 🧪 Tests

```bash
pytest tests/ -v --cov=backend --cov-report=html
```

Test categories:
- `tests/unit/` – Service unit tests
- `tests/integration/` – API endpoint tests  
- `tests/e2e/` – Full pipeline tests

---

## 📊 Monitoring

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin123)
- **Celery Flower**: http://localhost:5555

Key metrics tracked: simulation latency, audit scores, tier distribution, API usage

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md)

1. Fork the repo
2. Create feature branch: `git checkout -b feat/my-feature`
3. Run tests: `pytest`
4. Submit PR with description

---

## 📬 Contact & Support

- **Author**: Ary HH, CATERYA Tech
- **Email**: aryhharyanto@proton.me | cateryatech@proton.me
- **GitHub**: [@aryhhary](https://github.com/aryhhary)
- **Enterprise sales**: cateryatech@proton.me

---

## 📄 License

MIT License © 2024 CATERYA Tech | Ary HH

See [LICENSE](LICENSE) for details.
