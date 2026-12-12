"""Creates demo_user with 12 realistic Bug Genome records.  Run from repo root:  python scripts/seed_genome.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.growth.seed import seed_demo_user

if __name__ == "__main__":
    n = seed_demo_user("demo_user")
    print(f"Seeded demo_user with {n} genome records.")