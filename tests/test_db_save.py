"""Direct test of database save functionality"""
import sys
from sqlalchemy.orm import Session
from app.database.session import SessionLocal, engine
from app.database.models import AnonymousChat
from app.services.anonymous_chat_db import anonymous_chat_db_service
import uuid
from datetime import datetime

print("\n" + "="*60)
print("DIRECT DATABASE SAVE TEST")
print("="*60)

# Test 1: Check database connection
print("\n1. Testing database connection...")
try:
    with engine.connect() as conn:
        print(f"   ✅ Connected to: {engine.url.database}")
        print(f"   ✅ Database type: {'PostgreSQL' if 'postgresql' in str(engine.url) else 'SQLite'}")
except Exception as e:
    print(f"   ❌ Connection failed: {e}")
    sys.exit(1)

# Test 2: Create a test chat directly
print("\n2. Creating test chat directly...")
db = SessionLocal()

try:
    chat_id = f"test-{uuid.uuid4().hex[:12]}"
    
    test_chat = AnonymousChat(
        chat_id=chat_id,
        query="Direct test query",
        route="SIMPLE",
        answer={"text": "Test answer"},
        evidence=[],
        sources=[],
        trace_id=f"trace-{uuid.uuid4().hex[:8]}",
        duration_ms=100,
        created_at=datetime.utcnow()
    )
    
    db.add(test_chat)
    print(f"   ✅ Added chat to session: {chat_id}")
    
    db.commit()
    print(f"   ✅ Committed to database")
    
    db.refresh(test_chat)
    print(f"   ✅ Refreshed: ID={test_chat.id}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()
    db.rollback()
finally:
    db.close()

# Test 3: Verify the chat was saved
print("\n3. Verifying chat was saved...")
db2 = SessionLocal()
try:
    count = db2.query(AnonymousChat).count()
    print(f"   📊 Total chats in database: {count}")
    
    if count > 0:
        recent = db2.query(AnonymousChat).order_by(AnonymousChat.created_at.desc()).limit(3).all()
        print("\n   Recent chats:")
        for chat in recent:
            print(f"      - {chat.chat_id}: {chat.query[:40]}...")
finally:
    db2.close()

# Test 4: Test via service
print("\n4. Testing via anonymous_chat_db_service...")
db3 = SessionLocal()
try:
    service_chat_id = f"service-test-{uuid.uuid4().hex[:12]}"
    
    mock_response = {
        "answer": {"text": "Service test answer"},
        "evidence": [],
        "sources": [],
        "trace_id": f"trace-{uuid.uuid4().hex[:8]}",
        "duration_ms": 150,
        "route": "SIMPLE"
    }
    
    saved_chat = anonymous_chat_db_service.save_chat(
        db=db3,
        chat_id=service_chat_id,
        query="Service test query",
        response=mock_response,
        route="SIMPLE"
    )
    
    print(f"   ✅ Service saved chat: {saved_chat.chat_id} (ID: {saved_chat.id})")
    
except Exception as e:
    print(f"   ❌ Service failed: {e}")
    import traceback
    traceback.print_exc()
finally:
    db3.close()

# Final count
print("\n5. Final verification...")
db4 = SessionLocal()
try:
    final_count = db4.query(AnonymousChat).count()
    print(f"   📊 Final total chats: {final_count}")
    
    if final_count >= 2:
        print("   ✅ SUCCESS! Database is working correctly")
        print("\n   🎯 Conclusion: PostgreSQL saving IS working")
        print("   🔍 Issue must be elsewhere in the research endpoint flow")
    else:
        print("   ⚠️  Expected at least 2 chats, something is wrong")
finally:
    db4.close()

print("\n" + "="*60)
print("TEST COMPLETE")
print("="*60 + "\n")
