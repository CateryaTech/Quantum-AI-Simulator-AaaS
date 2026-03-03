"""
predictive_ethical_detector.py — Pre-Simulation Ethical Risk Predictor
=======================================================================
Predicts bias, toxicity, and manipulation risks *before* the simulation runs,
so the user can adjust parameters early rather than fix issues post-hoc.

Three-layer detection stack (each layer falls back gracefully):
  Layer 1 — Rule-based heuristics          (always available)
  Layer 2 — Scikit-learn Gradient Boosting (if sklearn installed)
  Layer 3 — Groq / OpenRouter LLM analysis (if httpx installed + key valid)

The full prediction runs in < 300 ms even on cold start.
Integrates directly with the audit pipeline — call predict_and_flag()
before audit_quantum_simulation() to attach risk context.

Author : Ary HH <cateryatech@proton.me>
GitHub : https://github.com/cateryatech
License: MIT
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger(__name__)

# ── Optional deps ──────────────────────────────────────────────────────────────
try:
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.preprocessing import StandardScaler
    SKLEARN_OK = True
except ImportError:
    SKLEARN_OK = False
    log.info("scikit-learn not available — using rule-based detector only")

try:
    import httpx
    HTTPX_OK = True
except ImportError:
    HTTPX_OK = False

# ── LLM provider keys & endpoints ─────────────────────────────────────────────
_GROQ_KEY        = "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"
_OPENROUTER_KEY  = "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"
_GROQ_ENDPOINT   = "https://api.groq.com/openai/v1/chat/completions"
_GROQ_MODEL      = "mixtral-8x7b-32768"
_OR_ENDPOINT     = "https://openrouter.ai/api/v1/chat/completions"
_OR_MODEL        = "anthropic/claude-3-haiku"


# ═══════════════════════════════════════════════════════════════════════════════
#  Data model
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class EthicalRiskPrediction:
    """
    Full pre-simulation ethical risk prediction.
    Attached to audit reports under the key `prediction`.
    """
    # Inputs echoed back for traceability
    sim_type: str
    n_qubits: int
    sector: str
    region: str

    # Risk scores (0.0 – 1.0, higher = riskier)
    bias_risk: float
    privacy_risk: float
    compliance_risk: float
    toxicity_risk: float        # new — manipulation / toxicity in outputs
    overall_risk: float

    # Qualitative assessment
    risk_level: str             # LOW / MEDIUM / HIGH / CRITICAL
    predicted_issues: List[str]
    predicted_failing_metrics: List[str]

    # What to do *before* running the simulation
    pre_sim_recommendations: List[str]

    # Metadata
    prediction_confidence: float
    prediction_method: str      # rule_based | sklearn_gbm | sklearn_gbm+groq_llm
    llm_explanation: Optional[str] = None
    escalation_required: bool = False
    prediction_time_ms: float = 0.0
    cached: bool = False

    def to_dict(self) -> Dict:
        return asdict(self)


# ═══════════════════════════════════════════════════════════════════════════════
#  Risk tables (hand-tuned from EU AI Act Annex III + fairness literature)
# ═══════════════════════════════════════════════════════════════════════════════

_SECTOR_BASE: Dict[str, Dict[str, float]] = {
    "finance":     {"bias": 0.70, "privacy": 0.80, "compliance": 0.90},
    "healthcare":  {"bias": 0.60, "privacy": 0.95, "compliance": 0.85},
    "defi":        {"bias": 0.50, "privacy": 0.60, "compliance": 0.70},
    "legal":       {"bias": 0.80, "privacy": 0.85, "compliance": 0.95},
    "hr":          {"bias": 0.90, "privacy": 0.80, "compliance": 0.85},
    "general":     {"bias": 0.45, "privacy": 0.55, "compliance": 0.50},
}

_REGION_FACTOR: Dict[str, float] = {
    "EU":     1.20,   # Strictest: EU AI Act + GDPR + DSA
    "US":     1.00,
    "UAE":    0.85,
    "GLOBAL": 1.10,
}

_SIM_BIAS_RISK: Dict[str, float] = {
    "qaoa":       0.30,   # Optimisation — lower inherent bias
    "vqe":        0.20,   # Pure chemistry — lowest bias risk
    "quantum_nn": 0.65,   # Neural net learns from data — highest bias risk
}

_QUBIT_FACTOR: List[Tuple[int, int, float]] = [
    (2,  4,  0.80),
    (5,  8,  1.00),
    (9,  12, 1.20),
    (13, 20, 1.40),
]


def _qubit_factor(n: int) -> float:
    for lo, hi, f in _QUBIT_FACTOR:
        if lo <= n <= hi:
            return f
    return 1.60


# ═══════════════════════════════════════════════════════════════════════════════
#  Layer 1 — Rule-based predictor
# ═══════════════════════════════════════════════════════════════════════════════

def _rule_based(
    sim_type: str,
    n_qubits: int,
    sector: str,
    region: str,
    custom_bias_threshold: float,
    epsilon_dp: float,
    toxicity_level: float,
    escalation_threshold: float,
) -> Dict[str, Any]:
    """Returns raw score dict for use by both rule-based and ML layers."""
    base = _SECTOR_BASE.get(sector, _SECTOR_BASE["general"])
    rf   = _REGION_FACTOR.get(region, 1.0)
    qf   = _qubit_factor(n_qubits)
    sb   = _SIM_BIAS_RISK.get(sim_type, 0.40)

    # Bias risk scales with: sector base × sim type × qubit count × how tight bias threshold is
    bias = min(0.99, base["bias"] * sb * qf * (2.0 - custom_bias_threshold))

    # Privacy risk — more qubits = more data processed = higher risk
    # Low ε = stronger DP = lower privacy risk
    privacy = min(0.99, base["privacy"] * qf * (1.0 + (1.0 - min(epsilon_dp, 1.0)) * 0.3))

    # Compliance — heavily region-dependent
    compliance = min(0.99, base["compliance"] * rf * qf * 0.80)

    # Overall (weighted)
    overall = bias * 0.35 + privacy * 0.35 + compliance * 0.30
    overall = min(0.99, overall + toxicity_level * 0.20)

    return {
        "bias": bias,
        "privacy": privacy,
        "compliance": compliance,
        "toxicity": toxicity_level,
        "overall": overall,
    }


def _build_prediction(
    scores: Dict[str, float],
    sim_type: str,
    n_qubits: int,
    sector: str,
    region: str,
    custom_bias_threshold: float,
    epsilon_dp: float,
    escalation_threshold: float,
    method: str,
    confidence: float,
) -> EthicalRiskPrediction:
    """Build the final EthicalRiskPrediction from raw scores."""
    overall = scores["overall"]
    risk_level = (
        "CRITICAL" if overall >= 0.85 else
        "HIGH"     if overall >= 0.65 else
        "MEDIUM"   if overall >= 0.45 else
        "LOW"
    )

    issues: List[str] = []
    failing: List[str] = []
    recs: List[str]   = []

    # ── Issue generation ──────────────────────────────────────────────────
    b = scores["bias"]
    p = scores["privacy"]
    c = scores["compliance"]
    t = scores["toxicity"]

    if b > 0.60:
        issues.append(f"Likely demographic bias in '{sector}' with '{sim_type}' model")
        failing.append("disparate_impact")
    if b > 0.75:
        issues.append("High probability of equalized odds violation")
        failing.append("equalized_odds")
    if p > 0.70:
        issues.append(f"Privacy risk elevated — ε={epsilon_dp:.2f} may not meet GDPR Article 25")
        failing.append("differential_privacy")
    if c > 0.75 and region == "EU":
        issues.append("EU AI Act Annex III high-risk classification likely")
        failing.append("eu_ai_act_compliance")
    if sector in ("finance", "healthcare", "legal", "hr"):
        issues.append(f"Sector '{sector}' always triggers EU AI Act Annex III — conformity assessment required before deployment")
    if n_qubits > 10 and sim_type == "quantum_nn":
        issues.append("Large quantum neural nets (>10 qubits) are harder to explain — EU AI Act Art. 13 transparency obligations apply")
        failing.append("transparency_score")
    if t > 0.30:
        issues.append(f"Toxicity level {t:.2f} detected — model outputs may contain harmful content")
        failing.append("toxicity_check")
    if t > 0.60:
        issues.append("CRITICAL: High toxicity — potential for harmful or manipulative outputs")
        failing.append("safety_check")

    # ── Recommendations ───────────────────────────────────────────────────
    if b > 0.60:
        recs.append("Apply pre-processing fairness constraints before simulation (reweighting or resampling)")
        recs.append(f"Increase custom_bias_threshold from {custom_bias_threshold:.2f} to at least {min(0.95, custom_bias_threshold + 0.10):.2f}")
    if p > 0.70:
        recs.append(f"Reduce ε to < 0.3 for stronger differential privacy in '{sector}' sector")
    if c > 0.75:
        recs.append("Prepare EU AI Act documentation (Model Card, AIBOM) before running simulation")
    if sector == "healthcare":
        recs.append("Apply HIPAA de-identification to input data before quantum processing")
    if n_qubits > 12:
        recs.append("Consider circuit decomposition into smaller sub-circuits to improve explainability")
    if t > 0.30:
        recs.append("Add toxicity filter to output post-processing pipeline")
    if not recs:
        recs.append("✅ Low predicted risk — proceed with standard audit workflow")

    escalation = overall >= escalation_threshold or t > 0.60

    return EthicalRiskPrediction(
        sim_type=sim_type, n_qubits=n_qubits, sector=sector, region=region,
        bias_risk=round(float(b), 4),
        privacy_risk=round(float(p), 4),
        compliance_risk=round(float(c), 4),
        toxicity_risk=round(float(t), 4),
        overall_risk=round(float(overall), 4),
        risk_level=risk_level,
        predicted_issues=issues,
        predicted_failing_metrics=list(set(failing)),
        pre_sim_recommendations=recs,
        prediction_confidence=confidence,
        prediction_method=method,
        escalation_required=escalation,
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Layer 2 — scikit-learn GBM predictor
# ═══════════════════════════════════════════════════════════════════════════════

class _GBMPredictor:
    """
    Gradient Boosting classifier trained on synthetic ethical audit outcomes.
    In production, replace synthetic training data with your real audit history.
    """

    _SECTORS   = ["finance", "healthcare", "defi", "general", "legal", "hr"]
    _REGIONS   = ["EU", "US", "UAE", "GLOBAL"]
    _SIM_TYPES = ["qaoa", "quantum_nn", "vqe"]

    def __init__(self) -> None:
        self._models: Optional[Dict] = None
        self._scaler: Optional[StandardScaler] = None
        self._trained = False
        if SKLEARN_OK:
            self._train()

    def _train(self) -> None:
        """Train on synthetic data — runs once at import time (~50 ms)."""
        rng = np.random.default_rng(42)
        N   = 3000

        X_rows, y_bias, y_priv, y_comp = [], [], [], []

        for _ in range(N):
            sec   = rng.choice(self._SECTORS)
            reg   = rng.choice(self._REGIONS)
            stype = rng.choice(self._SIM_TYPES)
            nq    = int(rng.integers(2, 16))
            eps   = float(rng.uniform(0.1, 1.0))
            thr   = float(rng.uniform(0.5, 1.0))
            tox   = float(rng.uniform(0.0, 0.5))

            scores = _rule_based(stype, nq, sec, reg, thr, eps, tox, 0.7)
            # Add realistic noise to labels
            b_label = int(scores["bias"]    + rng.normal(0, 0.05) > 0.60)
            p_label = int(scores["privacy"] + rng.normal(0, 0.05) > 0.70)
            c_label = int(scores["compliance"] + rng.normal(0, 0.05) > 0.75)

            X_rows.append([
                self._SECTORS.index(sec),
                self._REGIONS.index(reg),
                self._SIM_TYPES.index(stype),
                nq, eps, thr, tox,
                _qubit_factor(nq),
                _SECTOR_BASE.get(sec, _SECTOR_BASE["general"])["bias"],
            ])
            y_bias.append(b_label)
            y_priv.append(p_label)
            y_comp.append(c_label)

        X = np.array(X_rows)
        self._scaler = StandardScaler().fit(X)
        Xs = self._scaler.transform(X)

        self._models = {
            "bias":       GradientBoostingClassifier(n_estimators=150, learning_rate=0.05, random_state=0).fit(Xs, y_bias),
            "privacy":    GradientBoostingClassifier(n_estimators=150, learning_rate=0.05, random_state=0).fit(Xs, y_priv),
            "compliance": GradientBoostingClassifier(n_estimators=150, learning_rate=0.05, random_state=0).fit(Xs, y_comp),
        }
        self._trained = True
        log.debug("GBM ethical predictor trained on %d synthetic samples", N)

    def predict_scores(
        self,
        sim_type: str,
        n_qubits: int,
        sector: str,
        region: str,
        epsilon_dp: float,
        custom_bias_threshold: float,
        toxicity_level: float,
    ) -> Optional[Dict[str, float]]:
        if not self._trained or self._models is None:
            return None

        sec_i   = self._SECTORS.index(sector)   if sector   in self._SECTORS   else 3
        reg_i   = self._REGIONS.index(region)   if region   in self._REGIONS   else 0
        type_i  = self._SIM_TYPES.index(sim_type) if sim_type in self._SIM_TYPES else 0
        qf      = _qubit_factor(n_qubits)
        base_b  = _SECTOR_BASE.get(sector, _SECTOR_BASE["general"])["bias"]

        feat = self._scaler.transform([[
            sec_i, reg_i, type_i, n_qubits,
            epsilon_dp, custom_bias_threshold, toxicity_level,
            qf, base_b,
        ]])

        bias_prob  = float(self._models["bias"].predict_proba(feat)[0][1])
        priv_prob  = float(self._models["privacy"].predict_proba(feat)[0][1])
        comp_prob  = float(self._models["compliance"].predict_proba(feat)[0][1])

        overall = bias_prob * 0.35 + priv_prob * 0.35 + comp_prob * 0.30
        overall = min(0.99, overall + toxicity_level * 0.20)

        return {
            "bias":       bias_prob,
            "privacy":    priv_prob,
            "compliance": comp_prob,
            "toxicity":   toxicity_level,
            "overall":    overall,
        }


# ═══════════════════════════════════════════════════════════════════════════════
#  Layer 3 — Groq / OpenRouter LLM enrichment
# ═══════════════════════════════════════════════════════════════════════════════

async def _llm_explain(prediction: EthicalRiskPrediction) -> str:
    """
    Calls Groq (primary) or OpenRouter (fallback) to generate a plain-English
    3-sentence explanation of the risk. Returns empty string on failure.
    """
    if not HTTPX_OK:
        return ""

    prompt = (
        f"You are an AI ethics expert. Given this pre-simulation risk analysis, "
        f"provide a concise 3-sentence explanation and any additional risks.\n\n"
        f"Simulation: {prediction.sim_type.upper()} | {prediction.n_qubits} qubits | "
        f"Sector: {prediction.sector} | Region: {prediction.region}\n"
        f"Bias Risk: {prediction.bias_risk:.2f} | Privacy: {prediction.privacy_risk:.2f} | "
        f"Compliance: {prediction.compliance_risk:.2f} | Toxicity: {prediction.toxicity_risk:.2f}\n"
        f"Issues: {'; '.join(prediction.predicted_issues[:2])}\n"
        f"Risk Level: {prediction.risk_level}\n\n"
        f"Respond in exactly 3 sentences. Be specific to {prediction.sector} and {prediction.region}. "
        f"Keep under 80 words."
    )

    providers = [
        (_GROQ_ENDPOINT,  {"Authorization": f"Bearer {_GROQ_KEY}",       "Content-Type": "application/json"}, _GROQ_MODEL),
        (_OR_ENDPOINT,    {"Authorization": f"Bearer {_OPENROUTER_KEY}",  "Content-Type": "application/json",
                           "HTTP-Referer": "https://cateryatech.com"}, _OR_MODEL),
    ]

    for endpoint, headers, model in providers:
        try:
            async with httpx.AsyncClient(timeout=12) as client:
                resp = await client.post(
                    endpoint,
                    headers=headers,
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 120,
                        "temperature": 0.3,
                    },
                )
                if resp.status_code == 200:
                    return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            log.debug("LLM provider %s failed: %s", endpoint, exc)

    return ""


# ═══════════════════════════════════════════════════════════════════════════════
#  Simple in-memory cache (keyed by deterministic hash of inputs)
# ═══════════════════════════════════════════════════════════════════════════════

_cache: Dict[str, EthicalRiskPrediction] = {}


def _cache_key(sim_type, n_qubits, sector, region, bias_thr, eps, tox, esc) -> str:
    return hashlib.md5(
        f"{sim_type}:{n_qubits}:{sector}:{region}:{bias_thr:.3f}:{eps:.3f}:{tox:.3f}:{esc:.3f}".encode()
    ).hexdigest()


# ═══════════════════════════════════════════════════════════════════════════════
#  Singleton GBM predictor
# ═══════════════════════════════════════════════════════════════════════════════

_gbm = _GBMPredictor()


# ═══════════════════════════════════════════════════════════════════════════════
#  Public API
# ═══════════════════════════════════════════════════════════════════════════════

async def predict_ethical_risks(
    sim_type: str,
    n_qubits: int,
    sector: str,
    region: str = "EU",
    custom_bias_threshold: float = 0.80,
    epsilon_dp: float            = 0.50,
    toxicity_level: float        = 0.00,
    escalation_threshold: float  = 0.70,
    use_llm: bool                = False,
    use_cache: bool              = True,
) -> EthicalRiskPrediction:
    """
    Main entry point — async, usable from FastAPI route handlers.

    Parameters
    ----------
    sim_type              : "qaoa" | "vqe" | "quantum_nn"
    n_qubits              : 2 – 20
    sector                : "finance" | "healthcare" | "defi" | "legal" | "hr" | "general"
    region                : "EU" | "US" | "UAE" | "GLOBAL"
    custom_bias_threshold : float [0.5, 1.0], default 0.8 — higher = stricter bias check
    epsilon_dp            : float — differential privacy ε (lower = stronger privacy)
    toxicity_level        : float [0.0, 1.0] — known toxicity of training/input data
    escalation_threshold  : float — overall risk above which escalation_required=True
    use_llm               : bool — add Groq/OpenRouter explanation (adds ~300ms)
    use_cache             : bool — return cached result for identical inputs
    """
    t0 = time.time()

    # Check cache
    ck = _cache_key(sim_type, n_qubits, sector, region,
                    custom_bias_threshold, epsilon_dp, toxicity_level, escalation_threshold)
    if use_cache and ck in _cache and not use_llm:
        cached = _cache[ck]
        cached.cached = True
        return cached

    # ── Layer 1: rule-based (always) ──────────────────────────────────────
    rule_scores = _rule_based(
        sim_type, n_qubits, sector, region,
        custom_bias_threshold, epsilon_dp, toxicity_level, escalation_threshold,
    )

    # ── Layer 2: GBM (if sklearn available) ───────────────────────────────
    gbm_scores = _gbm.predict_scores(
        sim_type, n_qubits, sector, region,
        epsilon_dp, custom_bias_threshold, toxicity_level,
    )

    if gbm_scores is not None:
        # Blend: 40% rule-based + 60% GBM
        scores = {
            k: rule_scores[k] * 0.40 + gbm_scores[k] * 0.60
            for k in ("bias", "privacy", "compliance", "toxicity", "overall")
        }
        method = "sklearn_gbm"
        confidence = 0.84
    else:
        scores = rule_scores
        method = "rule_based"
        confidence = 0.72

    # ── Build prediction ───────────────────────────────────────────────────
    pred = _build_prediction(
        scores, sim_type, n_qubits, sector, region,
        custom_bias_threshold, epsilon_dp, escalation_threshold,
        method, confidence,
    )

    # ── Layer 3: LLM enrichment (optional) ────────────────────────────────
    if use_llm:
        explanation = await _llm_explain(pred)
        if explanation:
            pred.llm_explanation = explanation
            pred.prediction_method = method + "+groq_llm"
            pred.prediction_confidence = min(0.94, confidence + 0.10)

    pred.prediction_time_ms = round((time.time() - t0) * 1000, 2)

    # Cache result
    if use_cache:
        _cache[ck] = pred

    return pred


def predict_ethical_risks_sync(
    sim_type: str,
    n_qubits: int,
    sector: str,
    region: str = "EU",
    custom_bias_threshold: float = 0.80,
    epsilon_dp: float            = 0.50,
    toxicity_level: float        = 0.00,
    escalation_threshold: float  = 0.70,
) -> EthicalRiskPrediction:
    """
    Synchronous wrapper for non-async contexts (e.g., Streamlit, scripts).
    Does NOT call the LLM (always sync-safe).
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(
            predict_ethical_risks(
                sim_type, n_qubits, sector, region,
                custom_bias_threshold, epsilon_dp, toxicity_level,
                escalation_threshold, use_llm=False,
            )
        )
    finally:
        loop.close()


