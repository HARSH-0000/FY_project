import psycopg2

conn = psycopg2.connect(host='localhost', port=5433, database='irium_db', user='irium', password='root')
cursor = conn.cursor()

# Get total count
cursor.execute('SELECT COUNT(*) FROM anonymous_chats')
count = cursor.fetchone()[0]
print(f'\nTotal chats: {count}')

# Get recent chats
cursor.execute('''
    SELECT chat_id, query, route, created_at 
    FROM anonymous_chats 
    ORDER BY created_at DESC 
    LIMIT 5
''')

print('\nRecent chats:')
for row in cursor.fetchall():
    print(f'  {row[0]}: {row[1][:50]}... ({row[2]})')

# Check for API chats
cursor.execute("SELECT COUNT(*) FROM anonymous_chats WHERE chat_id LIKE 'chat-%'")
api_chats = cursor.fetchone()[0]
print(f'\nChats from API (chat-*): {api_chats}')

conn.close()
