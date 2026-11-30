"""Test PostgreSQL connection"""
import psycopg2

print("\n" + "="*60)
print("Testing PostgreSQL Connection")
print("="*60)
print("\nConnection details:")
print("  Host: localhost")
print("  Port: 5433")
print("  Database: irium_db")
print("  User: irium")
print("  Password: root")
print()

try:
    conn = psycopg2.connect(
        host='localhost',
        port=5433,
        database='irium_db',
        user='irium',
        password='root',
        connect_timeout=5
    )
    
    cursor = conn.cursor()
    
    # Test query
    cursor.execute('SELECT version()')
    version = cursor.fetchone()[0]
    print("✅ CONNECTION SUCCESSFUL!")
    print(f"PostgreSQL version: {version[:80]}...")
    
    # Check tables
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name
    """)
    
    tables = cursor.fetchall()
    print(f"\n📊 Found {len(tables)} tables:")
    for table in tables:
        print(f"   - {table[0]}")
    
    # Check anonymous_chats
    try:
        cursor.execute('SELECT COUNT(*) FROM anonymous_chats')
        count = cursor.fetchone()[0]
        print(f"\n📈 Anonymous chats in PostgreSQL: {count}")
        
        if count > 0:
            cursor.execute('''
                SELECT chat_id, query, route, created_at 
                FROM anonymous_chats 
                ORDER BY created_at DESC 
                LIMIT 3
            ''')
            recent = cursor.fetchall()
            print("\nRecent chats:")
            for chat in recent:
                print(f"   - {chat[0]}: {chat[1][:40]}... ({chat[2]})")
    except Exception as e:
        print(f"\n⚠️  Could not query anonymous_chats: {e}")
    
    cursor.close()
    conn.close()
    
    print("\n" + "="*60)
    print("✅ PostgreSQL is READY TO USE!")
    print("="*60)
    print("\nNext step: Restart your application")
    print("  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
    print()
    
except psycopg2.OperationalError as e:
    print("❌ CONNECTION FAILED!")
    print(f"\nError: {e}")
    print("\n" + "="*60)
    print("TROUBLESHOOTING")
    print("="*60)
    print("\n1. Password still incorrect:")
    print("   - Open pgAdmin")
    print("   - Right-click server → Query Tool")
    print("   - Run: ALTER USER irium WITH PASSWORD 'root';")
    print()
    print("2. Database doesn't exist:")
    print("   - Run: CREATE DATABASE irium_db OWNER irium;")
    print()
    print("3. PostgreSQL not running:")
    print("   - Check Windows Services for PostgreSQL")
    print()
    
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    print(f"Error type: {type(e).__name__}")
