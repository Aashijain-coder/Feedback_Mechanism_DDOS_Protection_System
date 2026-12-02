from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# SQLite file-based DB; suitable for local and simple cloud deployments [file:1]
DB_URL = os.getenv("FEEDBACK_DB_URL", "sqlite:///./feedback.db")

# check_same_thread is needed for SQLite in multi-threaded FastAPI environments [web:1]
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    FastAPI dependency that yields a SQLAlchemy session
    and ensures it is closed after the request. [web:1]
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
