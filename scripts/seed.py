#!/usr/bin/env python3
"""
scripts/seed.py — Seed demo users and sample data
Run: python scripts/seed.py
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.core.database import AsyncSessionLocal, User, SubscriptionTier, UserRole
from backend.services.quantum_service import QuantumSimulator
from backend.services.audit_service import EthicalAuditor
import uuid


async def seed():
    print("🌱 Seeding database...")

    sim = QuantumSimulator()
    auditor = EthicalAuditor()

    async with AsyncSessionLocal() as db:
        # Demo users
        users = [
            User(id=str(uuid.uuid4()), email="admin@cateryatech.com", name="Admin",
                 role=UserRole.ADMIN, tier=SubscriptionTier.INSTITUTIONAL, is_active=True),
            User(id=str(uuid.uuid4()), email="premium@demo.com", name="Premium User",
                 role=UserRole.USER, tier=SubscriptionTier.PREMIUM, is_active=True),
            User(id=str(uuid.uuid4()), email="basic@demo.com", name="Basic User",
                 role=UserRole.USER, tier=SubscriptionTier.BASIC, is_active=True),
            User(id=str(uuid.uuid4()), email="free@demo.com", name="Free User",
                 role=UserRole.USER, tier=SubscriptionTier.FREE, is_active=True),
        ]

        for u in users:
            existing = await db.get(User, u.id)
            if not existing:
                db.add(u)
        await db.commit()

        print(f"  ✅ {len(users)} demo users created")

    print("  🌱 Seed complete! Demo accounts:")
    print("     admin@cateryatech.com (Institutional)")
    print("     premium@demo.com (Premium)")
    print("     basic@demo.com (Basic)")
    print("     free@demo.com (Free)")


if __name__ == "__main__":
    asyncio.run(seed())
