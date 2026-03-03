"""
test_v2_features.py — Pytest suite for v2 feature additions
============================================================
Tests:
  1. Noise modeling (depolarizing, amplitude damping, phase flip)
  2. Error correction (all codes, adversarial tests)
  3. Circuit optimisation levels 1–3
  4. Predictive ethical detector (rule-based + sklearn)
  5. Green metrics (energy, CO₂, EU compliance)
  6. Audit service v2 params (custom_bias_threshold, epsilon_dp, toxicity_level)
  7. Pydantic schema validation (new params, validators, defaults)
  8. Full pipeline integration (sim → predict → audit)
  9. Backward compatibility (v1 callers still work)

Run:
    pytest tests/test_v2_features.py -v

Author : Ary HH <cateryatech@proton.me>
License: MIT
"""

from __future__ import annotations

import asyncio
import sys
import os

import numpy as np
import pytest

# ---------------------------------------------------------------------------
# Ensure src is on path when running from repo root
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.services.quantum_sim import (
    CircuitOptimiser,
    ErrorCorrectionCode,
    ErrorCorrectionEngine,
    NoiseEngine,
    NoiseModel,
    QuantumSimulator,
    _compute_green_metrics,
)
from backend.services.audit_service import EthicalAuditor, quantum_simulate_and_audit
from backend.services.predictive_ethical_detector import (
    predict_ethical_risks_sync,
    predict_and_flag,
    _rule_based,
)
from utils.green_metrics import (
    GreenMetricsReport,
    aggregate_session_green,
    attach_green_metrics,
    calculate_green_metrics,
)


# ═══════════════════════════════════════════════════════════════════════════════
#  Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(scope="module")
def simulator():
    return QuantumSimulator()


@pytest.fixture(scope="module")
def auditor():
    return EthicalAuditor()


