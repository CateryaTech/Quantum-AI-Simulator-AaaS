"""
Auth Middleware - JWT + Auth0
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import httpx
import logging
from functools import lru_cache
from typing import Optional

from backend.core.config import settings
from backend.core.database import get_db, User, SubscriptionTier

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def get_auth0_public_keys():
    """Fetch Auth0 JWKS for token verification"""
    try:
        import httpx
        resp = httpx.get(f"https://{settings.AUTH0_DOMAIN}/.well-known/jwks.json")
        return resp.json()
    except Exception:
        return None


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db=Depends(get_db),
) -> User:
    """Validate JWT and return current user"""

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        # Try Auth0 JWT verification
        if settings.AUTH0_DOMAIN:
            payload = _verify_auth0_token(token)
        else:
            # Fallback: local JWT
            payload = jwt.decode(
                token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
            )

        auth0_id = payload.get("sub")
        email = payload.get("email", "")

        # Get or create user
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.auth0_id == auth0_id))
        user = result.scalar_one_or_none()

        if not user and email:
            result = await db.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()

        if not user:
            # Auto-create user
            import uuid
            user = User(
                id=str(uuid.uuid4()),
                email=email,
                name=payload.get("name", email.split("@")[0]),
                auth0_id=auth0_id,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)

        if not user.is_active:
            raise HTTPException(403, "Account deactivated")

        return user

    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(401, f"Invalid token: {e}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Auth error: {e}")
        raise HTTPException(500, "Authentication error")


def _verify_auth0_token(token: str) -> dict:
    """Verify Auth0 JWT with RS256"""
    jwks = get_auth0_public_keys()
    if not jwks:
        raise jwt.InvalidTokenError("Cannot fetch JWKS")

    header = jwt.get_unverified_header(token)
    kid = header.get("kid")

    key = None
    for k in jwks.get("keys", []):
        if k.get("kid") == kid:
            from jwt.algorithms import RSAAlgorithm
            key = RSAAlgorithm.from_jwk(k)
            break

    if not key:
        raise jwt.InvalidTokenError("Key not found")

    return jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=settings.AUTH0_API_AUDIENCE,
        issuer=f"https://{settings.AUTH0_DOMAIN}/"
    )


def require_tier(*tiers: SubscriptionTier):
    """Dependency to enforce subscription tier"""
    async def checker(user: User = Depends(get_current_user)):
        if user.tier not in tiers and user.role.value != "admin":
            tier_names = [t.value for t in tiers]
            raise HTTPException(
                403,
                f"This feature requires: {', '.join(tier_names)}. "
                f"Current plan: {user.tier.value}. Upgrade at /billing/plans"
            )
        return user
    return checker


def require_role(*roles):
    """Dependency to enforce user role"""
    async def checker(user: User = Depends(get_current_user)):
        if user.role.value not in roles:
            raise HTTPException(403, f"Requires role: {roles}")
        return user
    return checker
