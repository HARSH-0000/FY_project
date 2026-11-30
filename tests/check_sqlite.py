import sqlite3
import os

sqlite_path = 'data/irium.db'
print(f"\nChecking SQLite database at: {sqlite_path}")
print("="*60)

if os.path.exists(sqlite_path):
    print("SQLite database EXISTS")
    
    conn = sqlite3.connect(sqlite_path)
    cursor = conn.cursor()
    
    # Check if anonymous_chats table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='anonymous_chats'")
    if cursor.fetchone():
        print("\nanonymous_chats table EXISTS in SQLite")
        
        cursor.execute('SELECT COUNT(*) FROM anonymous_chats')
        count = cursor.fetchone()[0]
        print(f"Total chats: {count}")
        
        if count > 0:
            # Get recent chats
            cursor.execute('SELECT chat_id, query, created_at FROM anonymous_chats ORDER BY created_at DESC LIMIT 10')
            rows = cursor.fetchall()
            print(f"\nRecent chats:")
            for row in rows:
                print(f"  {row[0]}: {row[1][:50]}...")
            
            # Check for chat- prefix
            cursor.execute("SELECT COUNT(*) FROM anonymous_chats WHERE chat_id LIKE 'chat-%'")
            api_count = cursor.fetchone()[0]
            print(f"\nAPI chats (chat-*): {api_count}")
        else:
            print("Table is EMPTY")
    else:
        print("\nanonymous_chats table does NOT exist in SQLite")
    
    conn.close()
else:
    print(f"SQLite database NOT found")

print("="*60)