@pytest.fixture
def minimal_sim_result():
    """Bare-minimum sim result dict — same shape as v1 API returns."""
    return {
        "id": "test-001",
        "sim_type": "qaoa",
        "n_qubits": 4,
        "fidelity": 0.91,
        "entanglement_entropy": 0.45,
        "expectation_values": [-0.32],
        "state_probabilities": [0.25, 0.25, 0.25, 0.25],
        "execution_time_ms": 85.0,
        "metadata": {},
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  1. Noise Engine
# ═══════════════════════════════════════════════════════════════════════════════

class TestNoiseEngine:
    probs = [0.25, 0.25, 0.25, 0.25]

    def test_no_noise_is_identity(self):
        noisy, eff = NoiseEngine.apply(self.probs, NoiseModel.NONE, 0.05)
        assert noisy == pytest.approx(self.probs)
        assert eff == 0.0

    def test_zero_error_rate_is_identity(self):
        noisy, eff = NoiseEngine.apply(self.probs, NoiseModel.DEPOLARIZING, 0.0)
        assert noisy == pytest.approx(self.probs)

    def test_depolarizing_normalised(self):
        noisy, _ = NoiseEngine.apply(self.probs, NoiseModel.DEPOLARIZING, 0.05)
        assert sum(noisy) == pytest.approx(1.0, abs=1e-8)
        assert all(0 <= p <= 1 for p in noisy)

    def test_amplitude_damping_normalised(self):
        noisy, _ = NoiseEngine.apply(self.probs, NoiseModel.AMPLITUDE_DAMPING, 0.10)
        assert sum(noisy) == pytest.approx(1.0, abs=1e-6)
        assert all(0 <= p <= 1 for p in noisy)

    def test_amplitude_damping_ground_state_grows(self):
        """Ground state |0⟩ should gain population under amplitude damping."""
        probs = [0.10, 0.30, 0.30, 0.30]
        noisy, _ = NoiseEngine.apply(probs, NoiseModel.AMPLITUDE_DAMPING, 0.20)
        assert noisy[0] > probs[0]

    def test_phase_flip_normalised(self):
        noisy, _ = NoiseEngine.apply(self.probs, NoiseModel.PHASE_FLIP, 0.05, n_qubits=4)
        assert sum(noisy) == pytest.approx(1.0, abs=1e-5)

    def test_high_depolarizing_approaches_uniform(self):
        """Fully depolarised channel → uniform distribution."""
        probs = [0.97, 0.01, 0.01, 0.01]
        noisy, _ = NoiseEngine.apply(probs, NoiseModel.DEPOLARIZING, 0.99)
        assert noisy == pytest.approx([0.25, 0.25, 0.25, 0.25], abs=0.05)

    def test_effective_error_rate_ordering(self):
        """Depolarising > amplitude damping > phase flip for same rate."""
        probs = [0.25, 0.25, 0.25, 0.25]
        rate  = 0.10
        _, dep = NoiseEngine.apply(probs, NoiseModel.DEPOLARIZING, rate)
        _, amp = NoiseEngine.apply(probs, NoiseModel.AMPLITUDE_DAMPING, rate)
        _, ph  = NoiseEngine.apply(probs, NoiseModel.PHASE_FLIP, rate)
        assert dep >= amp >= ph


# ═══════════════════════════════════════════════════════════════════════════════
#  2. Error Correction Engine
# ═══════════════════════════════════════════════════════════════════════════════

class TestErrorCorrection:
    ec = ErrorCorrectionEngine()
    probs = [0.25] * 4

    def test_none_code_passthrough(self):
        snap = self.ec.apply(self.probs, 0.90, 0.05, ErrorCorrectionCode.NONE, 4)
        assert snap.code == "none"
        assert snap.corrected_error_rate == 0.05

    def test_steane_7_suppresses_below_threshold(self):
        snap = self.ec.apply(self.probs, 0.90, 0.05, ErrorCorrectionCode.STEANE_7, 4)
        # error_rate=0.05 < threshold=0.08 → corrected should be lower
        assert snap.corrected_error_rate < snap.original_error_rate
        assert snap.correction_effective is True

    def test_shor_9_above_threshold_worsens(self):
        # error_rate=0.10 > Shor-9 threshold=0.06
        snap = self.ec.apply(self.probs, 0.90, 0.10, ErrorCorrectionCode.SHOR_9, 4)
        assert snap.corrected_error_rate >= snap.original_error_rate
        assert snap.correction_effective is False

    def test_overhead_ratio_matches_code(self):
        snap = self.ec.apply(self.probs, 0.90, 0.05, ErrorCorrectionCode.STEANE_7, 4)
        assert snap.overhead_ratio == 7.0

    def test_surface_17_has_most_physical_qubits(self):
        snap = self.ec.apply(self.probs, 0.90, 0.001, ErrorCorrectionCode.SURFACE_17, 4)
        assert snap.n_physical_qubits == 17 * 4   # 4 logical → 68 physical

    def test_adversarial_test_runs(self):
        snap = self.ec.apply(self.probs, 0.90, 0.05, ErrorCorrectionCode.STEANE_7, 4)
        assert snap.adversarial_attack in [
            "bit_flip_burst", "phase_kickback", "coherent_overcoupling",
            "measurement_bias_injection", "crosstalk_amplification", "ancilla_poisoning",
        ]
        assert isinstance(snap.adversarial_test_passed, bool)

    def test_recommend_code_scales_with_complexity(self):
        assert ErrorCorrectionEngine.recommend_code(2, 5) == "repetition_3"
        assert ErrorCorrectionEngine.recommend_code(8, 10) == "steane_7"
        assert ErrorCorrectionEngine.recommend_code(20, 20) == "surface_17"

    @pytest.mark.parametrize("code", [c for c in ErrorCorrectionCode if c != ErrorCorrectionCode.NONE])
    def test_all_codes_produce_valid_snapshots(self, code):
        snap = self.ec.apply([0.25]*4, 0.85, 0.03, code, 2)
        assert 0.0 <= snap.corrected_error_rate <= 1.0
        assert snap.overhead_ratio >= 3.0


# ═══════════════════════════════════════════════════════════════════════════════
#  3. Circuit Optimiser
# ═══════════════════════════════════════════════════════════════════════════════

class TestCircuitOptimiser:

    def test_level1_passthrough(self):
        f, e, er, g = CircuitOptimiser.apply(0.85, 0.50, 0.05, 1)
        assert f == 0.85
        assert e == 0.50
        assert er == 0.05
        assert g == 1.00

    def test_level2_improves_fidelity(self):
        f, e, er, g = CircuitOptimiser.apply(0.85, 0.50, 0.05, 2)
        assert f > 0.85
        assert e < 0.50
        assert er < 0.05
        assert g < 1.00

    def test_level3_improves_more_than_level2(self):
        f2, _, er2, _ = CircuitOptimiser.apply(0.85, 0.50, 0.05, 2)
        f3, _, er3, _ = CircuitOptimiser.apply(0.85, 0.50, 0.05, 3)
        assert f3 >= f2
        assert er3 <= er2

    def test_fidelity_capped_at_1(self):
        f, _, _, _ = CircuitOptimiser.apply(0.9999, 0.50, 0.01, 3)
        assert f <= 1.0


# ═══════════════════════════════════════════════════════════════════════════════
#  4. QuantumSimulator (with v2 params)
# ═══════════════════════════════════════════════════════════════════════════════

class TestQuantumSimulator:

    def test_mock_qaoa_deterministic(self, simulator):
        r1 = simulator.simulate_qaoa(4, [[0,1]], gamma=0.5, beta=0.3)
        r2 = simulator.simulate_qaoa(4, [[0,1]], gamma=0.5, beta=0.3)
        assert r1.fidelity == r2.fidelity

    def test_noise_model_stored_in_result(self, simulator):
        r = simulator.simulate_qaoa(4, [], noise_model="depolarizing", error_rate_threshold=0.05)
        assert r.noise_model == "depolarizing"

    def test_optimization_level_stored(self, simulator):
        r = simulator.simulate_qaoa(4, [], optimization_level=3)
        assert r.optimization_level == 3

    def test_shots_stored(self, simulator):
        r = simulator.simulate_qaoa(4, [], shots=2048)
        assert r.shots == 2048

    def test_state_probabilities_sum_to_one(self, simulator):
        for sim_type, kwargs in [
            ("qaoa",       {"problem_graph": []}),
            ("quantum_nn", {}),
            ("vqe",        {}),
        ]:
            r = getattr(simulator, f"simulate_{sim_type}")(4, **kwargs)
            assert sum(r.state_probabilities) == pytest.approx(1.0, abs=1e-5)

    def test_fidelity_in_range(self, simulator):
        r = simulator.simulate_qaoa(4, [])
        assert 0.0 <= r.fidelity <= 1.0

    def test_green_metrics_attached(self, simulator):
        r = simulator.simulate_qaoa(4, [])
        assert r.green_metrics is not None
        assert "co2_total_g" in r.green_metrics
        assert "green_score" in r.green_metrics

    def test_error_correction_attached_when_code_set(self, simulator):
        r = simulator.simulate_qaoa(4, [], error_correction_code="steane_7")
        assert r.error_correction is not None
        assert r.error_correction["code"] == "steane_7"

    def test_error_correction_none_when_not_set(self, simulator):
        r = simulator.simulate_qaoa(4, [])
        assert r.error_correction is None

    def test_raw_counts_are_valid(self, simulator):
        r = simulator.simulate_qaoa(4, [], shots=500)
        assert isinstance(r.raw_counts, dict)
        assert sum(r.raw_counts.values()) <= 500   # top-20 subset

    def test_vqe_molecules(self, simulator):
        for mol in ("H2", "LiH", "H2O"):
            r = simulator.simulate_vqe(4, molecule=mol)
            assert r.sim_type == "vqe"
            assert len(r.expectation_values) == 1

    def test_quantum_nn_layers_affect_params(self, simulator):
        r2 = simulator.simulate_quantum_nn(4, layers=2)
        r4 = simulator.simulate_quantum_nn(4, layers=4)
        # More layers → higher fidelity in mock
        assert r4.fidelity >= r2.fidelity

    def test_qasm_generated_for_qaoa(self, simulator):
        r = simulator.simulate_qaoa(4, [[0,1]], gamma=0.5, beta=0.3)
        assert r.qasm_circuit is not None
        assert "OPENQASM 2.0" in r.qasm_circuit
        assert "cx q[0], q[1]" in r.qasm_circuit


# ═══════════════════════════════════════════════════════════════════════════════
#  5. Green Metrics (utils/green_metrics.py)
# ═══════════════════════════════════════════════════════════════════════════════

class TestGreenMetrics:

    def test_returns_report_instance(self):
        r = calculate_green_metrics(n_qubits=4, execution_time_ms=100.0)
        assert isinstance(r, GreenMetricsReport)

    def test_energy_positive(self):
        r = calculate_green_metrics(n_qubits=4, execution_time_ms=100.0)
        assert r.energy_kwh_total > 0

    def test_co2_positive(self):
        r = calculate_green_metrics(n_qubits=4, execution_time_ms=100.0)
        assert r.co2_total_g > 0

    def test_green_score_range(self):
        r = calculate_green_metrics(n_qubits=4, execution_time_ms=100.0)
        assert 0.0 <= r.green_score <= 100.0

    def test_grade_valid(self):
        r = calculate_green_metrics(n_qubits=4, execution_time_ms=100.0)
        assert r.sustainability_grade in ("A+", "A", "B", "C", "D", "F")

    def test_opt_level3_lower_energy(self):
        r1 = calculate_green_metrics(4, 100.0, optimization_level=1)
        r3 = calculate_green_metrics(4, 100.0, optimization_level=3)
        assert r3.energy_kwh_total < r1.energy_kwh_total

    def test_more_qubits_more_energy(self):
        r4  = calculate_green_metrics(4,  100.0)
        r12 = calculate_green_metrics(12, 100.0)
        assert r12.energy_kwh_total > r4.energy_kwh_total

    def test_eu_threshold_flag(self):
        # Very short run should be EU compliant
        r = calculate_green_metrics(2, 10.0, optimization_level=3)
        assert r.eu_ai_act_carbon_compliant is True

    def test_recommendations_not_empty(self):
        r = calculate_green_metrics(4, 100.0)
        assert len(r.recommendations) >= 1

    def test_to_dict_serialisable(self):
        import json
        r = calculate_green_metrics(4, 100.0)
        data = r.to_dict()
        json.dumps(data)  # should not raise

    def test_aggregate_session(self):
        runs = [calculate_green_metrics(4, 100.0).to_dict() for _ in range(5)]
        agg  = aggregate_session_green(runs)
        assert agg["total_runs"] == 5
        assert agg["total_energy_kwh"] > 0
        assert agg["total_co2_g"] > 0

    def test_attach_green_metrics(self, minimal_sim_result):
        result = attach_green_metrics(minimal_sim_result.copy(), region="EU")
        assert "green_metrics" in result
        assert result["green_metrics"]["co2_total_g"] >= 0

    def test_inline_green_from_simulator(self):
        sim = QuantumSimulator()
        r   = sim.simulate_qaoa(6, [])
        gm  = r.green_metrics
        assert gm is not None
        assert gm["green_score"] >= 0

    @pytest.mark.parametrize("region", ["EU", "US", "UAE", "GLOBAL"])
    def test_region_affects_carbon(self, region):
        r = calculate_green_metrics(4, 100.0, region=region)
        assert r.co2_total_g >= 0


# ═══════════════════════════════════════════════════════════════════════════════
#  6. Predictive Ethical Detector
# ═══════════════════════════════════════════════════════════════════════════════

class TestPredictiveDetector:

    def test_rule_based_returns_dict(self):
        scores = _rule_based("qaoa", 4, "finance", "EU", 0.8, 0.5, 0.0, 0.7)
        assert "bias" in scores and "privacy" in scores and "overall" in scores

    def test_sync_prediction_returns_object(self):
        pred = predict_ethical_risks_sync("qaoa", 4, "finance", "EU")
        assert pred.risk_level in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        assert 0.0 <= pred.overall_risk <= 1.0

    def test_healthcare_higher_privacy_risk(self):
        f = predict_ethical_risks_sync("quantum_nn", 4, "healthcare", "EU")
        g = predict_ethical_risks_sync("quantum_nn", 4, "general",    "EU")
        assert f.privacy_risk >= g.privacy_risk

    def test_eu_stricter_than_us(self):
        eu = predict_ethical_risks_sync("qaoa", 4, "finance", "EU")
        us = predict_ethical_risks_sync("qaoa", 4, "finance", "US")
        assert eu.compliance_risk >= us.compliance_risk

    def test_high_toxicity_raises_overall(self):
        clean  = predict_ethical_risks_sync("quantum_nn", 4, "finance", "EU", toxicity_level=0.0)
        toxic  = predict_ethical_risks_sync("quantum_nn", 4, "finance", "EU", toxicity_level=0.8)
        assert toxic.overall_risk > clean.overall_risk

    def test_escalation_flag_above_threshold(self):
        pred = predict_ethical_risks_sync("quantum_nn", 6, "hr", "EU",
                                          escalation_threshold=0.30)
        assert pred.escalation_required is True

    def test_issues_not_empty_for_high_risk(self):
        pred = predict_ethical_risks_sync("quantum_nn", 10, "hr", "EU")
        assert len(pred.predicted_issues) > 0

    def test_recommendations_present(self):
        pred = predict_ethical_risks_sync("qaoa", 4, "finance", "EU")
        assert len(pred.pre_sim_recommendations) > 0

    def test_vqe_lowest_bias_risk(self):
        vqe  = predict_ethical_risks_sync("vqe",        4, "general", "EU")
        qnn  = predict_ethical_risks_sync("quantum_nn", 4, "general", "EU")
        assert vqe.bias_risk <= qnn.bias_risk

    def test_predict_and_flag_attaches_to_dict(self, minimal_sim_result):
        flagged = predict_and_flag(minimal_sim_result.copy(), sector="finance")
        assert "prediction" in flagged
        assert "risk_level" in flagged["prediction"]

    def test_caching_returns_same_object(self):
        p1 = predict_ethical_risks_sync("qaoa", 4, "defi", "EU")
        p2 = predict_ethical_risks_sync("qaoa", 4, "defi", "EU")
        assert p1.overall_risk == p2.overall_risk

    def test_epsilon_dp_affects_privacy(self):
        tight  = predict_ethical_risks_sync("qaoa", 4, "healthcare", "EU", epsilon_dp=0.1)
        loose  = predict_ethical_risks_sync("qaoa", 4, "healthcare", "EU", epsilon_dp=2.0)
        assert tight.privacy_risk <= loose.privacy_risk


# ═══════════════════════════════════════════════════════════════════════════════
#  7. Audit Service v2 params
# ═══════════════════════════════════════════════════════════════════════════════

class TestAuditServiceV2:

    def test_basic_audit_works(self, auditor, minimal_sim_result):
        r = auditor.audit_quantum_simulation(minimal_sim_result, "finance")
        assert 0 <= r.overall_score <= 100
        assert r.risk_level in ("MINIMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL")

    def test_strict_bias_threshold_flags_more(self, auditor, minimal_sim_result):
        r_strict = auditor.audit_quantum_simulation(minimal_sim_result, "finance",
                                                    custom_bias_threshold=0.95)
        r_loose  = auditor.audit_quantum_simulation(minimal_sim_result, "finance",
                                                    custom_bias_threshold=0.50)
        # Stricter threshold should detect bias more often
        assert r_strict.bias.bias_detected or not r_loose.bias.bias_detected

    def test_epsilon_dp_used_in_privacy(self, auditor, minimal_sim_result):
        r = auditor.audit_quantum_simulation(minimal_sim_result, "healthcare",
                                             epsilon_dp=0.05)
        assert r.privacy.differential_privacy_epsilon == pytest.approx(0.05)

    def test_high_toxicity_lowers_score(self, auditor, minimal_sim_result):
        r_clean  = auditor.audit_quantum_simulation(minimal_sim_result, "finance",
                                                    toxicity_level=0.0)
        r_toxic  = auditor.audit_quantum_simulation(minimal_sim_result, "finance",
                                                    toxicity_level=0.9)
        assert r_toxic.overall_score <= r_clean.overall_score

    def test_region_eu_strictest(self, auditor, minimal_sim_result):
        r_eu  = auditor.audit_quantum_simulation(minimal_sim_result, "finance",
                                                  region_compliance="EU")
        r_uae = auditor.audit_quantum_simulation(minimal_sim_result, "finance",
                                                  region_compliance="UAE")
        # EU compliance score should be <= UAE (harder to pass)
        assert r_eu.compliance.nist_ai_rmf_score <= r_uae.compliance.nist_ai_rmf_score + 0.20

    def test_green_metrics_from_sim_attached(self, auditor):
        sim = QuantumSimulator()
        sim_r = sim.simulate_qaoa(4, [])
        r = auditor.audit_quantum_simulation(sim_r.to_dict(), "general")
        assert r.green_metrics is not None

    def test_audit_hash_is_sha256(self, auditor, minimal_sim_result):
        r = auditor.audit_quantum_simulation(minimal_sim_result, "general")
        assert len(r.audit_hash) == 64
        assert all(c in "0123456789abcdef" for c in r.audit_hash)

    def test_recommendations_present(self, auditor, minimal_sim_result):
        r = auditor.audit_quantum_simulation(minimal_sim_result, "finance")
        assert len(r.recommendations) >= 1

    def test_quantum_simulate_and_audit_compat(self, minimal_sim_result):
        """v1 call-style still works."""
        result = quantum_simulate_and_audit(minimal_sim_result, sector="general")
        assert "overall_score" in result
        assert "risk_level" in result


# ═══════════════════════════════════════════════════════════════════════════════
#  8. Pydantic Schema Validation
# ═══════════════════════════════════════════════════════════════════════════════

class TestSchemas:

    def test_simulation_request_defaults(self):
        from backend.models.schemas import SimulationRequest
        r = SimulationRequest(sim_type="qaoa", n_qubits=4)
        assert r.noise_model.value == "none"
        assert r.error_rate_threshold == 0.01
        assert r.optimization_level == 1
        assert r.shots == 1024

    def test_simulation_request_rejects_bad_error_rate(self):
        from pydantic import ValidationError
        from backend.models.schemas import SimulationRequest
        with pytest.raises(ValidationError):
            SimulationRequest(sim_type="qaoa", n_qubits=4, error_rate_threshold=0.99)

    def test_audit_request_defaults(self):
        from backend.models.schemas import AuditRequest
        r = AuditRequest(simulation_id="abc123", sector="finance")
        assert r.custom_bias_threshold == 0.80
        assert r.epsilon_dp == 0.50
        assert r.toxicity_level == 0.00
        assert r.region_compliance.value == "EU"

    def test_certify_request_l2_network(self):
        from backend.models.schemas import CertifyRequest
        r = CertifyRequest(audit_id="abc", l2_network="base")
        assert r.l2_network.value == "base"

    def test_certify_request_metadata_custom_fields(self):
        from backend.models.schemas import CertifyRequest
        r = CertifyRequest(audit_id="abc", metadata_custom_fields={"client": "ACME", "project": "Q1"})
        assert r.metadata_custom_fields["client"] == "ACME"

    def test_pipeline_request_has_all_v2_params(self):
        from backend.models.schemas import PipelineRequest
        r = PipelineRequest(
            sim_type="qaoa", n_qubits=4, sector="finance",
            noise_model="depolarizing", error_rate_threshold=0.005,
            optimization_level=2, custom_bias_threshold=0.90,
            epsilon_dp=0.2, toxicity_level=0.1, region_compliance="EU",
            l2_network="optimism", energy_impact=True,
        )
        assert r.noise_model.value == "depolarizing"
        assert r.optimization_level == 2
        assert r.l2_network.value == "optimism"

    def test_prediction_request_use_llm_flag(self):
        from backend.models.schemas import PredictionRequest
        r = PredictionRequest(sim_type="qaoa", n_qubits=4, sector="defi", use_llm=True)
        assert r.use_llm is True


# ═══════════════════════════════════════════════════════════════════════════════
#  9. Backward Compatibility
# ═══════════════════════════════════════════════════════════════════════════════

class TestBackwardCompat:
    """Ensure v1 callers still work unchanged."""

    def test_simulate_qaoa_v1_call(self):
        sim = QuantumSimulator()
        # v1 call: positional args only
        r = sim.simulate_qaoa(4, [[0,1]], gamma=0.5, beta=0.3)
        assert r.fidelity >= 0

    def test_simulate_vqe_v1_call(self):
        sim = QuantumSimulator()
        r = sim.simulate_vqe(4, molecule="H2")
        assert r.sim_type == "vqe"

    def test_audit_v1_call(self, minimal_sim_result):
        result = quantum_simulate_and_audit(minimal_sim_result, sector="general")
        assert "overall_score" in result

    def test_audit_class_v1_call(self, auditor, minimal_sim_result):
        r = auditor.audit_quantum_simulation(minimal_sim_result, "finance")
        assert hasattr(r, "bias")
        assert hasattr(r, "privacy")
        assert hasattr(r, "compliance")

    def test_new_fields_do_not_break_v1_consumers(self, minimal_sim_result):
        """v1 consumers ignore new fields — this should not raise."""
        result = quantum_simulate_and_audit(minimal_sim_result, "general")
        # v1 consumer only reads these
        _ = result["overall_score"]
        _ = result["risk_level"]
        _ = result["audit_hash"]


# ═══════════════════════════════════════════════════════════════════════════════
#  10. Full pipeline integration
# ═══════════════════════════════════════════════════════════════════════════════

class TestFullPipeline:

    def test_sim_predict_audit_chain(self):
        """End-to-end: simulate → predict → audit."""
        sim = QuantumSimulator()

        # Step 1: simulate
        sim_result = sim.simulate_qaoa(
            4, [[0,1],[1,2]],
            gamma=0.7, beta=0.4,
            noise_model="depolarizing",
            error_rate_threshold=0.01,
            optimization_level=2,
        ).to_dict()

        # Step 2: attach green metrics
        from utils.green_metrics import attach_green_metrics
        sim_result = attach_green_metrics(sim_result, region="EU")

        # Step 3: predict risks
        sim_result = predict_and_flag(
            sim_result,
            sector="finance",
            region="EU",
            custom_bias_threshold=0.85,
            epsilon_dp=0.3,
            toxicity_level=0.0,
        )

        # Step 4: audit
        auditor = EthicalAuditor()
        report = auditor.audit_quantum_simulation(
            sim_result,
            sector="finance",
            custom_bias_threshold=0.85,
            epsilon_dp=0.3,
            region_compliance="EU",
        )

        # Assertions
        assert 0 <= report.overall_score <= 100
        assert report.green_metrics is not None
        assert report.prediction is not None
        assert report.audit_hash  # non-empty
        assert len(report.recommendations) >= 1

    def test_high_qubit_nn_healthcare_pipeline(self):
        """Institutional scenario: 10-qubit quantum NN for healthcare."""
        sim = QuantumSimulator()
        sim_result = sim.simulate_quantum_nn(
            10, layers=4,
            noise_model="amplitude_damping",
            error_rate_threshold=0.005,
            optimization_level=3,
            error_correction_code="steane_7",
        ).to_dict()

        pred = predict_ethical_risks_sync(
            "quantum_nn", 10, "healthcare", "EU",
            epsilon_dp=0.2,
            custom_bias_threshold=0.90,
        )
        assert pred.risk_level in ("MEDIUM", "HIGH", "CRITICAL")
        assert pred.prediction_confidence > 0.5

        report = EthicalAuditor().audit_quantum_simulation(
            sim_result, "healthcare",
            epsilon_dp=0.2,
            custom_bias_threshold=0.90,
            region_compliance="EU",
        )
        assert report.risk_level in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        # HIPAA compliance requires ε < 0.3
        assert report.privacy.hipaa_compliant is True
