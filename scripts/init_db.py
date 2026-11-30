"""
Initialize database tables.
Run this script to create all required tables.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database.session import engine, Base
from app.database.models import (
    User,
    ChatSession,
    ChatMessage,
    AnonymousChat,
    ResearchJob,
    Evidence,
    Document
)
from app.core import logger


def init_database():
    """Create all database tables."""
    try:
        logger.info("Creating database tables...")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("✅ Database tables created successfully!")
        logger.info("Tables created:")
        logger.info("  - users")
        logger.info("  - chat_sessions")
        logger.info("  - chat_messages")
        logger.info("  - anonymous_chats (NEW)")
        logger.info("  - research_jobs")
        logger.info("  - evidence")
        logger.info("  - documents")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to create database tables: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Irium Database Initialization")
    print("=" * 60)
    print()
    
    success = init_database()
    
    print()
    if success:
        print("✅ Database initialization completed successfully!")
        print()
        print("Next steps:")
        print("1. Update .env with your PostgreSQL connection string")
        print("2. Uncomment DATABASE_URL in .env")
        print("3. Restart the server")
        print()
    else:
        print("❌ Database initialization failed!")
        print("Please check the error messages above.")
        sys.exit(1)
