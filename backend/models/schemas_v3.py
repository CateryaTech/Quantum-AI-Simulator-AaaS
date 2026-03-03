"""
schemas_v3.py — Pydantic Schema Additions for Governance Features
=================================================================
Adds to the existing schemas.py (v2):
  - UserRoleEnum  (admin / auditor / viewer)
  - EscalationThreshold in all relevant request models
  - DAO proposal & vote schemas
  - Governance dashboard event schemas
  - Pilot program schemas

Author : Ary HH <cateryatech@proton.me>
License: MIT

MERGE INSTRUCTIONS
------------------
Copy the enums and models below into your existing backend/models/schemas.py.
Everything is additive — no existing fields are removed.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ═══════════════════════════════════════════════════════════════════════════════
#  New Enums (add to existing schemas.py)
# ═══════════════════════════════════════════════════════════════════════════════

class UserRoleEnum(str, Enum):
    """
    Platform role — controls UI permissions and API rate limits.
      - viewer:             read-only access (free tier)
      - analyst:            run simulations, view audits
      - auditor:            approve HITL requests, view governance
      - compliance_officer: full audit + policy read access
      - admin:              full access including policy writes, DAO voting
    """
    VIEWER             = "viewer"
    ANALYST            = "analyst"
    AUDITOR            = "auditor"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMIN              = "admin"


class ProposalCategoryEnum(str, Enum):
    FEATURE          = "Feature"
    PARAMETER_UPDATE = "ParameterUpdate"
    ETHICS_POLICY    = "EthicsPolicy"
    FEE_STRUCTURE    = "FeeStructure"
    EMERGENCY        = "Emergency"


class ProposalStateEnum(str, Enum):
    PENDING   = "Pending"
    ACTIVE    = "Active"
    QUEUED    = "Queued"
    EXECUTED  = "Executed"
    REJECTED  = "Rejected"
    CANCELLED = "Cancelled"


class VoteChoiceEnum(str, Enum):
    FOR     = "for"
    AGAINST = "against"
    ABSTAIN = "abstain"


# ═══════════════════════════════════════════════════════════════════════════════
#  Mixin — add these fields to existing SimulationRequest & AuditRequest
# ═══════════════════════════════════════════════════════════════════════════════

class GovernanceMixin(BaseModel):
    """
    Governance parameters — merge into SimulationRequest and AuditRequest.
    Fully optional with safe defaults so existing callers are unaffected.
    """
    user_role: UserRoleEnum = Field(
        UserRoleEnum.ANALYST,
        description=(
            "Role of the requesting user. "
            "Admin can override thresholds; viewer is read-only. "
            "Defaults to 'analyst' so existing API consumers don't break."
        ),
    )
    escalation_threshold: float = Field(
        0.70,
        ge=0.0,
        le=1.0,
        description=(
            "Overall ethical risk score above which the request is automatically "
            "escalated for human review. Range [0, 1]. Default 0.70. "
            "Set lower (e.g. 0.50) for high-stakes sectors like healthcare."
        ),
    )

    @field_validator("escalation_threshold")
    @classmethod
    def validate_escalation(cls, v: float) -> float:
        if v < 0.30:
            raise ValueError(
                "escalation_threshold below 0.30 would flag nearly everything — "
                "did you mean a value closer to 0.70?"
            )
        return v


# ═══════════════════════════════════════════════════════════════════════════════
#  DAO Schemas
# ═══════════════════════════════════════════════════════════════════════════════

class CreateProposalRequest(BaseModel):
    """POST /api/v1/dao/proposals"""
    title:               str   = Field(..., min_length=5, max_length=120)
    description:         str   = Field(..., min_length=20, max_length=5000)
    category:            ProposalCategoryEnum = ProposalCategoryEnum.FEATURE
    ethics_impact_score: int   = Field(75, ge=0,   le=100,
                                       description="Council-assessed ethics impact 0–100. <60 triggers HITL review.")
    target_address:      str   = Field("0x0000000000000000000000000000000000000000",
                                       description="Contract to call on execution (0x0 for off-chain)")
    calldata_hex:        str   = Field("0x", description="ABI-encoded calldata (0x for off-chain proposals)")

    @field_validator("target_address")
    @classmethod
    def validate_address(cls, v: str) -> str:
        if not v.startswith("0x") or len(v) not in (42, 2):
            raise ValueError("Invalid Ethereum address — must be 0x + 40 hex chars or 0x0")
        return v.lower()


class ProposalResponse(BaseModel):
    id:                  int
    title:               str
    description:         str
    category:            str
    proposer:            str
    ethics_impact_score: int
    state:               str
    votes_for:           int
    votes_against:       int
    votes_abstain:       int
    total_votes:         int
    quorum:              int
    quorum_reached:      bool
    requires_hitl:       bool
    hitl_approved:       bool
    ipfs_hash:           str
    created_at:          str
    voting_ends_at:      str
    execution_available_at: Optional[str] = None
    tx_hash:             Optional[str]    = None
    on_chain:            bool


class CastVoteRequest(BaseModel):
    """POST /api/v1/dao/proposals/{id}/vote"""
    voter_address:  str            = Field(..., description="Ethereum address of voter")
    choice:         VoteChoiceEnum = Field(..., description="for / against / abstain")
    token_balance:  int            = Field(100, ge=1, le=1_000_000,
                                           description="QE governance token balance (display units)")


class VoteResponse(BaseModel):
    proposal_id: int
    voter:       str
    choice:      str
    weight:      int
    tx_hash:     Optional[str]
    timestamp:   str


class HITLApprovalRequest(BaseModel):
    """POST /api/v1/dao/proposals/{id}/approve-hitl"""
    approver_address: str = Field(..., description="Ethics council member address")


class DAOStatsResponse(BaseModel):
    total_proposals:    int
    active_proposals:   int
    executed_proposals: int
    total_voters:       int
    quorum_tokens:      int
    contract_address:   str
    chain:              str
    on_chain:           bool


# ═══════════════════════════════════════════════════════════════════════════════
#  Governance Dashboard Schemas
# ═══════════════════════════════════════════════════════════════════════════════

class HITLApprovalItem(BaseModel):
    id:           str
    type:         str     # Deployment / Audit / Parameter / Certificate
    subject:      str
    sector:       str
    risk_level:   str     # LOW / MEDIUM / HIGH / CRITICAL
    requested_by: str
    requested_at: str
    reason:       str


class ApproveHITLRequest(BaseModel):
    """POST /api/v1/governance/hitl/{id}/approve"""
    reviewer_note: Optional[str] = None
    user_role:     UserRoleEnum  = UserRoleEnum.AUDITOR


class AgentStatusItem(BaseModel):
    name:        str
    status:      str        # running / paused / error
    last_task:   str
    cpu_pct:     float
    memory_pct:  float
    tasks_today: int
    error_count: int


class AIBOMItem(BaseModel):
    component:    str
    version:      str
    type:         str
    license:      str
    ethical_risk: str     # LOW / MEDIUM / HIGH
    approved:     bool
    notes:        str


class PolicyUpdateRequest(BaseModel):
    """PATCH /api/v1/governance/policy"""
    escalation_threshold:    Optional[float] = Field(None, ge=0.30, le=1.00)
    custom_bias_threshold:   Optional[float] = Field(None, ge=0.50, le=1.00)
    epsilon_dp:              Optional[float] = Field(None, ge=0.01, le=2.00)
    max_qubits_free:         Optional[int]   = Field(None, ge=2, le=8)
    max_qubits_premium:      Optional[int]   = Field(None, ge=4, le=16)
    max_qubits_institutional:Optional[int]   = Field(None, ge=8, le=20)
    auto_certify_above:      Optional[int]   = Field(None, ge=50, le=100)
    human_review_sectors:    Optional[List[str]] = None
    updated_by:              str = "admin"
    updated_at:              str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# ═══════════════════════════════════════════════════════════════════════════════
#  Pilot Program Schemas
# ═══════════════════════════════════════════════════════════════════════════════

class PilotLaunchRequest(BaseModel):
    """POST /api/v1/pilot/launch"""
    org_name:           str = Field(..., min_length=2, max_length=120)
    email:              str = Field(..., description="Contact email")
    sector:             str
    region:             str = "EU"
    org_size:           str = "11–50"
    duration_days:      int = Field(30, ge=14, le=180)
    use_cases:          List[str]
    regulations:        List[str]
    custom_bias_threshold: float = 0.80
    epsilon_dp:         float   = 0.50
    sdk_preference:     str     = "Python SDK"
    kpis: Dict[str, Any] = Field(default_factory=dict)


class PilotStatusResponse(BaseModel):
    pilot_id:       str
    org_name:       str
    sector:         str
    region:         str
    start_date:     str
    end_date:       str
    days_remaining: int
    api_key:        str
    rate_limits:    Dict[str, int]
    kpis:           Dict[str, Any]
    actual:         Dict[str, Any]
    status:         str    # active / completed / cancelled


class ROIDataResponse(BaseModel):
    pilot_id:            str
    org_name:            str
    simulations_run:     int
    audit_pass_rate:     float
    co2_per_audit_g:     float
    roi_pct:             float
    cost_saved_usd:      float
    bias_issues_caught:  int
    certs_minted:        int
    weekly_runs:         List[int]
    audit_scores:        List[float]
    recommendations:     List[str]
