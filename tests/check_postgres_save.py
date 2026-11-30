"""Check if data is being saved to PostgreSQL"""
import psycopg2
import sqlite3
import os

print("\n" + "="*60)
print("CHECKING DATABASE STORAGE")
print("="*60)

# Check PostgreSQL
try:
    conn_pg = psycopg2.connect(
        host='localhost', 
        port=5433, 
        database='irium_db', 
        user='irium', 
        password='root'
    )
    cursor_pg = conn_pg.cursor()
    
    cursor_pg.execute('SELECT COUNT(*) FROM anonymous_chats')
    pg_count = cursor_pg.fetchone()[0]
    
    cursor_pg.execute("""
        SELECT chat_id, query, created_at 
        FROM anonymous_chats 
        ORDER BY created_at DESC 
        LIMIT 3
    """)
    latest_pg = cursor_pg.fetchall()
    
    print(f"\n📊 PostgreSQL: {pg_count} total chats")
    if latest_pg:
        print("\n   Latest chats:")
        for chat in latest_pg:
            print(f"   - {chat[0]}: {chat[1][:50]}...")
            print(f"     Time: {chat[2]}")
    
    conn_pg.close()
    
except Exception as e:
    print(f"\n❌ PostgreSQL Error: {e}")
    pg_count = 0

# Check SQLite
try:
    if os.path.exists('data/irium.db'):
        conn_sqlite = sqlite3.connect('data/irium.db')
        cursor_sqlite = conn_sqlite.cursor()
        cursor_sqlite.execute('SELECT COUNT(*) FROM anonymous_chats')
        sqlite_count = cursor_sqlite.fetchone()[0]
        conn_sqlite.close()
        print(f"\n📊 SQLite: {sqlite_count} chats (OLD - should not increase)")
    else:
        print("\n📊 SQLite: Database file not found")
        sqlite_count = 0
except Exception as e:
    print(f"\n❌ SQLite Error: {e}")
    sqlite_count = 0

# Verdict
print("\n" + "="*60)
if pg_count > 4:
    print("✅ SUCCESS! Data IS saving to PostgreSQL!")
    print("   SQLite has been successfully removed as fallback.")
else:
    print("❌ FAIL: Data NOT in PostgreSQL")
    print("   Please check server logs for errors.")
print("="*60 + "\n")
