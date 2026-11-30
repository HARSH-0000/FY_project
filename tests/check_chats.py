try:
    from app.database.session import SessionLocal
    from app.database.models import AnonymousChat

    db = SessionLocal()

    # Check specific IDs
    test_ids = ['chat-70d7935db202', 'chat-2a93fe70a1c7']
    for chat_id in test_ids:
        chat = db.query(AnonymousChat).filter(AnonymousChat.chat_id == chat_id).first()
        print(f"{'✅ FOUND' if chat else '❌ NOT FOUND'}: {chat_id}")

    # Show all chats
    all_chats = db.query(AnonymousChat).all()
    print(f"\nTotal chats: {len(all_chats)}")
    for chat in all_chats:
        print(f"  - {chat.chat_id}: {chat.query[:40]}")

    db.close()
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
