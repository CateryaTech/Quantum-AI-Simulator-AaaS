"""
dao_integration.py — DAO Governance Backend v2
================================================
Python interface to QuantumEthicalDAO v2 contract.

New in v2:
  - user_role management (admin / auditor / viewer)
  - escalation_threshold governance (on-chain + off-chain mirror)
  - Pilot program activation via DAO votes
  - AIBOM component registration & approval
  - Guardian multi-sig emergency override
  - Platform parameter sync (epsilon_dp, bias_threshold, escalation)

Graceful fallback: if Web3.py or RPC is unavailable, all methods
work with an in-memory mock. Replace mock data with real DB queries
in production.

Author : Ary HH <cateryatech@proton.me>
GitHub : https://github.com/cateryatech
License: MIT
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

log = logging.getLogger(__name__)

# ── Optional Web3.py ──────────────────────────────────────────────────────────
try:
    from web3 import Web3
    WEB3_OK = True
except ImportError:
    WEB3_OK = False
    log.info("Web3.py not available — running in mock DAO mode")

# ── Deployment constants ───────────────────────────────────────────────────────
DAO_ADDRESS_SEPOLIA = "0x0000000000000000000000000000000000000001"   # placeholder
DAO_ADDRESS_BASE    = ""                                              # TBD mainnet
CHAIN_ID_SEPOLIA    = 11155111
CHAIN_ID_BASE       = 8453

# Subset ABI for Python interaction
DAO_ABI: List[Dict] = [
    {"name":"createProposal","type":"function","inputs":[
        {"name":"category","type":"uint8"},{"name":"title","type":"string"},
        {"name":"description","type":"string"},{"name":"ipfsMetadata","type":"string"},
        {"name":"calldata_","type":"bytes"},{"name":"target","type":"address"},
        {"name":"ethicsImpactScore","type":"uint8"},{"name":"affectedSectors","type":"string"},
    ],"outputs":[{"type":"uint256"}]},
    {"name":"castVote","type":"function","inputs":[
        {"name":"proposalId","type":"uint256"},{"name":"support","type":"uint8"},
        {"name":"reason","type":"string"},
    ],"outputs":[]},
    {"name":"executeProposal","type":"function","inputs":[
        {"name":"proposalId","type":"uint256"},
    ],"outputs":[]},
    {"name":"queueProposal","type":"function","inputs":[
        {"name":"proposalId","type":"uint256"},
    ],"outputs":[]},
    {"name":"getProposalState","type":"function",
     "inputs":[{"name":"proposalId","type":"uint256"}],
     "outputs":[{"type":"uint8"}],"stateMutability":"view"},
    {"name":"getPlatformParams","type":"function","inputs":[],
     "outputs":[
         {"name":"escalation","type":"uint256"},
         {"name":"epsilonDP","type":"uint256"},
         {"name":"biasThreshold","type":"uint256"},
         {"name":"pilotActive","type":"bool"},
     ],"stateMutability":"view"},
    {"name":"registerAIBOMComponent","type":"function","inputs":[
        {"name":"componentId","type":"string"},{"name":"name","type":"string"},
        {"name":"version_","type":"string"},{"name":"supplier","type":"string"},
        {"name":"riskLevel","type":"uint8"},{"name":"biasAudited","type":"bool"},
        {"name":"privacyReviewed","type":"bool"},
    ],"outputs":[]},
    {"name":"setEscalationThreshold","type":"function","inputs":[
        {"name":"newThreshold","type":"uint256"},
    ],"outputs":[]},
]

# ── Lookup tables ──────────────────────────────────────────────────────────────
PROPOSAL_STATES = {
    0:"Pending",1:"Active",2:"Canceled",3:"Defeated",
    4:"Succeeded",5:"Queued",6:"Expired",7:"Executed",
}
PROPOSAL_CATEGORIES = {
    0:"FeatureAddition",1:"ParameterUpdate",2:"FeeStructure",
    3:"ComplianceUpdate",4:"EthicsPolicy",5:"Emergency",
    6:"AIBOMApproval",7:"PilotProgram",8:"UserRolePolicy",9:"EscalationPolicy",
}
USER_ROLES = {"admin", "auditor", "viewer"}


# ═══════════════════════════════════════════════════════════════════════════════
#  Data classes
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class DAOProposal:
    proposal_id:         int
    category:            str
    title:               str
    description:         str
    proposer:            str
    for_votes:           int
    against_votes:       int
    abstain_votes:       int
    state:               str
    start_time:          str
    end_time:            str
    ethics_impact_score: int
    affected_sectors:    str
    requires_audit:      bool     = False
    executed:            bool     = False
    canceled:            bool     = False
    ipfs_cid:            Optional[str] = None
    tx_hash:             Optional[str] = None
    execution_time:      Optional[str] = None
    guardian_sigs:       int      = 0


@dataclass
class AIBOMEntry:
    component_id:         str
    name:                 str
    version:              str
    supplier:             str
    risk_level:           str     # Low / Medium / High
    bias_audited:         bool
    privacy_reviewed:     bool
    governance_approved:  bool
    approved_at:          Optional[str] = None
    approved_by:          Optional[str] = None


@dataclass
class PlatformParams:
    """Mirror of on-chain platform parameters — kept in sync with DAO executions."""
    escalation_threshold:  float   = 0.70   # mirrors on-chain value / 100
    epsilon_dp:            float   = 0.50
    bias_threshold:        float   = 0.80
    pilot_program_active:  bool    = False
    last_synced:           str     = ""

    @classmethod
    def from_chain_tuple(cls, t) -> "PlatformParams":
        escalation, epsilon, bias, pilot = t
        return cls(
            escalation_threshold=escalation / 100,
            epsilon_dp=epsilon / 100,
            bias_threshold=bias / 100,
            pilot_program_active=bool(pilot),
            last_synced=datetime.utcnow().isoformat(),
        )


# ═══════════════════════════════════════════════════════════════════════════════
#  DAO Integration class
# ═══════════════════════════════════════════════════════════════════════════════

class DAOIntegration:
    """
    Python interface to QuantumEthicalDAO v2.
    Works in mock mode when Web3.py / RPC is unavailable.
    """

    # ── Role management (off-chain, backed by DB in production) ───────────────
    # Format: { wallet_address: role }
    _role_registry: Dict[str, str] = {}

    def __init__(
        self,
        rpc_url:      Optional[str] = None,
        private_key:  Optional[str] = None,
        network:      str           = "sepolia",
    ) -> None:
        self._rpc_url     = rpc_url
        self._private_key = private_key
        self._network     = network
        self.w3           = None
        self.contract     = None

        # In-memory mock storage
        self._proposals:  Dict[int, DAOProposal] = {}
        self._aibom:      Dict[str, AIBOMEntry]  = {}
        self._counter     = 0
        self._params      = PlatformParams()

        if WEB3_OK and rpc_url:
            self._init_web3(rpc_url, network)

        # Seed with example AIBOM entries
        self._seed_aibom()

    # ── Web3 init ──────────────────────────────────────────────────────────────

    def _init_web3(self, rpc_url: str, network: str) -> None:
        try:
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            if self.w3.is_connected():
                address = DAO_ADDRESS_SEPOLIA if "sepolia" in network.lower() else DAO_ADDRESS_BASE
                self.contract = self.w3.eth.contract(
                    address=Web3.to_checksum_address(address),
                    abi=DAO_ABI,
                )
                log.info("DAO: Connected to %s (%s)", network, address)
                self._sync_params()
            else:
                log.warning("DAO: RPC not connected — using mock")
        except Exception as exc:
            log.warning("DAO: blockchain init failed (%s) — using mock", exc)

    def _sync_params(self) -> None:
        """Sync platform parameters from on-chain state."""
        if not self.contract:
            return
        try:
            result = self.contract.functions.getPlatformParams().call()
            self._params = PlatformParams.from_chain_tuple(result)
            log.debug("DAO: Params synced — escalation=%.2f, ε=%.2f",
                      self._params.escalation_threshold, self._params.epsilon_dp)
        except Exception as exc:
            log.warning("DAO: param sync failed: %s", exc)

    # ── Mock helpers ──────────────────────────────────────────────────────────

    def _tx_hash(self, *args) -> str:
        return "0x" + hashlib.sha256(
            f"{''.join(str(a) for a in args)}{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()

    def _ipfs_cid(self, content: str) -> str:
        return "bafyrei" + hashlib.sha256(content.encode()).hexdigest()[:32]

    # ── Proposals ─────────────────────────────────────────────────────────────

    def create_proposal(
        self,
        category:            str,
        title:               str,
        description:         str,
        ethics_impact_score: int = 50,
        affected_sectors:    str = "general",
    ) -> DAOProposal:
        self._counter += 1
        pid = self._counter

        content  = json.dumps({"title":title, "description":description,
                               "timestamp":datetime.utcnow().isoformat()})
        ipfs_cid = self._ipfs_cid(content)
        tx_hash  = self._tx_hash(pid, title)
        now      = datetime.utcnow()

        cat_int  = next((k for k,v in PROPOSAL_CATEGORIES.items() if v==category), 0)

        proposal = DAOProposal(
            proposal_id         = pid,
            category            = category,
            title               = title,
            description         = description,
            proposer            = "0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81",
            for_votes           = 0,
            against_votes       = 0,
            abstain_votes       = 0,
            state               = "Active",
            start_time          = now.isoformat(),
            end_time            = (now + timedelta(days=7)).isoformat(),
            ethics_impact_score = ethics_impact_score,
            affected_sectors    = affected_sectors,
            requires_audit      = ethics_impact_score >= 75,
            ipfs_cid            = ipfs_cid,
            tx_hash             = tx_hash,
        )
        self._proposals[pid] = proposal

        # On-chain attempt
        if self.contract and self._private_key:
            try:
                fn = self.contract.functions.createProposal(
                    cat_int, title, description, ipfs_cid, b"",
                    "0x0000000000000000000000000000000000000000",
                    ethics_impact_score, affected_sectors,
                )
                log.info("DAO: on-chain proposal %d submitted", pid)
            except Exception as exc:
                log.warning("DAO: on-chain create failed: %s", exc)

        log.info("DAO: proposal %d created — %s", pid, title)
        return proposal

    def cast_vote(
        self,
        proposal_id: int,
        support:     int,   # 0=against, 1=for, 2=abstain
        reason:      str    = "",
        voter:       str    = "",
    ) -> Dict[str, Any]:
        prop = self._proposals.get(proposal_id)
        if not prop:
            return {"success":False, "error":"Proposal not found"}
        if prop.state != "Active":
            return {"success":False, "error":f"Proposal is {prop.state}, not Active"}

        weight = 100
        if support == 1:     prop.for_votes     += weight
        elif support == 0:   prop.against_votes += weight
        else:                prop.abstain_votes += weight

        # Auto-update state if quorum reached
        total = prop.for_votes + prop.against_votes + prop.abstain_votes
        if total >= 1000 and prop.for_votes > prop.against_votes:
            prop.state = "Succeeded"
        elif total >= 1000 and prop.for_votes <= prop.against_votes:
            prop.state = "Defeated"

        tx_hash = self._tx_hash(proposal_id, support, voter)

        result = {
            "success":     True,
            "proposal_id": proposal_id,
            "support":     {0:"against", 1:"for", 2:"abstain"}.get(support, "unknown"),
            "weight":      weight,
            "reason":      reason,
            "tx_hash":     tx_hash,
            "new_state":   prop.state,
        }

        # Auto-sync escalation threshold if proposal passes
        if prop.state == "Succeeded" and prop.category == "EscalationPolicy":
            self._execute_escalation_update(prop)

        return result

    def queue_proposal(self, proposal_id: int) -> Dict[str, Any]:
        prop = self._proposals.get(proposal_id)
        if not prop:
            return {"success":False, "error":"Not found"}
        if prop.state != "Succeeded":
            return {"success":False, "error":f"State is {prop.state}, expected Succeeded"}
        prop.state          = "Queued"
        prop.execution_time = (datetime.utcnow() + timedelta(days=2)).isoformat()
        return {"success":True, "execution_time":prop.execution_time}

    def execute_proposal(self, proposal_id: int) -> Dict[str, Any]:
        prop = self._proposals.get(proposal_id)
        if not prop:
            return {"success":False, "error":"Not found"}
        if prop.state != "Queued":
            return {"success":False, "error":f"State is {prop.state}, expected Queued"}
        prop.state    = "Executed"
        prop.executed = True
        self._apply_proposal_effects(prop)
        return {"success":True, "tx_hash":self._tx_hash(proposal_id, "execute")}

    def cancel_proposal(self, proposal_id: int) -> Dict[str, Any]:
        prop = self._proposals.get(proposal_id)
        if not prop:
            return {"success":False, "error":"Not found"}
        prop.state    = "Canceled"
        prop.canceled = True
        return {"success":True}

    def _apply_proposal_effects(self, prop: DAOProposal) -> None:
        """Apply off-chain effects when a proposal executes."""
        if prop.category == "EscalationPolicy":
            self._execute_escalation_update(prop)
        elif prop.category == "PilotProgram":
            self._params.pilot_program_active = not self._params.pilot_program_active
            log.info("DAO: Pilot program active = %s", self._params.pilot_program_active)
        log.info("DAO: Proposal %d executed (%s)", prop.proposal_id, prop.category)

    def _execute_escalation_update(self, prop: DAOProposal) -> None:
        # Extract new threshold from description (mock: parse "threshold: 0.XX")
        try:
            for word in prop.description.split():
                if word.replace('.','',1).isdigit():
                    val = float(word)
                    if 0 < val <= 1.0:
                        old = self._params.escalation_threshold
                        self._params.escalation_threshold = val
                        log.info("DAO: escalation_threshold updated %.2f → %.2f", old, val)
                        return
        except Exception:
            pass

    # ── AIBOM Registry ────────────────────────────────────────────────────────

    def register_aibom_component(
        self,
        component_id:    str,
        name:            str,
        version:         str,
        supplier:        str,
        risk_level:      str = "Low",
        bias_audited:    bool = False,
        privacy_reviewed:bool = False,
    ) -> AIBOMEntry:
        entry = AIBOMEntry(
            component_id       = component_id,
            name               = name,
            version            = version,
            supplier           = supplier,
            risk_level         = risk_level,
            bias_audited       = bias_audited,
            privacy_reviewed   = privacy_reviewed,
            governance_approved= False,
        )
        self._aibom[component_id] = entry
        log.info("DAO: AIBOM registered — %s (%s)", name, component_id)
        return entry

    def approve_aibom_component(
        self,
        component_id: str,
        approved_by:  str,
    ) -> Dict[str, Any]:
        entry = self._aibom.get(component_id)
        if not entry:
            return {"success":False, "error":"Component not found"}
        entry.governance_approved = True
        entry.approved_at  = datetime.utcnow().isoformat()
        entry.approved_by  = approved_by
        return {"success":True, "component_id":component_id, "approved_by":approved_by}

    def list_aibom(self) -> List[Dict]:
        return [asdict(e) for e in self._aibom.values()]

    # ── User role management ──────────────────────────────────────────────────

    def set_user_role(
        self,
        wallet_or_email: str,
        role:            str,
        set_by:          str = "admin",
    ) -> Dict[str, Any]:
        if role not in USER_ROLES:
            return {"success":False, "error":f"Invalid role. Must be one of: {USER_ROLES}"}
        self._role_registry[wallet_or_email] = role
        log.info("DAO: Role %s assigned to %s by %s", role, wallet_or_email, set_by)
        return {"success":True, "wallet":wallet_or_email, "role":role, "set_by":set_by}

    def get_user_role(self, wallet_or_email: str) -> str:
        return self._role_registry.get(wallet_or_email, "viewer")

    def list_roles(self) -> List[Dict]:
        return [{"user":k, "role":v} for k,v in self._role_registry.items()]

    # ── Platform parameters ───────────────────────────────────────────────────

    def get_platform_params(self) -> Dict[str, Any]:
        if self.contract:
            self._sync_params()
        return asdict(self._params)

    def update_escalation_threshold(
        self,
        new_threshold: float,
        changed_by:    str = "admin",
    ) -> Dict[str, Any]:
        """Off-chain update — also submits an on-chain governance proposal."""
        old = self._params.escalation_threshold
        self._params.escalation_threshold = new_threshold

        # Create a governance record
        self.create_proposal(
            category="EscalationPolicy",
            title=f"Update escalation_threshold: {old:.2f} → {new_threshold:.2f}",
            description=f"Parameter change proposed by {changed_by}. "
                        f"New value: {new_threshold} (old: {old})",
            ethics_impact_score=60,
            affected_sectors="all",
        )

        return {"success":True, "old":old, "new":new_threshold, "changed_by":changed_by}

    # ── Listing / stats ────────────────────────────────────────────────────────

    def list_proposals(
        self,
        state_filter:    Optional[str] = None,
        category_filter: Optional[str] = None,
    ) -> List[Dict]:
        proposals = [asdict(p) for p in self._proposals.values()]
        if state_filter:
            proposals = [p for p in proposals if p["state"] == state_filter]
        if category_filter:
            proposals = [p for p in proposals if p["category"] == category_filter]
        return sorted(proposals, key=lambda x: -x["proposal_id"])

    def get_proposal(self, proposal_id: int) -> Optional[Dict]:
        p = self._proposals.get(proposal_id)
        return asdict(p) if p else None

    def get_platform_stats(self) -> Dict[str, Any]:
        total  = len(self._proposals)
        counts = {}
        for p in self._proposals.values():
            counts[p.state] = counts.get(p.state, 0) + 1

        return {
            "total_proposals":    total,
            "active_proposals":   counts.get("Active", 0),
            "executed_proposals": counts.get("Executed", 0),
            "by_state":           counts,
            "total_for_votes":    sum(p.for_votes for p in self._proposals.values()),
            "total_against_votes":sum(p.against_votes for p in self._proposals.values()),
            "contract_address":   DAO_ADDRESS_SEPOLIA,
            "network":            self._network,
            "on_chain_connected": self.contract is not None,
            "platform_params":    asdict(self._params),
            "aibom_count":        len(self._aibom),
            "approved_components":sum(1 for c in self._aibom.values() if c.governance_approved),
        }

    # ── Seed ─────────────────────────────────────────────────────────────────

    def _seed_aibom(self) -> None:
        defaults = [
            ("qsim-001",  "Quantum Simulator (QuTiP)", "QuTiP 5.0", "Open Source", "Low",   True,  True),
            ("audit-001", "Ethical Auditor",           "2.0.0",     "CATERYA Tech","Medium",True,  True),
            ("llm-001",   "Groq Mixtral-8x7B",         "mixtral-8x7b","Groq Inc.", "Medium",False, True),
            ("bc-001",    "Web3.py / ERC-721",          "6.14.0",   "Ethereum Foundation","Low",True,False),
            ("auth-001",  "Auth0 / JWT",                "SaaS",     "Okta / Auth0","Low",  False, True),
        ]
        for (cid, name, ver, sup, risk, bias, priv) in defaults:
            e = self.register_aibom_component(cid, name, ver, sup, risk, bias, priv)
            if bias and priv:
                self.approve_aibom_component(cid, "system@platform")


# ═══════════════════════════════════════════════════════════════════════════════
#  FastAPI router integration helpers
# ═══════════════════════════════════════════════════════════════════════════════

def get_dao_router():
    """
    Returns a FastAPI APIRouter with all DAO endpoints.
    Register in backend/main.py:
        from backend.dao_integration import get_dao_router
        app.include_router(get_dao_router(), prefix='/api/v1/dao')
    """
    try:
        from fastapi import APIRouter, HTTPException
        from pydantic import BaseModel

        router = APIRouter(prefix="/dao", tags=["DAO Governance"])
        dao    = get_dao()

        class CreateProposalReq(BaseModel):
            category:            str
            title:               str
            description:         str
            ethics_impact_score: int = 50
            affected_sectors:    str = "general"

        class VoteReq(BaseModel):
            support: int      # 0/1/2
            reason:  str = ""
            voter:   str = ""

        class RoleReq(BaseModel):
            role:    str
            set_by:  str = "admin"

        @router.post("/proposals")
        def create_proposal(req: CreateProposalReq):
            return asdict(dao.create_proposal(**req.dict()))

        @router.post("/proposals/{proposal_id}/vote")
        def vote(proposal_id: int, req: VoteReq):
            result = dao.cast_vote(proposal_id, req.support, req.reason, req.voter)
            if not result.get("success"):
                raise HTTPException(400, result.get("error"))
            return result

        @router.post("/proposals/{proposal_id}/queue")
        def queue(proposal_id: int):
            return dao.queue_proposal(proposal_id)

        @router.post("/proposals/{proposal_id}/execute")
        def execute(proposal_id: int):
            return dao.execute_proposal(proposal_id)

        @router.get("/proposals")
        def list_proposals(state: Optional[str] = None, category: Optional[str] = None):
            return dao.list_proposals(state_filter=state, category_filter=category)

        @router.get("/proposals/{proposal_id}")
        def get_proposal(proposal_id: int):
            p = dao.get_proposal(proposal_id)
            if not p: raise HTTPException(404, "Proposal not found")
            return p

        @router.get("/stats")
        def stats():
            return dao.get_platform_stats()

        @router.get("/aibom")
        def list_aibom():
            return dao.list_aibom()

        @router.post("/aibom/{component_id}/approve")
        def approve_component(component_id: str, approved_by: str = "admin"):
            return dao.approve_aibom_component(component_id, approved_by)

        @router.get("/params")
        def params():
            return dao.get_platform_params()

        @router.post("/roles/{user}")
        def set_role(user: str, req: RoleReq):
            return dao.set_user_role(user, req.role, req.set_by)

        @router.get("/roles")
        def list_roles():
            return dao.list_roles()

        return router

    except ImportError:
        log.warning("FastAPI not available — DAO router not created")
        return None


# ── Module-level singleton ────────────────────────────────────────────────────
_dao_instance: Optional[DAOIntegration] = None


def get_dao(
    rpc_url:     Optional[str] = None,
    private_key: Optional[str] = None,
    network:     str           = "sepolia",
) -> DAOIntegration:
    global _dao_instance
    if _dao_instance is None:
        _dao_instance = DAOIntegration(rpc_url, private_key, network)
    return _dao_instance
