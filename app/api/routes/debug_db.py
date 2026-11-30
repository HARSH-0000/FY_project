"""Debug endpoint to check database configuration"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db, engine

router = APIRouter()

@router.get("/api/debug/db-info")
async def get_db_info(db: Session = Depends(get_db)):
    """Get database configuration information"""
    return {
        "module_engine_url": str(engine.url),
        "module_engine_dialect": engine.dialect.name,
        "module_engine_database": engine.url.database,
        "session_bind_url": str(db.bind.url),
        "session_bind_dialect": db.bind.dialect.name,
        "session_bind_database": db.bind.url.database,
        "are_same": (db.bind == engine)
    }
