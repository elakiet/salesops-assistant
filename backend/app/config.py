import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("SALES_DB", BASE_DIR / "data" / "sales.db"))
DOCS_DIR = Path(os.getenv("DOCS_DIR", BASE_DIR / "data" / "docs"))
TICKETS_PATH = Path(os.getenv("TICKETS_PATH", BASE_DIR / "data" / "tickets.jsonl"))
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
MAX_ROWS = 50
MAX_TOOL_ROUNDS = 5
