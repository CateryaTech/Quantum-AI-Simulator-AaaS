"""Auth routes - JWT token endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta
from backend.core.config import settings
from backend.core.database import get_db, User
from backend.middleware.auth import get_current_user

router = APIRouter()

class LoginRequest(BaseModel):
    email: str
    password: str  # In production: use Auth0, not password auth

@router.post("/token")
async def login(req: LoginRequest, db=Depends(get_db)):
    """Demo token endpoint - use Auth0 in production"""
    from sqlalchemy import select
    import uuid
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()
    if not user:
        user = User(id=str(uuid.uuid4()), email=req.email, name=req.email.split("@")[0])
        db.add(user)
        await db.commit()
    
    token = jwt.encode(
        {"sub": user.id, "email": user.email, "exp": datetime.utcnow() + timedelta(hours=24)},
        settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM
    )
    return {"access_token": token, "token_type": "Bearer", "user_id": user.id}

@router.get("/me")
async def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "tier": user.tier.value, "role": user.role.value}
