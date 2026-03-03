# README_UPDATE_v2.md
# Quantum-Ethical AI AaaS — v2 Feature Additions
## Sections to merge into your main README.md

> Drop-in additions for https://github.com/CateryaTech/Quantum-AI-Simulator-AaaS  
> Author: Ary HH · cateryatech@proton.me

---

## 🆕 What's New in v2

### 1. Error Correction & Noise Modeling

Real-world quantum circuits are noisy. v2 adds first-class support for:

- **Noise models:** `depolarizing`, `amplitude_damping`, `phase_flip`, `thermal_relaxation`
- **Error correction codes:** `repetition_3`, `steane_7` (default), `shor_9`, `surface_17`
- **Adversarial testing:** 6 attack types probe ethical model robustness under noise
- **Circuit optimisation levels 1–3** reduce energy use and gate depth

```python
# Simulate QAOA with noise + error correction
result = await client.simulate(
    sim_type="qaoa",
    n_qubits=6,
    gamma=0.7,
    beta=0.4,
    noise_model="depolarizing",
    error_rate_threshold=0.01,      # warn if effective error > 1%
    optimization_level=2,           # light optimisation
    error_correction_code="steane_7",
)

print(result["error_rate"])               # effective error after noise
print(result["error_correction"]["corrected_error_rate"])   # after QEC
print(result["error_correction"]["adversarial_test_passed"])
print(result["qasm_circuit"])             # OpenQASM 2.0 string
```

New `SimulationRequest` parameters:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `noise_model` | `str` | `"none"` | `none` / `depolarizing` / `amplitude_damping` / `phase_flip` / `thermal_relaxation` |
| `error_rate_threshold` | `float` | `0.01` | Max tolerable error rate (0.0–0.15). Warning logged if exceeded. |
| `optimization_level` | `int` | `1` | `1`=none · `2`=gate cancellation · `3`=full synthesis |
| `error_correction_code` | `str` | `"none"` | `none` / `repetition_3` / `steane_7` / `shor_9` / `surface_17` |
| `shots` | `int` | `1024` | Measurement shots for sampling |

---

### 2. Predictive Ethical Detector

Predict bias, privacy, and compliance risks **before** running the simulation.
Saves compute by catching issues early and giving the user a chance to fix parameters.

Three-layer detection stack:
- **Layer 1:** Rule-based heuristics (always available, < 1ms)
- **Layer 2:** scikit-learn Gradient Boosting (8–15ms, trained on audit history)
- **Layer 3:** Groq Mixtral LLM explanation (optional, ~300ms)

```python
# Predict risks before simulation
prediction = await client.predict_risks(
    sim_type="quantum_nn",
    n_qubits=8,
    sector="healthcare",
    region="EU",
    custom_bias_threshold=0.90,
    epsilon_dp=0.2,
    toxicity_level=0.0,
    use_llm=True,          # attach Groq explanation
)

print(prediction["risk_level"])            # "HIGH"
print(prediction["predicted_issues"])     # list of specific issues
print(prediction["pre_sim_recommendations"])  # what to fix before running
print(prediction["llm_explanation"])      # plain-English 3-sentence summary
```

The prediction is automatically attached to every audit report under `prediction`:

```python
audit_report["prediction"]["bias_risk"]       # 0.0–1.0
audit_report["prediction"]["escalation_required"]  # bool
```

---

### 3. Green Quantum Metrics

Every simulation now generates a `green_metrics` block tracking energy and CO₂.
Required for EU AI Act 2026 environmental reporting and institutional ESG compliance.

```python
result["green_metrics"]["energy_kwh_total"]         # kWh consumed
result["green_metrics"]["co2_total_g"]              # grams of CO₂-eq
result["green_metrics"]["green_score"]              # 0–100
result["green_metrics"]["sustainability_grade"]     # A+ / A / B / C / D / F
result["green_metrics"]["eu_ai_act_carbon_compliant"]  # bool
result["green_metrics"]["recommendations"]          # how to reduce impact
```

