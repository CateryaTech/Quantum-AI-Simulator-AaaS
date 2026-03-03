"""
Rate Limiting & Quota Middleware
"""

from fastapi import HTTPException
from backend.core.database import User, SubscriptionTier
from backend.core.config import settings


SIM_LIMITS = {
    SubscriptionTier.FREE: settings.FREE_SIM_LIMIT,
    SubscriptionTier.BASIC: settings.BASIC_SIM_LIMIT,
    SubscriptionTier.PREMIUM: settings.PREMIUM_SIM_LIMIT,
    SubscriptionTier.INSTITUTIONAL: settings.INSTITUTIONAL_SIM_LIMIT,
}


async def check_sim_quota(user: User, db) -> None:
    """Check if user has remaining simulation quota"""
    limit = SIM_LIMITS.get(user.tier, 5)

    if limit == -1:  # unlimited
        return

    if user.sim_count_month >= limit:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Monthly simulation limit reached",
                "current": user.sim_count_month,
                "limit": limit,
                "tier": user.tier.value,
                "upgrade_url": "/api/v1/billing/plans",
                "message": f"Upgrade to Premium for unlimited simulations"
            }
        )
