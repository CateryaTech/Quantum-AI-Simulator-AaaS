"""
Billing & Monetization Routes
Stripe (fiat) + NOWPayments (crypto) integration
"""

import stripe
import httpx
import json
import hashlib
import hmac
import logging
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional

from backend.core.config import settings
from backend.core.database import get_db, User, SubscriptionTier
from backend.middleware.auth import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)

stripe.api_key = settings.STRIPE_SECRET_KEY

TIER_PRICES = {
    SubscriptionTier.BASIC: {
        "stripe_price_id": settings.STRIPE_PRICE_BASIC,
        "amount_usd": 29,
        "name": "Basic Plan",
        "features": ["100 simulations/month", "Ethical audits", "PDF reports", "Email support"]
    },
    SubscriptionTier.PREMIUM: {
        "stripe_price_id": settings.STRIPE_PRICE_PREMIUM,
        "amount_usd": 99,
        "name": "Premium Plan",
        "features": ["Unlimited simulations", "All audit types", "Blockchain certificates",
                     "API access", "SHAP explainability", "Priority support"]
    },
    SubscriptionTier.INSTITUTIONAL: {
        "stripe_price_id": settings.STRIPE_PRICE_INSTITUTIONAL,
        "amount_usd": 499,
        "name": "Institutional Plan",
        "features": ["Everything in Premium", "Custom integrations", "SLA 99.9%",
                     "Dedicated support", "White-label option", "EU AI Act consulting"]
    }
}

CRYPTO_ADDRESSES = {
    "BTC": settings.BTC_ADDRESS,
    "ETH": settings.ETH_ADDRESS,
    "SOL": settings.SOL_ADDRESS,
}


class SubscribeStripeRequest(BaseModel):
    tier: str  # basic/premium/institutional
    success_url: str = "https://app.cateryatech.com/billing/success"
    cancel_url: str = "https://app.cateryatech.com/billing/cancel"


class CryptoPaymentRequest(BaseModel):
    tier: str
    currency: str = "ETH"  # BTC/ETH/SOL/USDT etc.


@router.get("/plans")
async def get_plans():
    """Get available subscription plans"""
    return {
        "plans": [
            {
                "tier": "free",
                "name": "Free",
                "price_usd": 0,
                "features": ["5 simulations/month", "Basic bias check", "Community support"],
                "cta": "Get Started"
            },
            {
                "tier": "basic",
                "price_usd": 29,
                **TIER_PRICES[SubscriptionTier.BASIC],
                "cta": "Subscribe"
            },
            {
                "tier": "premium",
                "price_usd": 99,
                **TIER_PRICES[SubscriptionTier.PREMIUM],
                "cta": "Subscribe",
                "badge": "Most Popular"
            },
            {
                "tier": "institutional",
                "price_usd": 499,
                **TIER_PRICES[SubscriptionTier.INSTITUTIONAL],
                "cta": "Contact Sales"
            }
        ],
        "crypto_accepted": list(CRYPTO_ADDRESSES.keys()),
        "wallets": CRYPTO_ADDRESSES
    }


@router.post("/subscribe/stripe")
async def subscribe_stripe(
    req: SubscribeStripeRequest,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Create Stripe checkout session for subscription"""
    tier_map = {
        "basic": SubscriptionTier.BASIC,
        "premium": SubscriptionTier.PREMIUM,
        "institutional": SubscriptionTier.INSTITUTIONAL,
    }

    tier = tier_map.get(req.tier)
    if not tier:
        raise HTTPException(400, f"Invalid tier: {req.tier}")

    plan = TIER_PRICES[tier]

    try:
        # Create or get Stripe customer
        if not user.stripe_customer_id:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.name,
                metadata={"user_id": user.id}
            )
            user.stripe_customer_id = customer.id
            await db.commit()

        # Create checkout session
        session = stripe.checkout.Session.create(
            customer=user.stripe_customer_id,
            mode="subscription",
            line_items=[{"price": plan["stripe_price_id"], "quantity": 1}],
            success_url=req.success_url + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=req.cancel_url,
            metadata={"user_id": user.id, "tier": req.tier},
            allow_promotion_codes=True,
        )

        return {
            "checkout_url": session.url,
            "session_id": session.id,
            "tier": req.tier,
            "amount_usd": plan["amount_usd"]
        }

    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {e}")
        raise HTTPException(500, f"Payment error: {str(e)}")


@router.post("/subscribe/crypto")
async def subscribe_crypto(
    req: CryptoPaymentRequest,
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Create crypto payment invoice via NOWPayments.
    Supports 350+ cryptocurrencies.
    """
    tier_map = {
        "basic": (29, SubscriptionTier.BASIC),
        "premium": (99, SubscriptionTier.PREMIUM),
        "institutional": (499, SubscriptionTier.INSTITUTIONAL),
    }

    if req.tier not in tier_map:
        raise HTTPException(400, f"Invalid tier: {req.tier}")

    amount_usd, tier = tier_map[req.tier]

    # If NOWPayments key available, create real invoice
    if settings.NOWPAYMENTS_API_KEY:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.nowpayments.io/v1/payment",
                headers={"x-api-key": settings.NOWPAYMENTS_API_KEY},
                json={
                    "price_amount": amount_usd,
                    "price_currency": "usd",
                    "pay_currency": req.currency.lower(),
                    "order_id": f"{user.id}:{req.tier}",
                    "order_description": f"Quantum-Ethical AI AaaS - {req.tier.capitalize()} Plan",
                    "ipn_callback_url": "https://api.cateryatech.com/api/v1/billing/webhook/crypto",
                }
            )
            if response.status_code == 201:
                data = response.json()
                return {
                    "payment_id": data["payment_id"],
                    "pay_address": data["pay_address"],
                    "pay_amount": data["pay_amount"],
                    "pay_currency": data["pay_currency"],
                    "status": data["payment_status"],
                    "expires_at": data.get("expiration_estimate_date"),
                }

    # Fallback: direct wallet addresses
    return {
        "mock": True,
        "message": "Send payment to the wallet address below",
        "currency": req.currency,
        "amount_usd": amount_usd,
        "wallet_address": CRYPTO_ADDRESSES.get(req.currency, settings.ETH_ADDRESS),
        "memo": f"QEAI-{user.id[:8]}-{req.tier}",
        "instructions": "After payment, email receipt to cateryatech@proton.me with your account email",
        "manual_upgrade_contact": "cateryatech@proton.me"
    }


