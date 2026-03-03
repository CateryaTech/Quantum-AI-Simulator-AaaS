"""
Pipeline Routes — Multi-Agent Autonomous Workflow
Full pipeline: Simulate → Audit → LLM Analysis → Certify → Export
"""

import uuid
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy import select

from backend.core.database import get_db, User, SubscriptionTier, SimulationResult, AuditResult
from backend.middleware.auth import get_current_user, require_tier
from backend.services.multi_agent_service import orchestrator
from backend.models.schemas import PipelineRequest, PipelineStatus

router = APIRouter()
logger = logging.getLogger(__name__)

# In-memory pipeline status store (use Redis in production)
_pipeline_store: dict = {}


@router.post("/run", summary="Run full autonomous pipeline")
async def run_pipeline(
    req: PipelineRequest,
    background_tasks: BackgroundTasks,
    db=Depends(get_db),
    user: User = Depends(require_tier(
        SubscriptionTier.PREMIUM,
        SubscriptionTier.INSTITUTIONAL
    )),
):
    """
    Runs the complete autonomous workflow:

    1. 🔬 **Quantum Simulation** (QAOA / VQE / Quantum NN)
    2. ⚖️ **Ethical Audit** (bias, privacy, compliance)
    3. 🤖 **LLM Analysis** (Groq Mixtral — natural language insights)
    4. 🔗 **Blockchain Certificate** (if score ≥ 60)
    5. 📄 **Report** (structured JSON + PDF available via /export)

    Returns immediately with `pipeline_id`. Poll `/pipeline/status/{id}` for progress.

    **Requires: Premium or Institutional plan**
    """
    pipeline_id = str(uuid.uuid4())

    _pipeline_store[pipeline_id] = {
        "pipeline_id": pipeline_id,
        "status": "queued",
        "user_id": user.id,
        "steps_completed": [],
        "current_step": "queued",
        "result": None,
        "error": None,
        "created_at": datetime.utcnow().isoformat(),
        "completed_at": None,
    }

    background_tasks.add_task(
        _execute_pipeline, pipeline_id, req, user, db
    )

    return {
        "pipeline_id": pipeline_id,
        "status": "queued",
        "poll_url": f"/api/v1/pipeline/status/{pipeline_id}",
        "message": "Pipeline started. Poll status URL every 2-5 seconds.",
        "estimated_time_seconds": _estimate_time(req.sim_params.get("n_qubits", 4))
    }


@router.get("/status/{pipeline_id}", response_model=PipelineStatus)
async def get_pipeline_status(
    pipeline_id: str,
    user: User = Depends(get_current_user),
):
    """Poll pipeline execution status"""
    state = _pipeline_store.get(pipeline_id)
    if not state:
        raise HTTPException(404, "Pipeline not found")
    if state.get("user_id") != user.id and user.role.value != "admin":
        raise HTTPException(403, "Access denied")
    return state


@router.get("/history")
async def pipeline_history(
    limit: int = 10,
    user: User = Depends(get_current_user),
):
    """Get user's pipeline run history"""
    user_pipelines = [
        {k: v for k, v in p.items() if k != "user_id"}
        for p in _pipeline_store.values()
        if p.get("user_id") == user.id
    ]
    user_pipelines.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return {"pipelines": user_pipelines[:limit], "total": len(user_pipelines)}


@router.post("/quick")
async def quick_pipeline(
    req: PipelineRequest,
    db=Depends(get_db),
    user: User = Depends(require_tier(SubscriptionTier.PREMIUM, SubscriptionTier.INSTITUTIONAL)),
):
    """
    Synchronous pipeline for small circuits (n_qubits ≤ 6).
    Returns full result immediately. For larger circuits, use /pipeline/run.
    """
    n_qubits = req.sim_params.get("n_qubits", 4)
    if n_qubits > 6:
        raise HTTPException(
            400,
            f"Quick pipeline limited to ≤6 qubits. Got {n_qubits}. Use /pipeline/run for async."
        )

    result = await orchestrator.run_full_pipeline(
        sim_type=req.sim_type.value,
        sim_params=req.sim_params,
        sector=req.sector.value,
        user_id=user.id,
    )
    return result


async def _execute_pipeline(pipeline_id: str, req: PipelineRequest, user: User, db):
    """Background task executing the full pipeline"""
    store = _pipeline_store[pipeline_id]
    try:
        store["status"] = "running"
        store["current_step"] = "simulation"

        result = await orchestrator.run_full_pipeline(
            sim_type=req.sim_type.value,
            sim_params=req.sim_params,
            sector=req.sector.value,
            user_id=user.id,
        )

        store["steps_completed"] = ["simulation", "audit", "llm_analysis"]
        if "certificate" in result:
            store["steps_completed"].append("certificate")

        store["status"] = "completed"
        store["current_step"] = None
        store["result"] = result
        store["completed_at"] = datetime.utcnow().isoformat()

        # Notify via email if requested
        if req.notify_email:
            await _send_completion_email(req.notify_email, pipeline_id, result)

    except Exception as e:
        logger.error(f"Pipeline {pipeline_id} failed: {e}")
        store["status"] = "failed"
        store["current_step"] = None
        store["error"] = str(e)
        store["completed_at"] = datetime.utcnow().isoformat()


def _estimate_time(n_qubits: int) -> int:
    """Rough estimate in seconds"""
    if n_qubits <= 4: return 5
    if n_qubits <= 8: return 15
    if n_qubits <= 12: return 45
    return 120


async def _send_completion_email(email: str, pipeline_id: str, result: dict):
    """Send completion notification (stub — integrate SendGrid/SES in production)"""
    score = result.get("audit", {}).get("overall_score", 0)
    logger.info(f"[EMAIL stub] To {email}: Pipeline {pipeline_id} complete. Score: {score}/100")
    # In production:
    # import sendgrid; sg = SendGridAPIClient(api_key=settings.SENDGRID_KEY)
    # sg.send(Mail(from_email="noreply@cateryatech.com", to_emails=email, ...))
