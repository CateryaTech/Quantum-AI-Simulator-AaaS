"""
Quantum Simulation API Routes
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import uuid
from datetime import datetime

from backend.services.quantum_service import quantum_simulator
from backend.services.audit_service import quantum_simulate_and_audit
from backend.core.database import get_db, SimulationResult, AuditResult, User
from backend.middleware.auth import get_current_user, require_tier
from backend.middleware.rate_limit import check_sim_quota
from backend.core.celery_app import run_simulation_task

router = APIRouter()


class QAOARequest(BaseModel):
    n_qubits: int = Field(default=4, ge=2, le=20, description="Number of qubits (2-20)")
    problem_graph: List[List[int]] = Field(default=[[0, 1], [1, 2], [2, 3]])
    gamma: float = Field(default=0.5, ge=0, le=6.28)
    beta: float = Field(default=0.3, ge=0, le=6.28)
    sector: str = Field(default="finance", description="Sector: finance/healthcare/defi/general")
    auto_audit: bool = Field(default=True, description="Auto-trigger ethical audit after simulation")


class QuantumNNRequest(BaseModel):
    n_qubits: int = Field(default=4, ge=2, le=16)
    layers: int = Field(default=2, ge=1, le=10)
    input_data: Optional[List[float]] = None
    sector: str = Field(default="healthcare")
    auto_audit: bool = Field(default=True)


class VQERequest(BaseModel):
    n_qubits: int = Field(default=4, ge=2, le=8)
    molecule: str = Field(default="H2", description="Molecule: H2/LiH/H2O")
    sector: str = Field(default="healthcare")
    auto_audit: bool = Field(default=True)


class AsyncSimRequest(BaseModel):
    sim_type: str = Field(..., description="qaoa/quantum_nn/vqe")
    params: Dict[str, Any] = {}
    sector: str = "general"


@router.post("/qaoa")
async def simulate_qaoa(
    req: QAOARequest,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run QAOA quantum simulation.
    Auto-triggers ethical audit when auto_audit=True.
    
    **Use cases:** Portfolio optimization, supply chain, DeFi routing
    """
    await check_sim_quota(user, db)

    # Run simulation
    result = quantum_simulator.simulate_qaoa(
        n_qubits=req.n_qubits,
        problem_graph=req.problem_graph,
        gamma=req.gamma,
        beta=req.beta
    )
    result_dict = {
        "id": str(uuid.uuid4()),
        **result.__dict__
    }

    # Save simulation
    sim_record = SimulationResult(
        id=result_dict["id"],
        user_id=user.id,
        sim_type="qaoa",
        params=req.dict(),
        results=result_dict,
        status="completed",
        execution_time_ms=result.execution_time_ms
    )
    db.add(sim_record)

    response = {"simulation": result_dict}

    # Auto-trigger ethical audit
    if req.auto_audit:
        audit = quantum_simulate_and_audit(result_dict, req.sector)
        audit_record = AuditResult(
            id=audit["audit_id"],
            user_id=user.id,
            simulation_id=result_dict["id"],
            sector=req.sector,
            bias_score=audit["bias"]["demographic_parity"],
            fairness_score=audit["bias"]["group_fairness"],
            privacy_score=audit["privacy"]["data_minimization_score"],
            eu_ai_act_compliant=audit["compliance"]["eu_ai_act_compliant"],
            gdpr_compliant=audit["compliance"]["gdpr_compliant"],
            overall_score=audit["overall_score"],
            detailed_report=audit,
            recommendations="\n".join(audit["recommendations"])
        )
        db.add(audit_record)
        response["audit"] = audit

    # Update user sim count
    user.sim_count_month += 1
    await db.commit()

    return response


