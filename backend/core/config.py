"""
Core Configuration - Quantum-Ethical AI AaaS
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import secrets


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Quantum-Ethical AI AaaS"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = secrets.token_urlsafe(32)
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/quantum_ethical_ai"
    REDIS_URL: str = "redis://localhost:6379/0"
    MONGODB_URL: str = "mongodb://localhost:27017/quantum_ethical_ai"
    
    # Security
    JWT_SECRET: str = secrets.token_urlsafe(32)
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "https://app.cateryatech.com"]
    ALLOWED_HOSTS: List[str] = ["localhost", "cateryatech.com", "*.cateryatech.com"]
    
    # Auth0
    AUTH0_DOMAIN: str = ""
    AUTH0_API_AUDIENCE: str = ""
    AUTH0_CLIENT_ID: str = ""
    AUTH0_CLIENT_SECRET: str = ""
    
    # Stripe
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_PRICE_BASIC: str = "price_basic_monthly"
    STRIPE_PRICE_PREMIUM: str = "price_premium_monthly"
    STRIPE_PRICE_INSTITUTIONAL: str = "price_institutional_monthly"
    
    # NOWPayments (Crypto)
    NOWPAYMENTS_API_KEY: str = ""
    NOWPAYMENTS_IPN_SECRET: str = ""
    
    # Blockchain / Ethereum
    WEB3_PROVIDER_URL: str = "https://mainnet.infura.io/v3/YOUR_INFURA_KEY"
    PRIVATE_KEY: str = ""  # Never commit real key
    CONTRACT_ADDRESS: str = ""
    CHAIN_ID: int = 1  # 1=mainnet, 11155111=sepolia
    
    # AI/ML API Keys
    GROQ_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    TOGETHER_API_KEY: str = ""
    FIREWORKS_API_KEY: str = ""
    OLLAMA_API_KEY: str = ""
    
    # Wallet Addresses (for payment display)
    BTC_ADDRESS: str = "bc1qxwq5uwlpmjcjcq8h0ylmvzjktu8mtpe33cslk8"
    ETH_ADDRESS: str = "0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81"
    SOL_ADDRESS: str = "9GfH2m7foUKceYKV927EknXpK8HLnxqQzNevar1kPizU"
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Rate Limiting
    RATE_LIMIT_FREE: str = "10/minute"
    RATE_LIMIT_BASIC: str = "60/minute"
    RATE_LIMIT_PREMIUM: str = "300/minute"
    RATE_LIMIT_INSTITUTIONAL: str = "1000/minute"
    
    # Tier limits (simulations per month)
    FREE_SIM_LIMIT: int = 5
    BASIC_SIM_LIMIT: int = 100
    PREMIUM_SIM_LIMIT: int = -1  # unlimited
    INSTITUTIONAL_SIM_LIMIT: int = -1
    
    # Pricing (cents)
    PRICE_BASIC_CENTS: int = 2900
    PRICE_PREMIUM_CENTS: int = 9900
    PRICE_INSTITUTIONAL_CENTS: int = 49900
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
