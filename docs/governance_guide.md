# Governance Guide — Quantum-Ethical AI AaaS v2

> For: https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS  
> Author: Ary HH · cateryatech@proton.me  
> Last updated: 2026-03-02

---

## Overview

The Quantum-Ethical AI platform uses a three-tier governance architecture:

```
Tier 1 — Platform Policies   (off-chain, admin-managed)
         ↕ sync
Tier 2 — DAO Governance       (on-chain, token-weighted voting)
         ↕ events
Tier 3 — Human-in-the-Loop    (React dashboard, manual approvals)
```

All three tiers work together. The DAO sets platform parameters. HITL queues catch high-risk edge cases that automated systems flag for human review.

---

## 1. User Roles

| Role | Can Approve HITL | Can Create DAO Proposals | Can Modify Policies | Can View Dashboard |
|------|-----------------|--------------------------|---------------------|--------------------|
| `admin` | ✅ | ✅ | ✅ | ✅ |
| `auditor` | ✅ | ✅ | ❌ | ✅ |
| `viewer` | ❌ | ❌ | ❌ | ✅ (read-only) |

### Assigning Roles

Via the DAO backend:
```python
from backend.dao_integration import get_dao

dao = get_dao()
dao.set_user_role("alice@acmecorp.com", "auditor", set_by="admin@caterya.com")
```

Via the governance dashboard React component:
```jsx
<GovernanceDashboard userRole="admin" apiBase="/api/v1"/>
```

Via API (after registering the router):
```bash
curl -X POST /api/v1/dao/roles/alice@acmecorp.com \
  -H "Content-Type: application/json" \
  -d '{"role": "auditor", "set_by": "admin"}'
```

---

## 2. Human-in-the-Loop (HITL)

The HITL queue catches four types of items that require manual review:

| Type | Trigger | Default Risk |
|------|---------|--------------|
| `deployment` | EU AI Act Annex III sectors (finance, healthcare, HR, legal) | HIGH |
| `parameter_change` | Any change to bias_threshold, epsilon_dp, or escalation_threshold | MEDIUM |
| `certificate` | NFT minting for Institutional tier | LOW |
| `escalation` | overall_risk ≥ escalation_threshold OR toxicity_level > 0.60 | CRITICAL |

### Configuring Escalation

The `escalation_threshold` determines when the platform auto-escalates a simulation to human review. Default is `0.70` (70% overall risk).

```python
# Via Python SDK
result = client.audit(
    simulation_id="sim-123",
    sector="finance",
    escalation_threshold=0.65,   # stricter: escalate at 65% risk
)

# Via DAO governance vote
dao.create_proposal(
    category="EscalationPolicy",
    title="Lower escalation_threshold to 0.60 for all sectors",
    description="Stricter oversight in response to increased EU AI Act enforcement. 0.60 threshold.",
    ethics_impact_score=75,
    affected_sectors="all",
)
```

---

## 3. DAO Governance

### Proposal Categories

| Category | Use For | Ethics Impact Threshold for Audit |
|----------|---------|----------------------------------|
| `FeatureAddition` | New capabilities (LLM, new sim types) | ≥ 75 |
| `ParameterUpdate` | Default epsilon_dp, bias_threshold | ≥ 75 |
| `FeeStructure` | Pricing changes | N/A |
| `ComplianceUpdate` | GDPR, EU AI Act, HIPAA rules | ≥ 60 |
| `EthicsPolicy` | Bias detection methodology | ≥ 50 |
| `Emergency` | Security incidents, rollbacks | Any |
| `AIBOMApproval` | New AI component approval | ≥ 50 |
| `PilotProgram` | Activate / deactivate pilot programs | N/A |
| `UserRolePolicy` | Role-based access governance | ≥ 40 |
| `EscalationPolicy` | Update escalation thresholds | ≥ 70 |

### Voting Process

```
1. Token holder creates proposal (needs 100 QE minimum)
2. 7-day voting window opens
3. Token-weighted voting: 0=Against, 1=For, 2=Abstain
4. Quorum: 1000 QE total votes required
5. If FOR > AGAINST → Succeeded
6. 2-day timelock (Queued state)
7. Anyone can execute after timelock
8. On-chain call executes + platform params auto-update
```

### Quick start with Python SDK

```python
from backend.dao_integration import get_dao

dao = get_dao()

# Create a proposal
proposal = dao.create_proposal(
    category="EthicsPolicy",
    title="Require adversarial testing for all HR quantum_nn > 6 qubits",
    description="Mandatory adversarial test for high-risk HR simulations...",
    ethics_impact_score=88,
    affected_sectors="hr",
)

print(f"Proposal #{proposal.proposal_id} created: {proposal.tx_hash}")

# Vote
result = dao.cast_vote(proposal.proposal_id, support=1, reason="Important safety improvement")
print(f"Voted: {result['support']} with weight {result['weight']}")

# Execute after quorum and timelock
dao.queue_proposal(proposal.proposal_id)
dao.execute_proposal(proposal.proposal_id)
```

---

## 4. AIBOM — AI Bill of Materials

Every AI component used in the platform must be registered in the AIBOM registry. Components with high risk (Medium/High) require governance approval before production use.

### AIBOM Columns

| Field | Description |
|-------|-------------|
| `component_id` | Unique identifier (e.g. `qsim-001`) |
| `name` | Human-readable name |
| `version` | Version string |
| `supplier` | Organization that provides the component |
| `risk_level` | Low / Medium / High (based on EU AI Act classification) |
| `bias_audited` | Has bias testing been completed? |
| `privacy_reviewed` | Has privacy impact assessment been done? |
| `adversarial_tested` | Has adversarial robustness been verified? |
| `governance_approved` | Has DAO or admin approved this component? |
| `last_audit` | Date of most recent ethics audit |

