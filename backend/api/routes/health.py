"""Health check endpoints"""
from fastapi import APIRouter
from datetime import datetime

router = APIRouter()

@router.get("/")
async def health():
    return {"status": "ok", "service": "Quantum-Ethical AI AaaS", "timestamp": datetime.utcnow().isoformat()}

@router.get("/ready")
async def ready():
    return {"ready": True}