@router.post("/quantum-nn")
async def simulate_quantum_nn(
    req: QuantumNNRequest,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run Variational Quantum Neural Network simulation.
    
    **Use cases:** Drug discovery, medical imaging, diagnostics
    """
    await check_sim_quota(user, db)

    result = quantum_simulator.simulate_quantum_nn(
        n_qubits=req.n_qubits,
        layers=req.layers,
        input_data=req.input_data
    )
    result_dict = {"id": str(uuid.uuid4()), **result.__dict__}

    sim_record = SimulationResult(
        id=result_dict["id"],
        user_id=user.id,
        sim_type="quantum_nn",
        params=req.dict(),
        results=result_dict,
        status="completed",
        execution_time_ms=result.execution_time_ms
    )
    db.add(sim_record)

    response = {"simulation": result_dict}

    if req.auto_audit:
        audit = quantum_simulate_and_audit(result_dict, req.sector)
        audit_record = AuditResult(
            id=audit["audit_id"],
            user_id=user.id,
            simulation_id=result_dict["id"],
            sector=req.sector,
            bias_score=audit["bias"]["demographic_parity"],
            fairness_score=audit["bias"]["group_fairness"],
            privacy_score=audit["privacy"]["data_minimization_score"],
            eu_ai_act_compliant=audit["compliance"]["eu_ai_act_compliant"],
            gdpr_compliant=audit["compliance"]["gdpr_compliant"],
            overall_score=audit["overall_score"],
            detailed_report=audit,
            recommendations="\n".join(audit["recommendations"])
        )
        db.add(audit_record)
        response["audit"] = audit

    user.sim_count_month += 1
    await db.commit()

    return response


@router.post("/vqe")
async def simulate_vqe(
    req: VQERequest,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run Variational Quantum Eigensolver for molecular simulation.
    
    **Use cases:** Drug discovery, material science, quantum chemistry
    """
    await check_sim_quota(user, db)

    result = quantum_simulator.simulate_vqe(n_qubits=req.n_qubits, molecule=req.molecule)
    result_dict = {"id": str(uuid.uuid4()), **result.__dict__}

    sim_record = SimulationResult(
        id=result_dict["id"],
        user_id=user.id,
        sim_type="vqe",
        params=req.dict(),
        results=result_dict,
        status="completed",
        execution_time_ms=result.execution_time_ms
    )
    db.add(sim_record)

    response = {"simulation": result_dict}

    if req.auto_audit:
        audit = quantum_simulate_and_audit(result_dict, req.sector)
        response["audit"] = audit

    user.sim_count_month += 1
    await db.commit()

    return response


@router.post("/async")
async def simulate_async(
    req: AsyncSimRequest,
    background_tasks: BackgroundTasks,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Submit large simulation as async Celery task.
    Use for n_qubits > 12 or complex circuits.
    """
    await check_sim_quota(user, db)

    task_id = str(uuid.uuid4())
    sim_record = SimulationResult(
        id=task_id,
        user_id=user.id,
        sim_type=req.sim_type,
        params=req.params,
        results={},
        status="queued",
        celery_task_id=task_id
    )
    db.add(sim_record)
    await db.commit()

    # Submit to Celery
    background_tasks.add_task(run_simulation_task, task_id, req.sim_type, req.params, req.sector)

    return {
        "task_id": task_id,
        "status": "queued",
        "poll_url": f"/api/v1/simulate/status/{task_id}",
        "message": "Simulation queued. Poll status URL for results."
    }


@router.get("/status/{task_id}")
async def get_simulation_status(
    task_id: str,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Poll async simulation status"""
    from sqlalchemy import select
    result = await db.execute(
        select(SimulationResult).where(
            SimulationResult.id == task_id,
            SimulationResult.user_id == user.id
        )
    )
    sim = result.scalar_one_or_none()

    if not sim:
        raise HTTPException(404, "Simulation not found")

    return {
        "task_id": task_id,
        "status": sim.status,
        "results": sim.results if sim.status == "completed" else None,
        "created_at": sim.created_at.isoformat()
    }


@router.get("/history")
async def get_simulation_history(
    limit: int = 20,
    offset: int = 0,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get user's simulation history"""
    from sqlalchemy import select
    result = await db.execute(
        select(SimulationResult)
        .where(SimulationResult.user_id == user.id)
        .order_by(SimulationResult.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    sims = result.scalars().all()
    return {"simulations": [{"id": s.id, "type": s.sim_type, "status": s.status,
                              "score": s.results.get("fidelity"), "created_at": s.created_at.isoformat()}
                             for s in sims]}
