"""
schemas_governance.py — Governance Extension for Pydantic Schemas
=================================================================
Adds to the existing schemas.py (or can be merged into it):
  - UserRoleEnum         : admin | auditor | viewer
  - EscalationConfig     : escalation_threshold + behavior config
  - GovernanceRequest    : HITL / DAO / audit approval payload
  - GovernanceResponse   : approval result
  - DAOProposalRequest   : create proposal
  - DAOVoteRequest       : cast vote
  - PilotConfig          : institutional pilot onboarding
  - Updated simulation + audit requests with user_role + escalation_threshold

Merge these into your existing backend/models/schemas.py.
All new fields have defaults — backward-compatible.

Author : Ary HH <cateryatech@proton.me>
GitHub : https://github.com/cateryatech
License: MIT
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# ═══════════════════════════════════════════════════════════════════════════════
#  New enums (merge into existing enums block)
# ═══════════════════════════════════════════════════════════════════════════════

class UserRoleEnum(str, Enum):
    """
    Platform access roles.
    - admin   : full access including HITL approvals, DAO admin, settings
    - auditor : can run simulations, audits, view reports, cast DAO votes
    - viewer  : read-only access to reports and dashboards
    """
    ADMIN   = "admin"
    AUDITOR = "auditor"
    VIEWER  = "viewer"


class DAOCategoryEnum(str, Enum):
    FEATURE_ADDITION  = "FeatureAddition"
    PARAMETER_UPDATE  = "ParameterUpdate"
    FEE_STRUCTURE     = "FeeStructure"
    COMPLIANCE_UPDATE = "ComplianceUpdate"
    ETHICS_POLICY     = "EthicsPolicy"
    EMERGENCY         = "Emergency"


class VoteChoiceEnum(int, Enum):
    AGAINST = 0
    FOR     = 1
    ABSTAIN = 2


class HITLActionEnum(str, Enum):
    APPROVE = "approved"
    REJECT  = "rejected"


class PilotSectorEnum(str, Enum):
    FINANCE    = "finance"
    HEALTHCARE = "healthcare"
    DEFI       = "defi"
    GENERAL    = "general"


# ═══════════════════════════════════════════════════════════════════════════════
#  Updated simulation request
#  (replaces / extends SimulationRequest in your existing schemas.py)
# ═══════════════════════════════════════════════════════════════════════════════

class SimulationRequestV2(BaseModel):
    """
    Full v2 simulation request with governance params.
    All new fields default — backward-compatible with v1 consumers.
    """
    sim_type: str = "qaoa"
    sector:   str = "general"
    n_qubits: int = Field(4,    ge=2, le=20)
    gamma:    float = Field(0.5, ge=0.0, le=6.28)
    beta:     float = Field(0.3, ge=0.0, le=6.28)
    p_layers: int   = Field(1,   ge=1,  le=5)
    molecule: str   = "H2"
    layers:   int   = Field(2,   ge=1,  le=10)

    # v2 noise / error correction (from previous batch)
    noise_model:            str   = "none"
    error_rate_threshold:   float = Field(0.01, ge=0.0, le=0.15)
    optimization_level:     int   = Field(1, ge=1, le=3)
    error_correction_code:  str   = "none"
    shots:                  int   = Field(1024, ge=100, le=100_000)

    # ── Governance additions ──────────────────────────────────────────────────
    user_role:              UserRoleEnum = Field(
        UserRoleEnum.AUDITOR,
        description="Role of the caller — controls what actions are allowed",
    )
    escalation_threshold:   float = Field(
        0.70, ge=0.0, le=1.0,
        description=(
            "Overall risk score above which the simulation result is flagged for "
            "human-in-the-loop review. 0.70 = flag when risk > 70%."
        ),
    )

    @field_validator("user_role", mode="before")
    @classmethod
    def normalise_role(cls, v):
        if isinstance(v, str):
            return v.lower()
        return v


# ═══════════════════════════════════════════════════════════════════════════════
#  Updated audit request
# ═══════════════════════════════════════════════════════════════════════════════

class AuditRequestV2(BaseModel):
    """v2 audit request — adds user_role and escalation_threshold."""
    simulation_id:         str
    sector:                str   = "general"
    custom_bias_threshold: float = Field(0.80, ge=0.50, le=1.00)
    epsilon_dp:            float = Field(0.50, ge=0.01, le=10.0)
    toxicity_level:        float = Field(0.00, ge=0.00, le=1.00)
    region_compliance:     str   = "EU"

    # ── Governance additions ──────────────────────────────────────────────────
    user_role:             UserRoleEnum = Field(
        UserRoleEnum.AUDITOR,
        description="Caller's role — auditors and admins can run audits; viewers get 403",
    )
    escalation_threshold:  float = Field(
        0.70, ge=0.0, le=1.0,
        description=(
            "Risk threshold for escalation_required flag in the audit report. "
            "Setting to 0.5 makes escalation more aggressive."
        ),
    )

    @field_validator("user_role", mode="before")
    @classmethod
    def normalise_role(cls, v):
        if isinstance(v, str):
            return v.lower()
        return v


# ═══════════════════════════════════════════════════════════════════════════════
#  HITL / Governance request & response
# ═══════════════════════════════════════════════════════════════════════════════

class GovernanceActionRequest(BaseModel):
    """
    Request to approve or reject a HITL item.
    Only users with role=admin can take actions.
    """
    item_id:       str
    action:        HITLActionEnum
    reviewer_id:   str
    reviewer_role: UserRoleEnum
    notes:         Optional[str] = None

    @field_validator("reviewer_role")
    @classmethod
    def must_be_admin(cls, v):
        # Validation is advisory here — route handler enforces this via JWT claims
        return v


class GovernanceActionResponse(BaseModel):
    item_id:     str
    action:      str
    reviewer_id: str
    timestamp:   str
    tx_hash:     Optional[str] = None   # on-chain audit trail if enabled
    message:     str


# ═══════════════════════════════════════════════════════════════════════════════
#  DAO schemas
# ═══════════════════════════════════════════════════════════════════════════════

class DAOProposalRequest(BaseModel):
    """
    Create a new DAO governance proposal.
    Callable by auditors and admins.
    """
    title:                str
    description:          str
    category:             DAOCategoryEnum = DAOCategoryEnum.FEATURE_ADDITION
    ethics_impact_score:  int = Field(
        80, ge=0, le=100,
        description=(
            "Self-assessed ethics impact score 0–100. "
            "Scores below 50 trigger mandatory human ethics audit before execution."
        ),
    )
    user_role:            UserRoleEnum = UserRoleEnum.AUDITOR

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v):
        assert v.strip(), "title must not be blank"
        assert len(v) <= 120, "title must be ≤ 120 characters"
        return v.strip()


class DAOProposalResponse(BaseModel):
    id:                    int
    proposer:              str
    title:                 str
    description:           str
    category:              str
    start_time:            str
    end_time:              str
    execution_time:        str
    votes_for:             int
    votes_against:         int
    votes_abstain:         int
    total_votes:           int
    quorum_met:            bool
    approval_pct:          float
    ethics_impact_score:   int
    requires_ethics_audit: bool
    ethics_audit_cleared:  bool
    state:                 str
    executed:              bool
    tx_hash:               Optional[str] = None


class DAOVoteRequest(BaseModel):
    """
    Cast a vote on a DAO proposal.
    Callable by auditors and admins.
    """
    proposal_id: int = Field(..., ge=1)
    choice:      VoteChoiceEnum
    user_role:   UserRoleEnum = UserRoleEnum.AUDITOR

    @field_validator("user_role")
    @classmethod
    def can_vote(cls, v):
        if v == UserRoleEnum.VIEWER:
            raise ValueError("Viewers cannot cast votes on DAO proposals")
        return v


class DAOVoteResponse(BaseModel):
    proposal_id: int
    voter:       str
    choice:      str
    weight:      int
    tx_hash:     str


class DAOStatsResponse(BaseModel):
    total_proposals:    int
    active_proposals:   int
    queued_proposals:   int
    executed_proposals: int
    defeated_proposals: int
    ethics_holds:       int
    total_votes_cast:   int
    contract_address:   str
    mode:               str   # mock | onchain


# ═══════════════════════════════════════════════════════════════════════════════
#  Pilot program schemas
# ═══════════════════════════════════════════════════════════════════════════════

class PilotConfigRequest(BaseModel):
    """Submitted by the onboarding wizard frontend."""
    org_name:              str
    contact_email:         EmailStr
    org_size:              str = "enterprise"
    industry:              str = ""
    sector:                PilotSectorEnum = PilotSectorEnum.GENERAL
    sim_type:              str = "qaoa"
    n_qubits:              int = Field(4, ge=2, le=20)
    user_role:             UserRoleEnum = UserRoleEnum.AUDITOR
    escalation_threshold:  float = Field(0.70, ge=0.0, le=1.0)
    kpis:                  List[str] = []
    region:                str = "EU"
    gdpr:                  bool = False
    hipaa:                 bool = False
    eu_ai_act:             bool = False
    pilot_duration_weeks:  int = Field(8,    ge=1,  le=52)
    budget_usd:            float = Field(5000, ge=0)

    @field_validator("kpis")
    @classmethod
    def at_least_one_kpi(cls, v):
        if len(v) == 0:
            raise ValueError("At least one KPI must be selected")
        return v


class PilotConfigResponse(BaseModel):
    pilot_id:             str
    org_name:             str
    sector:               str
    status:               str        # active | completed | cancelled
    created_at:           str
    expires_at:           str
    api_key_hint:         str        # first 8 chars of generated API key
    dashboard_url:        str
    support_contact:      str = "cateryatech@proton.me"


# ═══════════════════════════════════════════════════════════════════════════════
#  Role-based access helper (use in FastAPI dependencies)
# ═══════════════════════════════════════════════════════════════════════════════

# Maps: role → set of allowed actions
ROLE_PERMISSIONS: Dict[str, set] = {
    UserRoleEnum.ADMIN.value: {
        "simulate", "audit", "certify", "export", "predict",
        "hitl_approve", "hitl_reject", "dao_create", "dao_vote",
        "dao_execute", "dao_clear_ethics", "dao_admin",
        "pilot_create", "pilot_view", "settings_write",
        "governance_view", "governance_write",
    },
    UserRoleEnum.AUDITOR.value: {
        "simulate", "audit", "certify", "export", "predict",
        "dao_create", "dao_vote",
        "pilot_create", "pilot_view",
        "governance_view",
    },
    UserRoleEnum.VIEWER.value: {
        "export", "predict",
        "pilot_view",
        "governance_view",
    },
}


def check_permission(role: str, action: str) -> bool:
    """
    Returns True if the given role is allowed to perform action.
    Use in FastAPI route dependencies:

        @router.post("/audit")
        async def audit(req: AuditRequestV2):
            if not check_permission(req.user_role, "audit"):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
    """
    return action in ROLE_PERMISSIONS.get(role, set())


def require_permission(role: str, action: str, detail: str = "") -> None:
    """Raises ValueError if role lacks permission (convert to HTTPException in route)."""
    if not check_permission(role, action):
        msg = detail or f"Role '{role}' does not have permission for action '{action}'"
        raise PermissionError(msg)
