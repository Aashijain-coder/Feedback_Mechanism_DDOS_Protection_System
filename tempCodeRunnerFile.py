from pydantic import BaseModel
from typing import Optional, List
import sqlite3
from datetime import datetime

app = FastAPI(
    title="LUCID Tier-1 DDoS Feedback API",
    description="Collects detailed feedback for LUCID (Tier‑1) using a rich schema and stores it in SQLite.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)