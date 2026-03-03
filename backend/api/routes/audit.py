"""Audit routes - returns existing audit reports"""
from fastapi import APIRouter, Depends, HTTPException
from backend.core.database import get_db, AuditResult, User
from backend.middleware.auth import get_current_user
from sqlalchemy import select

router = APIRouter()

@router.get("/{audit_id}")
async def get_audit(audit_id: str, db=Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(AuditResult).where(AuditResult.id == audit_id, AuditResult.user_id == user.id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(404, "Audit not found")
    return audit.detailed_report

@router.get("/")
async def list_audits(db=Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(AuditResult).where(AuditResult.user_id == user.id).limit(20))
    return [{"id": a.id, "sector": a.sector, "score": a.overall_score, "created_at": a.created_at.isoformat()} for a in result.scalars()]