Green metrics also appear in:
- **Audit reports** under `audit_report["green_metrics"]`
- **NFT certificates** when `energy_impact=True` (default)
- **Export PDFs** with equivalency visuals (smartphone charges, LED hours, car distance)

To force recalculation with different provider assumptions:
```python
from utils.green_metrics import calculate_green_metrics

report = calculate_green_metrics(
    n_qubits=6,
    execution_time_ms=142.0,
    optimization_level=3,
    provider="ibm",
    mode="sim",
    region="EU",
    shots=1024,
)
print(report.to_dict())
```

---

### 4. New Audit Parameters

All new audit parameters slot in alongside the existing ones, with sensible defaults:

```python
audit = await client.audit(
    simulation_id=result["id"],
    sector="finance",
    # v2 additions
    custom_bias_threshold=0.85,     # default 0.80 (four-fifths rule)
    epsilon_dp=0.30,                # actual ε from your DP implementation
    toxicity_level=0.05,            # 0=clean, 1=fully toxic input data
    escalation_threshold=0.70,      # flag for human review above this overall risk
    region_compliance="EU",         # EU / US / UAE / GLOBAL
)
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `custom_bias_threshold` | `float` | `0.80` | Disparate impact threshold (four-fifths rule by default). Set 0.90 for healthcare. |
| `epsilon_dp` | `float` | `0.50` | Differential privacy ε — used directly in GDPR compliance check. |
| `toxicity_level` | `float` | `0.00` | Pre-known toxicity of input/training data. Affects bias and overall score. |
| `escalation_threshold` | `float` | `0.70` | Risk above which `escalation_required=True` is set in the report. |
| `region_compliance` | `str` | `"EU"` | Regulatory region — EU uses GDPR threshold, US uses CCPA, etc. |

---

## 📦 Files Changed / Added in v2

```
backend/services/
  quantum_sim.py                ← Updated (noise, QEC, optimisation, green)
  audit_service.py              ← Updated (custom_bias_threshold, epsilon_dp, toxicity_level)
  predictive_ethical_detector.py ← New (ML + LLM risk prediction)

backend/models/
  schemas.py                    ← Updated (all new Pydantic fields + validators)

utils/
  green_metrics.py              ← New (energy + CO₂ tracking)

tests/
  test_v2_features.py           ← New (60 tests covering all v2 features)

docs/
  accuracy_benchmarks.md        ← New (benchmarks, accuracy tables, known limits)

README_UPDATE_v2.md             ← This file
IMPLEMENTATION_GUIDE.md         ← Step-by-step guide
```

---

## Installation

All v2 features work with the existing `requirements.txt`.
Optional deps for full functionality:

```bash
# Core (required)
pip install numpy pydantic fastapi

# For scikit-learn ML predictor (Layer 2)
pip install scikit-learn>=1.4.0

# For QuTiP real simulations
pip install qutip>=5.0.0

# For Groq LLM explanations (Layer 3)
pip install httpx>=0.25.0

# For astropy unit helpers in green_metrics
pip install astropy>=5.3.0

# Run tests
pip install pytest pytest-asyncio
pytest tests/test_v2_features.py -v
```

---

## API Quick-Reference Card

```
POST /api/v1/simulate
  + noise_model           string   "none"
  + error_rate_threshold  float    0.01
  + optimization_level    int      1
  + error_correction_code string   "none"
  + shots                 int      1024

POST /api/v1/audit
  + custom_bias_threshold float    0.80
  + epsilon_dp            float    0.50
  + toxicity_level        float    0.00
  + escalation_threshold  float    0.70
  + region_compliance     string   "EU"

POST /api/v1/predict   (NEW)
  sim_type, n_qubits, sector, region
  + custom_bias_threshold, epsilon_dp, toxicity_level
  + use_llm               bool     false

GET  /api/v1/simulate/{id}/green   (NEW — standalone green metrics)
```
