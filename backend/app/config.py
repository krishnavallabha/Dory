import os
from pathlib import Path

from dotenv import load_dotenv

# The .env file sits at the repository root, next to .env.example.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def get(name, default=""):
    # Read at call time, so tests and settings changes take effect without a restart.
    return os.environ.get(name, default).strip()


def database_path():
    return get("DATABASE_PATH") or "dory.db"