### Registering a New Component

```python
dao.register_aibom_component(
    component_id="llm-002",
    name="OpenAI GPT-4o",
    version="gpt-4o-2025-04",
    supplier="OpenAI",
    risk_level="Medium",
    bias_audited=False,
    privacy_reviewed=True,
)

# Approval via DAO governance proposal
proposal = dao.create_proposal(
    category="AIBOMApproval",
    title="Approve GPT-4o for LLM audit layer",
    description="Replace Groq Mixtral with GPT-4o for richer explainability...",
    ethics_impact_score=65,
    affected_sectors="all",
)

# After proposal passes
dao.approve_aibom_component("llm-002", approved_by="governance@caterya.com")
```

---

## 5. 3D Quantum Visualization

The `QuantumCircuit3D` component renders an interactive 3D Bloch sphere representation of quantum states.

### Usage

```jsx
import QuantumCircuit3D, { GateTimeline } from './viz/3d_viz'

// In your simulation results page:
<QuantumCircuit3D
  simResult={apiResponse}   // full SimulationResponse dict
  width="100%"
  height={480}
/>

// Gate timeline strip (below the 3D view):
<GateTimeline simResult={apiResponse} height={80}/>
```

### Requirements

```bash
npm install three
# or use CDN fallback (auto-loaded when npm package is missing)
```

The component automatically falls back to a 2D probability histogram if Three.js is unavailable.

---

## 6. Pilot Program Tools

### Onboarding Wizard

```jsx
import { PilotWizard } from './pilot_wizard'

<PilotWizard
  onComplete={(profile) => {
    // profile contains: org_name, sector, use_cases, bias_threshold,
    //   epsilon_dp, escalation_threshold, sim_type, n_qubits, sdk, ...
    console.log('Pilot launched:', profile)
    // Save to backend / activate API key
  }}
/>
```

### ROI Dashboard

```jsx
import { ROIDashboard } from './pilot_wizard'

// After wizard completion:
<ROIDashboard profile={completedProfile}/>
```

The ROI dashboard calculates:
- Monthly cost savings vs. manual audit workflow ($2,500/audit)
- Time saved per month (72h per audit × sim_budget)
- Average ethics score trend (6-month rolling)
- Certificate issuance funnel
- Carbon footprint vs. traditional compute
- Annual ROI projection with payback period

---

## 7. Governance API Endpoints

After registering the router in `backend/main.py`:

```python
from backend.dao_integration import get_dao_router
app.include_router(get_dao_router(), prefix="/api/v1")
```

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/dao/proposals` | Create governance proposal |
| `GET`  | `/api/v1/dao/proposals` | List proposals (filter by state/category) |
| `GET`  | `/api/v1/dao/proposals/{id}` | Get single proposal |
| `POST` | `/api/v1/dao/proposals/{id}/vote` | Cast vote |
| `POST` | `/api/v1/dao/proposals/{id}/queue` | Queue after success |
| `POST` | `/api/v1/dao/proposals/{id}/execute` | Execute after timelock |
| `GET`  | `/api/v1/dao/aibom` | List AIBOM components |
| `POST` | `/api/v1/dao/aibom/{id}/approve` | Approve AIBOM component |
| `GET`  | `/api/v1/dao/params` | Get current platform parameters |
| `GET`  | `/api/v1/dao/stats` | Platform governance stats |
| `POST` | `/api/v1/dao/roles/{user}` | Assign user role |
| `GET`  | `/api/v1/dao/roles` | List all role assignments |

---

## 8. Smart Contract Deployment (Sepolia)

```bash
# Install dependencies
npm install --save-dev hardhat @openzeppelin/contracts ethers

# Compile
npx hardhat compile

# Deploy to Sepolia (add your private key to .env)
npx hardhat run scripts/deploy.js --network sepolia

# Verify
npx hardhat verify --network sepolia DEPLOYED_ADDRESS QE_TOKEN_ADDRESS
```

Deployment script (`scripts/deploy.js`):
```javascript
const { ethers } = require("hardhat");

async function main() {
  // Deploy governance token first (or use existing)
  const QEToken = await ethers.getContractFactory("QEGovernanceToken");
  const token   = await QEToken.deploy();
  await token.deployed();

  // Deploy DAO
  const DAO    = await ethers.getContractFactory("QuantumEthicalDAO");
  const dao    = await DAO.deploy(token.address);
  await dao.deployed();

  console.log("QEToken deployed to:", token.address);
  console.log("QuantumEthicalDAO deployed to:", dao.address);
}
main();
```

---

## 9. Security Notes

- All DAO executions use a **2-day timelock** — this prevents flash governance attacks.
- Emergency proposals can be fast-tracked with **3-of-5 guardian multisig**.
- The `escalation_threshold` and `epsilon_dp` updates are always logged on-chain as events before applying off-chain.
- Role changes are recorded in an audit trail and require admin or DAO execution.
- AIBOM components with `risk_level=High` always require governance approval before activation.

---

## 10. Support

- **Email:** cateryatech@proton.me
- **GitHub:** https://github.com/cateryatech
- **DAO Contract (Sepolia):** `0x0000000000000000000000000000000000000001` (placeholder — deploy before use)
- **Governance Forum:** Coming Q2 2026
