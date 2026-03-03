"""
Celery App - Async task queue for quantum simulations
"""

from celery import Celery
from backend.core.config import settings

celery_app = Celery(
    "quantum_ethical_ai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["backend.tasks.simulation_tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_time_limit=300,  # 5 min max
    worker_max_tasks_per_child=100,
    result_expires=3600,
)


async def run_simulation_task(task_id: str, sim_type: str, params: dict, sector: str):
    """Submit task to Celery"""
    from backend.tasks.simulation_tasks import run_quantum_simulation
    run_quantum_simulation.apply_async(
        args=[task_id, sim_type, params, sector],
        task_id=task_id
    )