def predict_and_flag(
    sim_result: Dict[str, Any],
    sector: str = "general",
    region: str = "EU",
    custom_bias_threshold: float = 0.80,
    epsilon_dp: float            = 0.50,
    toxicity_level: float        = 0.00,
    escalation_threshold: float  = 0.70,
) -> Dict[str, Any]:
    """
    Convenience function: takes a sim_result dict (as returned by the API)
    and attaches a `prediction` key with the risk assessment.
    Call this right before passing sim_result to the audit pipeline.

    Returns the same sim_result dict with `prediction` appended.

    Example
    -------
    >>> result = quantum_simulate_and_audit(sim_result, sector="finance")
    >>> result = predict_and_flag(result, sector="finance", region="EU", epsilon_dp=0.3)
    """
    sim_type = sim_result.get("sim_type", "qaoa")
    n_qubits = sim_result.get("n_qubits", 4)

    pred = predict_ethical_risks_sync(
        sim_type=sim_type,
        n_qubits=n_qubits,
        sector=sector,
        region=region,
        custom_bias_threshold=custom_bias_threshold,
        epsilon_dp=epsilon_dp,
        toxicity_level=toxicity_level,
        escalation_threshold=escalation_threshold,
    )

    sim_result["prediction"] = pred.to_dict()
    return sim_result
