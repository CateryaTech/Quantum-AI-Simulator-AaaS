"""
Multi-Agent System using CrewAI
Autonomous workflow: Simulate → Audit → Certify → Report
"""

import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    from crewai import Agent, Task, Crew, Process
    from crewai.tools import tool
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False
    logger.warning("CrewAI not available")

import httpx
from backend.core.config import settings


def get_llm_client():
    """Get LLM client - uses Groq for fast inference"""
    return {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key": settings.GROQ_API_KEY,
        "model": "mixtral-8x7b-32768"
    }


class QuantumEthicsOrchestrator:
    """
    Multi-agent orchestration for end-to-end quantum ethics pipeline.
    Agents: Quantum Scientist | Ethics Auditor | Legal Compliance | Report Writer
    """

    async def run_full_pipeline(
        self,
        sim_type: str,
        sim_params: Dict[str, Any],
        sector: str,
        user_id: str,
    ) -> Dict[str, Any]:
        """
        Full autonomous pipeline:
        1. Quantum Scientist runs simulation
        2. Ethics Auditor analyzes results
        3. Legal Agent checks compliance
        4. Report Writer generates summary
        5. Blockchain Agent mints certificate
        """
        pipeline_id = f"pipeline_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        logger.info(f"Starting pipeline {pipeline_id}")

        results = {}

        # Step 1: Run simulation
        from backend.services.quantum_service import quantum_simulator
        sim_fn = {
            "qaoa": lambda: quantum_simulator.simulate_qaoa(
                n_qubits=sim_params.get("n_qubits", 4),
                gamma=sim_params.get("gamma", 0.5),
                beta=sim_params.get("beta", 0.3),
                problem_graph=sim_params.get("problem_graph", [[0, 1]])
            ),
            "quantum_nn": lambda: quantum_simulator.simulate_quantum_nn(
                n_qubits=sim_params.get("n_qubits", 4),
                layers=sim_params.get("layers", 2)
            ),
            "vqe": lambda: quantum_simulator.simulate_vqe(
                n_qubits=sim_params.get("n_qubits", 4),
                molecule=sim_params.get("molecule", "H2")
            ),
        }.get(sim_type)

        if not sim_fn:
            raise ValueError(f"Unknown sim_type: {sim_type}")

        import uuid
        sim_result = sim_fn()
        result_dict = {"id": str(uuid.uuid4()), **sim_result.__dict__}
        results["simulation"] = result_dict

        # Step 2: Ethical audit
        from backend.services.audit_service import quantum_simulate_and_audit
        audit = quantum_simulate_and_audit(result_dict, sector)
        results["audit"] = audit

        # Step 3: LLM-generated recommendations (Groq)
        llm_analysis = await self._llm_analyze(audit, sector)
        results["llm_analysis"] = llm_analysis

        # Step 4: Generate report
        report = self._generate_report(pipeline_id, results, sector)
        results["report"] = report

        # Step 5: Mint certificate if score is good enough
        if audit["overall_score"] >= 60:
            from backend.services.blockchain_service import blockchain_service
            cert = await blockchain_service.mint_certificate(
                audit, settings.ETH_ADDRESS
            )
            results["certificate"] = cert

        results["pipeline_id"] = pipeline_id
        results["status"] = "completed"
        results["sector"] = sector
        results["timestamp"] = datetime.utcnow().isoformat()

        return results

    async def _llm_analyze(self, audit: Dict, sector: str) -> Dict[str, Any]:
        """Use Groq LLM for natural language analysis of audit results"""
        if not settings.GROQ_API_KEY:
            return {"analysis": "LLM analysis requires GROQ_API_KEY configuration"}

        prompt = f"""You are an expert in AI ethics and quantum computing for {sector}.
        
Analyze this ethical audit report and provide:
1. Key risks and their business impact
2. Specific remediation steps  
3. Regulatory obligations (EU AI Act, GDPR)
4. Timeline for compliance

Audit Summary:
- Overall Score: {audit['overall_score']}/100
- Risk Level: {audit['risk_level']}
- Sector: {sector}
- EU AI Act Status: {audit['compliance']['eu_ai_act_risk_level']}
- Bias Detected: {audit['bias']['bias_detected']}
- GDPR Compliant: {audit['compliance']['gdpr_compliant']}

Current Recommendations: {json.dumps(audit['recommendations'][:3])}

Respond in JSON with keys: executive_summary, risks, actions, timeline, regulatory_notes"""

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
                    json={
                        "model": "mixtral-8x7b-32768",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.3,
                        "max_tokens": 1000,
                        "response_format": {"type": "json_object"}
                    },
                    timeout=30
                )
                if response.status_code == 200:
                    content = response.json()["choices"][0]["message"]["content"]
                    return json.loads(content)
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")

        return {
            "executive_summary": f"Quantum {sector} model scored {audit['overall_score']}/100. Review required.",
            "risks": audit.get("recommendations", [])[:2],
            "actions": ["Conduct bias remediation", "Implement GDPR controls"],
            "timeline": "30-60 days for compliance",
            "regulatory_notes": "EU AI Act requires conformity assessment for high-risk systems"
        }

    def _generate_report(self, pipeline_id: str, results: Dict, sector: str) -> Dict:
        sim = results.get("simulation", {})
        audit = results.get("audit", {})
        llm = results.get("llm_analysis", {})

        return {
            "pipeline_id": pipeline_id,
            "generated_at": datetime.utcnow().isoformat(),
            "sector": sector,
            "executive_summary": llm.get("executive_summary", "Quantum ethics analysis complete"),
            "simulation_summary": {
                "type": sim.get("sim_type"),
                "qubits": sim.get("n_qubits"),
                "fidelity": sim.get("fidelity"),
                "entanglement_entropy": sim.get("entanglement_entropy"),
            },
            "ethics_scorecard": {
                "overall": audit.get("overall_score"),
                "risk_level": audit.get("risk_level"),
                "eu_ai_act": audit.get("compliance", {}).get("eu_ai_act_risk_level"),
                "gdpr": audit.get("compliance", {}).get("gdpr_compliant"),
                "bias_detected": audit.get("bias", {}).get("bias_detected"),
            },
            "action_items": llm.get("actions", audit.get("recommendations", [])),
            "certificate_minted": "certificate" in results,
        }


# Singleton
orchestrator = QuantumEthicsOrchestrator()
