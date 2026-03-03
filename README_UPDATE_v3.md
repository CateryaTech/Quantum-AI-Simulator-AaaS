# README_UPDATE_v3.md
# Quantum-Ethical AI AaaS — v3 Governance Features
## Sections to merge into your main README.md

> Drop-in additions for https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS  
> Author: Ary HH · cateryatech@proton.me

---

## 🆕 What's New in v3 — Governance & Visualization

### 1. AI Governance Council Dashboard

Full governance layer for institutional and enterprise deployments.

```jsx
import GovernanceDashboard from './components/governance_dashboard';

<GovernanceDashboard
  userRole="admin"              // from Auth0 JWT: admin | auditor | viewer
  userName="Ary HH"
  apiBase="https://api.cateryatech.com"
/>
```

**6 tabs:**
- **Overview** — Live stats: pending approvals, running agents, DAO proposals
- **Approvals** — Human-in-the-loop queue for high-risk decisions
- **Agents** — CrewAI agent health (CPU, memory, error rates)
- **Policy** — Admin-only threshold controls (bias, ε, escalation)
- **AIBOM** — AI Bill of Materials for EU AI Act Article 13 transparency
- **DAO** — Inline governance proposal view with voting

**New parameters added to API:**

```json
{
  "sim_type": "qaoa",
  "user_role": "auditor",
  "escalation_threshold": 0.65
}
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `user_role` | `enum` | `analyst` | `admin` / `auditor` / `analyst` / `compliance_officer` / `viewer` |
| `escalation_threshold` | `float` | `0.70` | Risk score above which human review is triggered |

---

### 2. DAO Governance for Platform Updates

On-chain voting for feature requests, parameter changes, and ethics policy updates.

```python
from backend.dao_integration import dao_service, ProposalCategory, VoteChoice

# Create a proposal
p = dao_service.create_proposal(
    title="Increase privacy ε default to 0.3 for all EU users",
    description="Stronger differential privacy for GDPR compliance.",
    category=ProposalCategory.PARAMETER_UPDATE,
    ethics_impact_score=82,
)

# Vote
dao_service.cast_vote(p.id, voter_address="0x...", choice=VoteChoice.FOR, token_balance=500)

# REST API
POST /api/v1/dao/proposals                  # Create proposal
GET  /api/v1/dao/proposals?state=Active     # List active proposals
POST /api/v1/dao/proposals/{id}/vote        # Cast vote
POST /api/v1/dao/proposals/{id}/approve-hitl  # Ethics council approval
GET  /api/v1/dao/stats                      # Platform governance stats
```

**Proposal lifecycle:**  
`Active (2 days) → Queued (2-day timelock) → Executed`

Works in **mock mode** (no Ethereum node needed) or **on-chain mode** (set `DAO_CONTRACT_ADDRESS` + `DAO_RPC_URL` env vars).

---

### 3. 3D Quantum Circuit Visualization

Interactive Three.js viewer — no npm install, loads from CDN automatically.

```jsx
import { QuantumViz3D } from './viz/3d_viz';

<QuantumViz3D
  simResult={simulationApiResponse}
  height={480}
  defaultMode="circuit"     // "circuit" | "bloch" | "probability"
/>
```

Three visualization modes:
- **Circuit** — 3D gate layout with animated rotations on qubit wires
- **Bloch Spheres** — One sphere per qubit showing state vector
- **Probability Globe** — Spherical bar chart of measurement probabilities

Features: orbit controls (drag/scroll/pinch), PNG export, WebXR-ready for future VR support.

---

### 4. Pilot Program Tools

Complete institutional onboarding and analytics suite.

```jsx
import { PilotWizard, ROIDashboard } from './pilot_wizard';

// 5-step onboarding:
<PilotWizard onComplete={(data) => launchPilot(data)} />

// ROI tracking dashboard:
<ROIDashboard pilotId="PLT-001" />
```

**Wizard steps:**
1. Organisation profile (name, sector, region, size)
2. Use case selection (Portfolio Optimisation, Drug Discovery, etc.)
3. Compliance baseline (GDPR, HIPAA, EU AI Act, etc.)
4. API key + SDK integration (Python / JS / REST / MCP)
5. Pilot KPIs and launch

**ROI dashboard tracks:**
- Simulations run vs target, audit pass rate, CO₂ per audit, ROI %
- Cost saved vs manual audits, bias issues caught early, certs minted
- Conversion funnel: trial → API → sim → audit → cert → paid plan

---

## 📦 Files Added in v3

```
frontend/src/components/
  governance_dashboard.js     ← New (1,000 lines) — Governance Council Dashboard

frontend/viz/
  3d_viz.js                   ← New (550 lines) — Three.js 3D visualization

frontend/
  pilot_wizard.js             ← New (700 lines) — Wizard + ROI dashboard

contracts/
  dao.sol                     ← New (250 lines) — QuantumEthicalDAO Solidity contract

backend/
  dao_integration.py          ← New (350 lines) — DAO backend service

backend/models/
  schemas_v3.py               ← New — user_role, escalation_threshold, DAO schemas

tests/
  test_governance.py          ← New (38 tests)

docs/
  governance_guide.md         ← New — full architecture + integration guide

