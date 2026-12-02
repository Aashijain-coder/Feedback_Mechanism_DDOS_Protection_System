# feedback_api/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base  # Create tables
from .routes.feedback import router
    # Your LUCID routes

# Create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="LUCID Tier-1 DDoS Feedback API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MOUNT YOUR ROUTES (this was missing!)
app.include_router(router)

@app.get("/")
async def root():
    return {
        "message": "LUCID Tier-1 Feedback API ✅",
        "docs": "/docs",
        "endpoints": ["/feedback", "/feedback/summary", "/feedback/false-positives"]
    }
