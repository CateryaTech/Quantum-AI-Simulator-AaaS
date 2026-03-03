"""
Export Routes — PDF / HTML / JSON / CSV / Markdown
Tier gating:
  Free         → JSON only
  Basic        → JSON + HTML
  Premium      → All formats
  Institutional → All formats + custom branding
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select

from backend.core.database import get_db, AuditResult, SimulationResult, EthicalCertificate
from backend.core.database import User, SubscriptionTier
from backend.middleware.auth import get_current_user
from backend.services.export_service import export_report

router = APIRouter()

# Formats each tier can access
TIER_FORMATS = {
    SubscriptionTier.FREE:          {"json"},
    SubscriptionTier.BASIC:         {"json", "html", "markdown"},
    SubscriptionTier.PREMIUM:       {"json", "html", "pdf", "csv", "markdown"},
    SubscriptionTier.INSTITUTIONAL: {"json", "html", "pdf", "csv", "markdown"},
}


@router.get("/{audit_id}")
async def export_audit_report(
    audit_id: str,
    format: str = Query(default="json", description="pdf / html / json / csv / markdown"),
    include_simulation: bool = Query(default=True),
    include_certificate: bool = Query(default=False),
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Export audit report in the requested format.

    **Tier access:**
    - Free: JSON only
    - Basic: JSON, HTML, Markdown
    - Premium/Institutional: PDF, CSV + all above

    PDF reports include: executive scorecard, bias charts, privacy metrics,
    compliance tables, recommendations, and optional blockchain certificate.
    """
    # Tier check
    allowed = TIER_FORMATS.get(user.tier, {"json"})
    if format not in allowed:
        tier_required = "Premium" if format == "pdf" else "Basic"
        raise HTTPException(
            status_code=403,
            detail={
                "error": f"Format '{format}' requires {tier_required} plan or higher",
                "your_tier": user.tier.value,
                "allowed_formats": list(allowed),
                "upgrade_url": "/api/v1/billing/plans"
            }
        )

    # Fetch audit
    result = await db.execute(
        select(AuditResult).where(
            AuditResult.id == audit_id,
            AuditResult.user_id == user.id
        )
    )
    audit_rec = result.scalar_one_or_none()
    if not audit_rec:
        raise HTTPException(404, "Audit report not found")

    audit_data = audit_rec.detailed_report

    # Optionally fetch simulation
    sim_data = None
    if include_simulation and audit_rec.simulation_id:
        sim_result = await db.execute(
            select(SimulationResult).where(SimulationResult.id == audit_rec.simulation_id)
        )
        sim_rec = sim_result.scalar_one_or_none()
        if sim_rec:
            sim_data = sim_rec.results

    # Optionally fetch certificate
    cert_data = None
    if include_certificate:
        cert_result = await db.execute(
            select(EthicalCertificate).where(EthicalCertificate.audit_id == audit_id)
        )
        cert_rec = cert_result.scalar_one_or_none()
        if cert_rec:
            cert_data = {
                "success": cert_rec.tx_hash is not None,
                "tx_hash": cert_rec.tx_hash,
                "token_id": cert_rec.token_id,
                "network": cert_rec.blockchain_network,
                "metadata_uri": cert_rec.metadata_uri,
            }

    # Institutional: custom branding
    branding = None
    if user.tier == SubscriptionTier.INSTITUTIONAL:
        # Could fetch from user preferences table in production
        branding = {"name": user.name or "Your Organization"}

    try:
        content, content_type, filename = export_report(
            fmt=format,
            audit=audit_data,
            sim=sim_data,
            cert=cert_data,
            branding=branding
        )
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))

    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Audit-ID": audit_id,
            "X-Format": format,
        }
    )


@router.get("/{audit_id}/preview")
async def preview_report_html(
    audit_id: str,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Returns inline HTML preview (no download prompt).
    Available to all tiers.
    """
    result = await db.execute(
        select(AuditResult).where(
            AuditResult.id == audit_id,
            AuditResult.user_id == user.id
        )
    )
    audit_rec = result.scalar_one_or_none()
    if not audit_rec:
        raise HTTPException(404, "Audit not found")

    from backend.services.export_service import export_html
    html = export_html(audit_rec.detailed_report)

    return Response(content=html.encode(), media_type="text/html")


@router.get("/formats/available")
async def available_formats(user: User = Depends(get_current_user)):
    """Get list of export formats available to current tier"""
    allowed = TIER_FORMATS.get(user.tier, {"json"})
    all_formats = {
        "json":     {"label": "JSON",     "tier": "free",    "description": "Machine-readable raw data"},
        "html":     {"label": "HTML",     "tier": "basic",   "description": "Styled web report"},
        "markdown": {"label": "Markdown", "tier": "basic",   "description": "Plain text with formatting"},
        "pdf":      {"label": "PDF",      "tier": "premium", "description": "Professional printable report"},
        "csv":      {"label": "CSV",      "tier": "premium", "description": "Spreadsheet-compatible data"},
    }
    return {
        "tier": user.tier.value,
        "formats": [
            {**v, "format": k, "available": k in allowed}
            for k, v in all_formats.items()
        ],
        "upgrade_url": "/api/v1/billing/plans"
    }