README_UPDATE_v3.md           ← This file
IMPLEMENTATION_GUIDE_v3.md    ← Step-by-step guide
```

---

## Quick Install

```bash
# No new Python deps needed for mock mode
# For on-chain DAO (optional):
echo "web3>=6.15.0" >> requirements.txt
pip install -r requirements.txt

# Run governance tests
pytest tests/test_governance.py -v
# Expected: 38 passed

# Start dev server (existing command unchanged)
uvicorn backend.main:app --reload
```

---

## Revenue Impact

| Feature | Monetisation |
|---------|-------------|
| Governance Dashboard | Differentiator for Institutional tier — justifies $499/mo |
| DAO Governance | QE token staking for premium access (future token launch) |
| 3D Visualization | Marketing asset — embeddable demo for enterprise sales |
| Pilot Tools | Convert enterprise leads — target 10 pilots/quarter at $3k setup |
| user_role + escalation | Compliance officer seat ($200/mo add-on) |

---

# IMPLEMENTATION_GUIDE_v3.md

## Step-by-step integration guide

### Step 1: Copy files

```bash
cp v3/frontend/src/components/governance_dashboard.js  frontend/src/components/
cp v3/frontend/viz/3d_viz.js                           frontend/viz/
cp v3/frontend/pilot_wizard.js                         frontend/
cp v3/contracts/dao.sol                                contracts/
cp v3/backend/dao_integration.py                       backend/
cp v3/backend/schemas_v3.py                            backend/models/
cp v3/tests/test_governance.py                         tests/
cp v3/docs/governance_guide.md                         docs/
```

### Step 2: Add routes to main.py

```python
# backend/main.py — add these imports and registrations

from backend.api.routes.dao import router as dao_router
from backend.api.routes.governance import router as gov_router
from backend.api.routes.pilot import router as pilot_router

app.include_router(dao_router,  prefix="/api/v1")
app.include_router(gov_router,  prefix="/api/v1")
app.include_router(pilot_router, prefix="/api/v1")
```

### Step 3: Create minimal DAO route file

```python
# backend/api/routes/dao.py
from fastapi import APIRouter
from backend.dao_integration import dao_service, ProposalCategory, VoteChoice
from backend.models.schemas_v3 import CreateProposalRequest, CastVoteRequest

router = APIRouter(prefix="/dao", tags=["governance"])

@router.get("/proposals")
async def list_proposals(state: str = None, limit: int = 50):
    return [p.to_dict() for p in dao_service.list_proposals(state_filter=state, limit=limit)]

@router.post("/proposals")
async def create_proposal(req: CreateProposalRequest):
    p = dao_service.create_proposal(
        title=req.title, description=req.description,
        category=ProposalCategory(req.category),
        ethics_impact_score=req.ethics_impact_score,
    )
    return p.to_dict()

@router.post("/proposals/{proposal_id}/vote")
async def cast_vote(proposal_id: int, req: CastVoteRequest):
    v = dao_service.cast_vote(proposal_id, req.voter_address, VoteChoice(req.choice), req.token_balance)
    return {"status": "ok", "choice": v.choice, "weight": v.weight, "tx_hash": v.tx_hash}

@router.get("/stats")
async def stats():
    return dao_service.get_platform_stats().__dict__
```

### Step 4: Add GovernanceDashboard to React router

```jsx
// frontend/src/App.jsx
import GovernanceDashboard from './components/governance_dashboard';
import { QuantumViz3D } from './viz/3d_viz';
import { PilotWizard, ROIDashboard } from './pilot_wizard';

// Add these routes:
<Route path="/governance" element={<GovernanceDashboard userRole={user?.role} userName={user?.name} />} />
<Route path="/pilot/onboard" element={<PilotWizard onComplete={handlePilotLaunch} />} />
<Route path="/pilot/:id/roi" element={<ROIDashboard />} />

// Add 3D viz to simulation result page:
// In SimulationResult.jsx:
<QuantumViz3D simResult={result} height={440} />
```

### Step 5: Add governance schemas to existing schemas.py

```python
# In backend/models/schemas.py, add:
from backend.models.schemas_v3 import UserRoleEnum, GovernanceMixin

# And update SimulationRequest and AuditRequest to inherit from GovernanceMixin:
class SimulationRequest(GovernanceMixin):   # was: BaseModel
    # ... existing fields unchanged ...

class AuditRequest(GovernanceMixin):        # was: BaseModel
    # ... existing fields unchanged ...
```

### Step 6: Run tests

```bash
pytest tests/test_governance.py -v
# Expected: 38 passed in ~2s
```

### Step 7 (optional): Deploy DAO contract

```bash
# Install Hardhat
npm init -y && npm install --save-dev hardhat @nomicfoundation/hardhat-toolbox

# Deploy to Sepolia testnet
npx hardhat run scripts/deploy_dao.js --network sepolia

# Set env vars
echo "DAO_CONTRACT_ADDRESS=0xYOUR_ADDRESS" >> .env
echo "DAO_RPC_URL=https://sepolia.infura.io/v3/YOUR_KEY" >> .env
echo "DAO_PRIVATE_KEY=0xYOUR_KEY" >> .env
```

### Rollback

All changes are additive. To rollback:
```bash
git revert HEAD -- frontend/src/components/governance_dashboard.js
# etc.
```

The `GovernanceMixin` fields are optional with defaults, so removing schema_v3.py
and reverting to plain `BaseModel` inheritance won't break existing API consumers.
