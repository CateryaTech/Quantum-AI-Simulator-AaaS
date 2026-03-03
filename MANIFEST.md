# quantum-ethical-ai-governance.zip — Manifest

Repo: https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS
Author: Ary HH · cateryatech@proton.me

| File | Action | Description |
|------|--------|-------------|
| frontend/src/components/governance_dashboard.jsx | REPLACE | Full governance council dashboard |
| frontend/viz/3d_viz.js | NEW | Three.js 3D Bloch sphere + gate timeline |
| frontend/pilot_wizard.jsx | NEW | 5-step onboarding wizard + ROI dashboard |
| contracts/dao.sol | REPLACE | DAO v2 with AIBOM, guardian, pilot, escalation |
| backend/dao_integration.py | REPLACE | Full Python backend with roles + params |
| docs/governance_guide.md | NEW | Complete governance documentation |
| README_GOVERNANCE_v2.md | MERGE | README sections + implementation steps |

After copying:
  cd frontend && npm install three
  # Add DAO router in backend/main.py (see README_GOVERNANCE_v2.md Step 2)
  pytest tests/test_dao_integration.py -v