@router.post("/webhook/stripe")
async def stripe_webhook(request: Request, stripe_signature: str = Header(None)):
    """Handle Stripe subscription webhooks"""
    payload = await request.body()

    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(400, "Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(400, "Invalid signature")

    db_gen = get_db()
    db = await db_gen.__anext__()

    try:
        if event["type"] == "customer.subscription.created":
            await _handle_subscription_created(event["data"]["object"], db)
        elif event["type"] == "customer.subscription.deleted":
            await _handle_subscription_cancelled(event["data"]["object"], db)
        elif event["type"] == "invoice.payment_failed":
            await _handle_payment_failed(event["data"]["object"], db)
    finally:
        await db.close()

    return {"received": True}


@router.post("/webhook/crypto")
async def crypto_webhook(request: Request):
    """Handle NOWPayments IPN webhook"""
    payload = await request.body()
    sig = request.headers.get("x-nowpayments-sig")

    # Verify signature
    expected = hmac.new(
        settings.NOWPAYMENTS_IPN_SECRET.encode(),
        payload,
        hashlib.sha512
    ).hexdigest()

    if sig != expected:
        raise HTTPException(400, "Invalid signature")

    data = json.loads(payload)
    if data.get("payment_status") == "finished":
        order_id = data.get("order_id", ":")
        user_id, tier = order_id.split(":", 1)

        db_gen = get_db()
        db = await db_gen.__anext__()
        try:
            from sqlalchemy import select
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if user:
                tier_map = {"basic": SubscriptionTier.BASIC, "premium": SubscriptionTier.PREMIUM,
                            "institutional": SubscriptionTier.INSTITUTIONAL}
                user.tier = tier_map.get(tier, SubscriptionTier.FREE)
                await db.commit()
                logger.info(f"User {user_id} upgraded to {tier} via crypto")
        finally:
            await db.close()

    return {"received": True}


@router.get("/status")
async def billing_status(
    db=Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get current user's billing status"""
    plan = TIER_PRICES.get(user.tier, {})
    limits = {
        SubscriptionTier.FREE: 5,
        SubscriptionTier.BASIC: 100,
        SubscriptionTier.PREMIUM: -1,
        SubscriptionTier.INSTITUTIONAL: -1,
    }

    return {
        "tier": user.tier.value,
        "plan_name": plan.get("name", "Free"),
        "sim_count_month": user.sim_count_month,
        "sim_limit": limits.get(user.tier, 5),
        "stripe_customer_id": user.stripe_customer_id,
        "manage_url": f"https://billing.stripe.com/p/login/{settings.STRIPE_SECRET_KEY[:20]}",
    }


async def _handle_subscription_created(subscription, db):
    from sqlalchemy import select
    customer_id = subscription["customer"]
    result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
    user = result.scalar_one_or_none()
    if user:
        price_id = subscription["items"]["data"][0]["price"]["id"]
        tier_by_price = {
            settings.STRIPE_PRICE_BASIC: SubscriptionTier.BASIC,
            settings.STRIPE_PRICE_PREMIUM: SubscriptionTier.PREMIUM,
            settings.STRIPE_PRICE_INSTITUTIONAL: SubscriptionTier.INSTITUTIONAL,
        }
        user.tier = tier_by_price.get(price_id, SubscriptionTier.FREE)
        user.stripe_subscription_id = subscription["id"]
        await db.commit()
        logger.info(f"User {user.id} subscribed: {user.tier}")


async def _handle_subscription_cancelled(subscription, db):
    from sqlalchemy import select
    result = await db.execute(
        select(User).where(User.stripe_subscription_id == subscription["id"])
    )
    user = result.scalar_one_or_none()
    if user:
        user.tier = SubscriptionTier.FREE
        await db.commit()
        logger.info(f"User {user.id} downgraded to free")


async def _handle_payment_failed(invoice, db):
    logger.warning(f"Payment failed for customer: {invoice.get('customer')}")
    # Could send email notification here
