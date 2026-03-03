# README_GOVERNANCE_v2.md
# Governance & Visualization Feature Additions
## Sections to merge into your main README.md

> For: https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS  
> Author: Ary HH · cateryatech@proton.me

---

## 🏛 AI Governance Council Dashboard

Full institutional governance interface for policy setting, HITL approvals, DAO voting, agent monitoring, and AIBOM transparency.

```jsx
import GovernanceDashboard from './frontend/src/components/governance_dashboard'

// Institutional tier — full access
<GovernanceDashboard userRole="admin" apiBase="/api/v1"/>

// Auditor — can approve/reject HITL, no policy changes
<GovernanceDashboard userRole="auditor"/>

// Read-only
<GovernanceDashboard userRole="viewer"/>
```

**6 panels available:**

| Panel | Description |
|-------|-------------|
| Overview | Live KPI cards, agent health, activity feed |
| HITL Queue | Human-in-the-loop approval workflow |
| Policy Studio | Visual threshold/parameter editor |
| DAO Voting | On-chain proposal creation and voting |
| Agent Monitor | Real-time CrewAI agent status |
| AIBOM | AI component transparency registry |

---

## ⬡ DAO Governance

On-chain governance for platform updates. Token holders vote on feature requests, parameter changes, and compliance policies.

```python
from backend.dao_integration import get_dao

dao = get_dao()

# Create proposal
proposal = dao.create_proposal(
    category="EthicsPolicy",
    title="Require adversarial tests for HR quantum_nn > 6 qubits",
    ethics_impact_score=88,
    affected_sectors="hr",
)

# Vote
dao.cast_vote(proposal.proposal_id, support=1, reason="Critical safety improvement")

# Check state
print(dao.get_proposal(proposal.proposal_id)["state"])  # "Succeeded"
```

**New in v2:**
- `EscalationPolicy` proposals update `escalation_threshold` on-chain
- `PilotProgram` proposals activate/deactivate institutional pilots
- `AIBOMApproval` proposals govern new AI component integration
- 3-of-5 guardian multisig for emergency fast-track

Smart contract: `contracts/dao.sol`  
Backend: `backend/dao_integration.py`

---

## 🌐 3D Quantum Visualization

Interactive Three.js Bloch sphere visualization of quantum circuit states.

```jsx
import QuantumCircuit3D, { GateTimeline } from './frontend/viz/3d_viz'

<QuantumCircuit3D simResult={simulationResult} height={480}/>
<GateTimeline simResult={simulationResult} height={80}/>
```

**Features:**
- Bloch sphere per qubit with state vector arrows
- Entanglement lines between correlated qubits
- Orbit controls (drag to rotate, scroll to zoom)
- Probability histogram bars in 3D space
- Noise particle system (shown when noise_model ≠ none)
- Gate timeline SVG strip showing H, CNOT, Rx, Ry, Rz gates
- Graceful fallback to 2D canvas if Three.js unavailable

```bash
npm install three
```

---

## 🚀 Pilot Program Tools

Two-in-one onboarding wizard and ROI analytics dashboard for institutional trials.

```jsx
import { PilotWizard, ROIDashboard } from './frontend/pilot_wizard'

// 5-step onboarding wizard
<PilotWizard onComplete={(profile) => activatePilot(profile)}/>

// ROI analytics after onboarding
<ROIDashboard profile={completedProfile}/>
```

**Wizard steps:** Organization → Use Case → Governance → Integration → Launch

**ROI metrics:** Cost savings, time saved, ethics score trend, certificate funnel, CO₂ reduction, ARR projection

---

## 🔐 New Parameters

### user_role

Added to `SimulationRequest`, `AuditRequest`, and `PipelineRequest`.

```python
# API call
result = client.simulate(
    sim_type="qaoa",
    n_qubits=6,
    user_role="auditor",   # "admin" | "auditor" | "viewer"
)
```

Controls:
- `admin` — full access to all parameters and governance
- `auditor` — can create/vote proposals, approve HITL, cannot modify platform policies
- `viewer` — read-only access to results and dashboard

### escalation_threshold

Added to `AuditRequest` and `PipelineRequest`. Default `0.70`.

```python
audit = client.audit(
    simulation_id=result["id"],
    sector="healthcare",
    escalation_threshold=0.60,   # trigger human review at 60% overall risk
)
print(audit["escalation_required"])  # bool
```

The platform auto-escalates items to the HITL queue when `overall_risk >= escalation_threshold` or `toxicity_level > 0.60`.

---

## 📦 Files Changed in This Batch

```
frontend/src/components/
  governance_dashboard.jsx      ← REPLACE (complete v2 rewrite)

frontend/viz/
  3d_viz.js                     ← NEW (Three.js + GateTimeline)

frontend/
  pilot_wizard.jsx              ← NEW (PilotWizard + ROIDashboard)

contracts/
  dao.sol                       ← REPLACE (v2 with AIBOM, guardian, pilot)

backend/
  dao_integration.py            ← REPLACE (v2 with roles, params, AIBOM)

docs/
  governance_guide.md           ← NEW (full governance documentation)
```

---

## Implementation Steps

### Step 1: Copy files

```bash
cp governance/frontend/src/components/governance_dashboard.jsx  frontend/src/components/
cp governance/frontend/viz/3d_viz.js                             frontend/viz/
cp governance/frontend/pilot_wizard.jsx                          frontend/
cp governance/contracts/dao.sol                                  contracts/
cp governance/backend/dao_integration.py                         backend/
cp governance/docs/governance_guide.md                           docs/
```

### Step 2: Register DAO router in FastAPI

```python
# backend/main.py
from backend.dao_integration import get_dao_router

router = get_dao_router()
if router:
    app.include_router(router, prefix="/api/v1")
```

### Step 3: Install Three.js

```bash
cd frontend
npm install three
```

### Step 4: Add Governance Dashboard route

```jsx
// frontend/src/App.jsx (or your router file)
import GovernanceDashboard from './components/governance_dashboard'

// Add to your routes:
<Route path="/governance" element={<GovernanceDashboard userRole={currentUser.role}/>}/>
```

### Step 5: Add GovernanceDashboard link to nav

```jsx
<nav>
  {/* ...existing links... */}
  <Link to="/governance">⬡ Governance</Link>
</nav>
```

### Step 6: Add Pilot Wizard route

```jsx
import { PilotWizard, ROIDashboard } from './pilot_wizard'

<Route path="/pilot" element={<PilotWizard onComplete={handlePilotLaunch}/>}/>
<Route path="/pilot/roi" element={<ROIDashboard profile={pilotProfile}/>}/>
```

### Step 7: Add QuantumCircuit3D to simulation results

```jsx
// In your SimulationResultPage.jsx:
import QuantumCircuit3D, { GateTimeline } from '../viz/3d_viz'

<QuantumCircuit3D simResult={result} height={440}/>
<GateTimeline simResult={result} height={80}/>
```

### Step 8: Deploy updated DAO contract (optional)

```bash
npx hardhat compile
npx hardhat run scripts/deploy.js --network sepolia
# Update DAO_ADDRESS_SEPOLIA in backend/dao_integration.py
```

### Step 9: Test

```bash
# Backend tests
pytest tests/test_dao_integration.py -v
pytest tests/test_governance.py -v

# Frontend smoke test
cd frontend && npm run build
# Should compile without errors
```

---

*Questions? cateryatech@proton.me · github.com/cateryatech*
