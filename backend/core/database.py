"""
Database Models - SQLAlchemy async ORM
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey, Enum
from datetime import datetime
from typing import Optional, List
import enum
import uuid

from backend.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"
    AUDITOR = "auditor"


class SubscriptionTier(str, enum.Enum):
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"
    INSTITUTIONAL = "institutional"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255))
    auth0_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.USER)
    tier: Mapped[SubscriptionTier] = mapped_column(Enum(SubscriptionTier), default=SubscriptionTier.FREE)
    stripe_customer_id: Mapped[Optional[str]] = mapped_column(String(255))
    stripe_subscription_id: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sim_count_month: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    simulations: Mapped[List["SimulationResult"]] = relationship(back_populates="user")
    audits: Mapped[List["AuditResult"]] = relationship(back_populates="user")
    certificates: Mapped[List["EthicalCertificate"]] = relationship(back_populates="user")


class SimulationResult(Base):
    __tablename__ = "simulation_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    sim_type: Mapped[str] = mapped_column(String(100))  # qaoa, quantum_nn, vqe
    params: Mapped[dict] = mapped_column(JSON)
    results: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255))
    execution_time_ms: Mapped[Optional[float]] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="simulations")
    audit: Mapped[Optional["AuditResult"]] = relationship(back_populates="simulation", uselist=False)


class AuditResult(Base):
    __tablename__ = "audit_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    simulation_id: Mapped[Optional[str]] = mapped_column(ForeignKey("simulation_results.id"))
    sector: Mapped[str] = mapped_column(String(100))  # finance, healthcare, defi
    bias_score: Mapped[Optional[float]] = mapped_column(Float)
    fairness_score: Mapped[Optional[float]] = mapped_column(Float)
    privacy_score: Mapped[Optional[float]] = mapped_column(Float)
    eu_ai_act_compliant: Mapped[bool] = mapped_column(Boolean, default=False)
    gdpr_compliant: Mapped[bool] = mapped_column(Boolean, default=False)
    overall_score: Mapped[Optional[float]] = mapped_column(Float)
    detailed_report: Mapped[dict] = mapped_column(JSON)
    recommendations: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="audits")
    simulation: Mapped[Optional["SimulationResult"]] = relationship(back_populates="audit")
    certificate: Mapped[Optional["EthicalCertificate"]] = relationship(back_populates="audit", uselist=False)


class EthicalCertificate(Base):
    __tablename__ = "ethical_certificates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    audit_id: Mapped[str] = mapped_column(ForeignKey("audit_results.id"))
    token_id: Mapped[Optional[int]] = mapped_column(Integer)
    tx_hash: Mapped[Optional[str]] = mapped_column(String(255))
    ipfs_hash: Mapped[Optional[str]] = mapped_column(String(255))
    metadata_uri: Mapped[Optional[str]] = mapped_column(String(500))
    blockchain_network: Mapped[str] = mapped_column(String(100), default="ethereum")
    minted_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="certificates")
    audit: Mapped["AuditResult"] = relationship(back_populates="certificate")


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
