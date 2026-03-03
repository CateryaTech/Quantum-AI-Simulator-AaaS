"""Certificate routes"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.core.database import get_db, AuditResult, EthicalCertificate, User
from backend.middleware.auth import get_current_user, require_tier
from backend.core.database import SubscriptionTier
from backend.services.blockchain_service import blockchain_service
from sqlalchemy import select

router = APIRouter()

class CertifyRequest(BaseModel):
    recipient: str = ""

@router.post("/{audit_id}")
async def mint_certificate(
    audit_id: str,
    req: CertifyRequest,
    db=Depends(get_db),
    user: User = Depends(require_tier(SubscriptionTier.PREMIUM, SubscriptionTier.INSTITUTIONAL))
):
    result = await db.execute(select(AuditResult).where(AuditResult.id == audit_id, AuditResult.user_id == user.id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(404, "Audit not found")
    
    cert = await blockchain_service.mint_certificate(audit.detailed_report, req.recipient or user.email)
    
    if cert.get("success"):
        import uuid
        cert_record = EthicalCertificate(
            id=str(uuid.uuid4()), user_id=user.id, audit_id=audit_id,
            tx_hash=cert.get("tx_hash"), token_id=cert.get("token_id"),
            blockchain_network=cert.get("network", "ethereum")
        )
        db.add(cert_record)
        await db.commit()
    
    return cert

@router.get("/{cert_id}/verify")
async def verify_certificate(cert_id: str, db=Depends(get_db)):
    result = await db.execute(select(EthicalCertificate).where(EthicalCertificate.id == cert_id))
    cert = result.scalar_one_or_none()
    if not cert:
        raise HTTPException(404, "Certificate not found")
    return await blockchain_service.verify_certificate(cert.tx_hash or "")
