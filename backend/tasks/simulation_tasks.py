"""
Celery Tasks - Quantum Simulation Workers
"""

import asyncio
import logging
from backend.core.celery_app import celery_app
from backend.services.quantum_service import quantum_simulator
from backend.services.audit_service import quantum_simulate_and_audit

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="run_quantum_simulation", max_retries=3)
def run_quantum_simulation(self, task_id: str, sim_type: str, params: dict, sector: str):
    """
    Async quantum simulation worker.
    Updates DB when complete.
    """
    try:
        self.update_state(state="STARTED", meta={"task_id": task_id, "sim_type": sim_type})

        # Run simulation
        result = None
        if sim_type == "qaoa":
            result = quantum_simulator.simulate_qaoa(
                n_qubits=params.get("n_qubits", 4),
                problem_graph=params.get("problem_graph", [[0, 1]]),
                gamma=params.get("gamma", 0.5),
                beta=params.get("beta", 0.3)
            )
        elif sim_type == "quantum_nn":
            result = quantum_simulator.simulate_quantum_nn(
                n_qubits=params.get("n_qubits", 4),
                layers=params.get("layers", 2)
            )
        elif sim_type == "vqe":
            result = quantum_simulator.simulate_vqe(
                n_qubits=params.get("n_qubits", 4),
                molecule=params.get("molecule", "H2")
            )
        else:
            raise ValueError(f"Unknown sim_type: {sim_type}")

        result_dict = {"id": task_id, **result.__dict__}
        audit = quantum_simulate_and_audit(result_dict, sector)

        # Update DB
        asyncio.run(_update_db(task_id, result_dict, audit))

        return {"status": "completed", "result": result_dict, "audit": audit}

    except Exception as exc:
        logger.error(f"Simulation task {task_id} failed: {exc}")
        asyncio.run(_mark_failed(task_id, str(exc)))
        raise self.retry(exc=exc, countdown=60)


async def _update_db(task_id: str, result: dict, audit: dict):
    from backend.core.database import AsyncSessionLocal, SimulationResult, AuditResult
    from sqlalchemy import select, update
    async with AsyncSessionLocal() as db:
        await db.execute(
            update(SimulationResult)
            .where(SimulationResult.id == task_id)
            .values(results=result, status="completed")
        )
        audit_record = AuditResult(
            id=audit["audit_id"],
            user_id="system",  # resolved from task
            simulation_id=task_id,
            sector=audit["sector"],
            overall_score=audit["overall_score"],
            detailed_report=audit,
        )
        db.add(audit_record)
        await db.commit()


async def _mark_failed(task_id: str, error: str):
    from backend.core.database import AsyncSessionLocal, SimulationResult
    from sqlalchemy import update
    async with AsyncSessionLocal() as db:
        await db.execute(
            update(SimulationResult)
            .where(SimulationResult.id == task_id)
            .values(status="failed", results={"error": error})
        )
        await db.commit()
