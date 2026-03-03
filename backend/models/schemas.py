"""
schemas.py — Pydantic Request & Response Models v2
===================================================
Backward-compatible update.  All new fields carry defaults so
existing API consumers don't break.

New in v2
---------
Simulation:  noise_model, error_rate_threshold, optimization_level,
             error_correction_code, shots
Audit:       custom_bias_threshold, epsilon_dp, toxicity_level,
             escalation_threshold, region_compliance
Certificate: metadata_custom_fields, l2_network, energy_impact
General:     user_role, prediction (pre-sim risk context)

Author : Ary HH <cateryatech@proton.me>
GitHub : https://github.com/cateryatech
License: MIT
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ═══════════════════════════════════════════════════════════════════════════════
#  Enums
# ═══════════════════════════════════════════════════════════════════════════════

class SimTypeEnum(str, Enum):
    QAOA       = "qaoa"
    QUANTUM_NN = "quantum_nn"
    VQE        = "vqe"


class SectorEnum(str, Enum):
    FINANCE    = "finance"
    HEALTHCARE = "healthcare"
    DEFI       = "defi"
    GENERAL    = "general"
    LEGAL      = "legal"
    HR         = "hr"


class TierEnum(str, Enum):
    FREE          = "free"
    BASIC         = "basic"
    PREMIUM       = "premium"
    INSTITUTIONAL = "institutional"


class ExportFormatEnum(str, Enum):
    PDF      = "pdf"
    HTML     = "html"
    JSON     = "json"
    CSV      = "csv"
    MARKDOWN = "markdown"


# ── v2 new enums ──────────────────────────────────────────────────────────────

class NoiseModelEnum(str, Enum):
    NONE               = "none"
    DEPOLARIZING       = "depolarizing"
    AMPLITUDE_DAMPING  = "amplitude_damping"
    PHASE_FLIP         = "phase_flip"
    THERMAL_RELAXATION = "thermal_relaxation"


class OptimisationLevelEnum(int, Enum):
    NO_OPT    = 1   # passthrough — fastest, lowest fidelity
    LIGHT_OPT = 2   # gate cancellation + rotation merging
    HEAVY_OPT = 3   # full synthesis + topology routing


class ErrorCorrectionCodeEnum(str, Enum):
    NONE         = "none"
    REPETITION_3 = "repetition_3"
    STEANE_7     = "steane_7"
    SHOR_9       = "shor_9"
    SURFACE_17   = "surface_17"


class RegionEnum(str, Enum):
    EU     = "EU"
    US     = "US"
    UAE    = "UAE"
    GLOBAL = "GLOBAL"


class UserRoleEnum(str, Enum):
    VIEWER             = "viewer"
    ANALYST            = "analyst"
    AUDITOR            = "auditor"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMIN              = "admin"


class L2NetworkEnum(str, Enum):
    ETHEREUM = "ethereum"
    BASE     = "base"
    OPTIMISM = "optimism"
    ARBITRUM = "arbitrum"
    POLYGON  = "polygon"


# ═══════════════════════════════════════════════════════════════════════════════
#  User schemas (unchanged from v1)
# ═══════════════════════════════════════════════════════════════════════════════

class UserBase(BaseModel):
    email: EmailStr
    name: str


class UserCreate(UserBase):
    password: Optional[str] = None
    auth0_id: Optional[str] = None


class UserResponse(UserBase):
    id: str
    role: str
    tier: TierEnum
    sim_count_month: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════════════════════════
#  Simulation schemas
# ═══════════════════════════════════════════════════════════════════════════════

# ── Sub-param models (same as v1, kept for backwards compat) ──────────────────

class QAOAParams(BaseModel):
    n_qubits:     int   = Field(4,   ge=2, le=20)
    problem_graph: List[List[int]] = [[0, 1], [1, 2], [2, 3]]
    gamma:        float = Field(0.5, ge=0.0, le=6.28)
    beta:         float = Field(0.3, ge=0.0, le=6.28)
    p_layers:     int   = Field(1,   ge=1,   le=5, description="QAOA circuit depth")


class QuantumNNParams(BaseModel):
    n_qubits:   int   = Field(4, ge=2, le=16)
    layers:     int   = Field(2, ge=1, le=10)
    input_data: Optional[List[float]] = None
    activation: str   = "relu"


class VQEParams(BaseModel):
    n_qubits:  int = Field(4, ge=2, le=8)
    molecule:  str = Field("H2", description="H2 | LiH | H2O")
    optimizer: str = Field("adam", description="adam | cobyla | spsa")


# ── Main simulation request (v2) ───────────────────────────────────────────────

class SimulationRequest(BaseModel):
    """
    Unified simulation request.
    All v1 fields remain optional/defaulted — nothing breaks.
    """
    sim_type: SimTypeEnum = SimTypeEnum.QAOA
    sector:   SectorEnum  = SectorEnum.GENERAL

    # Circuit geometry
    n_qubits: int   = Field(4,    ge=2,  le=20)
    gamma:    float = Field(0.5,  ge=0.0, le=6.28)
    beta:     float = Field(0.3,  ge=0.0, le=6.28)
    p_layers: int   = Field(1,    ge=1,  le=5)
    molecule: str   = Field("H2", description="VQE molecule: H2 | LiH | H2O")
    layers:   int   = Field(2,    ge=1,  le=10)

    # ── v2 additions ──────────────────────────────────────────────────────
    noise_model:           NoiseModelEnum          = NoiseModelEnum.NONE
    error_rate_threshold:  float                   = Field(
        0.01, ge=0.0, le=1.0,
        description="Maximum tolerable error rate before a warning is emitted",
    )
    optimization_level:    OptimisationLevelEnum   = OptimisationLevelEnum.NO_OPT
    error_correction_code: ErrorCorrectionCodeEnum = ErrorCorrectionCodeEnum.NONE
    shots:                 int                     = Field(
        1024, ge=100, le=100_000,
        description="Number of measurement shots for result sampling",
    )
    user_role: UserRoleEnum = UserRoleEnum.ANALYST

    @field_validator("error_rate_threshold")
    @classmethod
    def validate_error_rate(cls, v: float) -> float:
        if v > 0.15:
            raise ValueError(
                "error_rate_threshold > 0.15 is above the fault-tolerant threshold for all known codes. "
                "Did you mean to enable error correction?"
            )
        return v

    @field_validator("optimization_level", mode="before")
    @classmethod
    def coerce_opt_level(cls, v):
        # Accept plain ints (1/2/3) as well as enum members
        return int(v) if isinstance(v, (int, float)) else v


class SimulationResponse(BaseModel):
    """Full simulation result — v2 fields are Optional for backwards compat."""
    id:                    str
    sim_type:              str
    n_qubits:              int
    fidelity:              float
    entanglement_entropy:  float
    expectation_values:    List[float]
    state_probabilities:   List[float]
    execution_time_ms:     float

    # v2
    noise_model:         str   = "none"
    error_rate:          float = 0.0
    gate_fidelity:       float = 1.0
    optimization_level:  int   = 1
    shots:               int   = 1024
    raw_counts:          Dict[str, int]  = {}
    error_correction:    Optional[Dict]  = None
    green_metrics:       Optional[Dict]  = None
    qasm_circuit:        Optional[str]   = None
    mode:                str   = "mock"
    metadata:            Dict[str, Any]  = {}


# ═══════════════════════════════════════════════════════════════════════════════
#  Audit schemas
# ═══════════════════════════════════════════════════════════════════════════════

class BiasMetrics(BaseModel):
    demographic_parity:  float
    equalized_odds:      float
    calibration:         float
    individual_fairness: float
    group_fairness:      float
    disparate_impact:    float
    bias_detected:       bool
    affected_groups:     List[str] = []


class PrivacyMetrics(BaseModel):
    k_anonymity:                   int
    l_diversity:                   float
    differential_privacy_epsilon:  float
    data_minimization_score:       float
    privacy_risk:                  str
    gdpr_compliant:                bool
    hipaa_compliant:               bool


class ComplianceMetrics(BaseModel):
    eu_ai_act_risk_level:  str
    eu_ai_act_compliant:   bool
    gdpr_compliant:        bool
    nist_ai_rmf_score:     float
    transparency_score:    float
    accountability_score:  float
    human_oversight:       bool
    required_actions:      List[str] = []


class AuditRequest(BaseModel):
    """
    Audit request — v2 adds custom thresholds and differential privacy ε.
    All new fields default so existing clients don't break.
    """
    simulation_id: str
    sector:        SectorEnum = SectorEnum.GENERAL

    # ── v2 additions ──────────────────────────────────────────────────────
    custom_bias_threshold: float = Field(
        0.80, ge=0.50, le=1.00,
        description=(
            "Fairness threshold for disparate impact (4/5 rule default = 0.80). "
            "Higher values are stricter — e.g. 0.90 for healthcare."
        ),
    )
    epsilon_dp: float = Field(
        0.50, ge=0.01, le=10.0,
        description=(
            "Differential privacy epsilon. Smaller = stronger privacy. "
            "Typical values: 0.1 (very strong) to 1.0 (standard)."
        ),
    )
    toxicity_level: float = Field(
        0.00, ge=0.0, le=1.0,
        description="Known toxicity level of input/training data (0 = clean, 1 = highly toxic).",
    )
    escalation_threshold: float = Field(
        0.70, ge=0.0, le=1.0,
        description="Overall risk score above which escalation_required=True in the prediction.",
    )
    region_compliance: RegionEnum = Field(
        RegionEnum.EU,
        description="Regulatory region — affects compliance scoring (EU = strictest).",
    )
    user_role: UserRoleEnum = UserRoleEnum.ANALYST

    @field_validator("epsilon_dp")
    @classmethod
    def warn_weak_privacy(cls, v: float) -> float:
        if v > 2.0:
            # Don't raise — just let the audit flag it
            pass
        return v


class AuditReportResponse(BaseModel):
    """Full audit report — prediction field carries the pre-sim risk context."""
    audit_id:       str
    simulation_id:  str
    sector:         str
    timestamp:      str
    overall_score:  float
    risk_level:     str
    bias:           BiasMetrics
    privacy:        PrivacyMetrics
    compliance:     ComplianceMetrics
    recommendations: List[str]   = []
    explainability:  Dict[str, Any] = {}
    audit_hash:     str

    # v2
    green_metrics:  Optional[Dict] = None
    prediction:     Optional[Dict] = None   # EthicalRiskPrediction.to_dict()


# ═══════════════════════════════════════════════════════════════════════════════
#  Certificate schemas
# ═══════════════════════════════════════════════════════════════════════════════

class CertifyRequest(BaseModel):
    audit_id: str

    # v2
    metadata_custom_fields: Dict[str, Any] = Field(
        default_factory=dict,
        description="Extra key-value pairs to embed in the NFT metadata URI.",
    )
    l2_network: L2NetworkEnum = Field(
        L2NetworkEnum.ETHEREUM,
        description="EVM network for NFT minting (Ethereum mainnet, Base, Optimism, etc.).",
    )
    energy_impact: bool = Field(
        True,
        description="Include green_metrics CO₂ data in NFT metadata.",
    )
    recipient_address: Optional[str] = Field(
        None,
        description="Ethereum address to receive the NFT (defaults to connected wallet).",
    )


class CertificateResponse(BaseModel):
    certificate_id: str
    audit_id:       str
    token_id:       int
    tx_hash:        str
    recipient:      str
    network:        str
    grade:          str
    score:          float
    metadata_uri:   str
    verify_url:     str

    # v2
    energy_impact_gco2: Optional[float] = None
    ipfs_cid:           Optional[str]   = None
    l2_bridge_url:      Optional[str]   = None


# ═══════════════════════════════════════════════════════════════════════════════
#  Export schemas
# ═══════════════════════════════════════════════════════════════════════════════

class ExportRequest(BaseModel):
    audit_id:            str
    format:              ExportFormatEnum = ExportFormatEnum.JSON
    include_simulation:  bool = True
    include_certificate: bool = False
    language:            str  = "en"


# ═══════════════════════════════════════════════════════════════════════════════
#  Pipeline schemas
# ═══════════════════════════════════════════════════════════════════════════════

class PipelineRequest(BaseModel):
    """
    Runs: predict → simulate → audit → (optionally certify + export)
    All new v2 params exposed here too.
    """
    sim_type:  SimTypeEnum = SimTypeEnum.QAOA
    n_qubits:  int         = Field(4, ge=2, le=20)
    sector:    SectorEnum  = SectorEnum.GENERAL
    params:    Dict[str, Any] = {}
    auto_certify:   bool = False
    export_formats: List[ExportFormatEnum] = [ExportFormatEnum.JSON]

    # v2 sim params
    noise_model:           NoiseModelEnum          = NoiseModelEnum.NONE
    error_rate_threshold:  float                   = Field(0.01, ge=0.0, le=0.15)
    optimization_level:    OptimisationLevelEnum   = OptimisationLevelEnum.NO_OPT
    error_correction_code: ErrorCorrectionCodeEnum = ErrorCorrectionCodeEnum.NONE
    shots:                 int                     = Field(1024, ge=100, le=100_000)

    # v2 audit params
    custom_bias_threshold: float      = Field(0.80, ge=0.50, le=1.00)
    epsilon_dp:            float      = Field(0.50, ge=0.01, le=10.0)
    toxicity_level:        float      = Field(0.00, ge=0.00, le=1.00)
    escalation_threshold:  float      = Field(0.70, ge=0.00, le=1.00)
    region_compliance:     RegionEnum = RegionEnum.EU

    # v2 general
    user_role: UserRoleEnum = UserRoleEnum.ANALYST
    predict_risks_first: bool = True    # run ML prediction before simulation

    # v2 certification
    l2_network:             L2NetworkEnum   = L2NetworkEnum.ETHEREUM
    metadata_custom_fields: Dict[str, Any]  = {}
    energy_impact:          bool            = True


class PipelineStatus(BaseModel):
    pipeline_id:      str
    status:           str           # queued | running | completed | failed
    current_step:     str
    steps_completed:  List[str] = []
    result:           Optional[Dict] = None
    error:            Optional[str]  = None
    created_at:       str
    updated_at:       str


# ═══════════════════════════════════════════════════════════════════════════════
#  Prediction schemas (new in v2)
# ═══════════════════════════════════════════════════════════════════════════════

class PredictionRequest(BaseModel):
    sim_type:              SimTypeEnum = SimTypeEnum.QAOA
    n_qubits:              int         = Field(4, ge=2, le=20)
    sector:                SectorEnum  = SectorEnum.GENERAL
    region:                RegionEnum  = RegionEnum.EU
    custom_bias_threshold: float       = Field(0.80, ge=0.50, le=1.00)
    epsilon_dp:            float       = Field(0.50, ge=0.01, le=10.0)
    toxicity_level:        float       = Field(0.00, ge=0.00, le=1.00)
    escalation_threshold:  float       = Field(0.70, ge=0.00, le=1.00)
    use_llm:               bool        = Field(
        False, description="Attach Groq/OpenRouter LLM explanation (adds ~300ms)"
    )


class PredictionResponse(BaseModel):
    sim_type:                  str
    n_qubits:                  int
    sector:                    str
    region:                    str
    bias_risk:                 float
    privacy_risk:              float
    compliance_risk:           float
    toxicity_risk:             float
    overall_risk:              float
    risk_level:                str
    predicted_issues:          List[str]
    predicted_failing_metrics: List[str]
    pre_sim_recommendations:   List[str]
    prediction_confidence:     float
    prediction_method:         str
    llm_explanation:           Optional[str] = None
    escalation_required:       bool
    prediction_time_ms:        float
    cached:                    bool
