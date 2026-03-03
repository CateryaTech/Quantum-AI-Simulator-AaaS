#!/usr/bin/env python3
"""
scripts/setup.py — One-command project setup
Run: python scripts/setup.py
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run(cmd, cwd=None):
    print(f"  $ {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd or ROOT)
    if result.returncode != 0:
        print(f"  ERROR: Command failed (exit {result.returncode})")
        sys.exit(1)


def main():
    print("=" * 60)
    print("  Quantum-Ethical AI AaaS — Project Setup")
    print("  CATERYA Tech | cateryatech@proton.me")
    print("=" * 60)

    # 1. Copy .env
    env_example = ROOT / ".env.example"
    env_file = ROOT / ".env"
    if not env_file.exists():
        shutil.copy(env_example, env_file)
        print("\n✅ Created .env from .env.example")
        print("   ⚠️  IMPORTANT: Edit .env and fill in your API keys before continuing!")
        input("\n   Press Enter when .env is configured...")
    else:
        print("\n✅ .env already exists")

    # 2. Install Python deps
    print("\n📦 Installing Python dependencies...")
    run("pip install -r requirements.txt")

    # 3. Start Docker services
    print("\n🐳 Starting Docker services (db + redis)...")
    run("docker-compose up -d db redis")

    import time; time.sleep(3)

    # 4. Run DB migrations
    print("\n🗄️  Running database migrations...")
    run("alembic upgrade head")

    # 5. Seed demo data
    print("\n🌱 Seeding demo data...")
    run("python scripts/seed.py")

    print("\n" + "=" * 60)
    print("  ✅ Setup complete!")
    print()
    print("  Start the server:")
    print("    uvicorn backend.main:app --reload")
    print()
    print("  Or full stack with Docker:")
    print("    docker-compose up -d")
    print()
    print("  API docs: http://localhost:8000/docs")
    print("  Demo app: streamlit run streamlit_demo.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
