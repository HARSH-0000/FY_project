"""
Test script for conversation continuity and "What was my previous query?" functionality
"""
import requests
import json
import time
import uuid

BASE_URL = "http://localhost:8000"
CONVERSATION_ID = f"test-conv-{uuid.uuid4().hex[:8]}"

def test_query(query_text, conversation_history=None, test_name=""):
    """Send a query and display the response."""
    print(f"\n{'='*80}")
    print(f"TEST: {test_name}")
    print(f"{'='*80}")
    print(f"🔵 Query: {query_text}")
    print(f"💬 Conversation ID: {CONVERSATION_ID}")
    
    payload = {
        "query": query_text,
        "conversation_id": CONVERSATION_ID,
        "conversation_history": conversation_history or []
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/research",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            answer = result.get("answer", "No answer")
            route = result.get("route", "UNKNOWN")
            resolved_query = result.get("resolved_query", query_text)
            
            # Handle different answer formats
            if isinstance(answer, dict):
                if "summary" in answer:
                    answer_text = answer["summary"]
                elif "sections" in answer:
                    sections = answer.get("sections", [])
                    answer_text = "\n".join([s.get("content", "") for s in sections if isinstance(s, dict)])
                else:
                    answer_text = str(answer)
            else:
                answer_text = str(answer)
            
            print(f"✅ Status: {response.status_code}")
            print(f"📍 Route: {route}")
            print(f"🔄 Resolved Query: {resolved_query}")
            print(f"📝 Answer Preview: {answer_text[:300]}...")
            
            return {
                "role": "user",
                "content": query_text
            }, {
                "role": "assistant", 
                "content": answer_text
            }
        else:
            print(f"❌ Error {response.status_code}: {response.text[:200]}")
            return None, None
            
    except Exception as e:
        print(f"❌ Request failed: {e}")
        return None, None


def main():
    """Run conversation continuity tests."""
    print("""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║     IRIUM Conversation Continuity Test Suite                  ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝
""")
    
    # Track conversation history manually
    conversation_history = []
    
    # Test 1: Initial financial query
    print("\n📌 TEST 1: Initial Financial Query")
    user_turn1, assistant_turn1 = test_query(
        "What is EBITDA?",
        conversation_history,
        "Initial Query - Financial Concept"
    )
    if user_turn1 and assistant_turn1:
        conversation_history.append(user_turn1)
        conversation_history.append(assistant_turn1)
    
    time.sleep(2)
    
    # Test 2: Ask about previous query
    print("\n📌 TEST 2: Ask About Previous Query")
    user_turn2, assistant_turn2 = test_query(
        "What was my previous query?",
        conversation_history,
        "Meta-question: Previous Query"
    )
    if user_turn2 and assistant_turn2:
        conversation_history.append(user_turn2)
        conversation_history.append(assistant_turn2)
    
    time.sleep(2)
    
    # Test 3: Follow-up with "explain in detail"
    print("\n📌 TEST 3: Follow-up Elaboration")
    user_turn3, assistant_turn3 = test_query(
        "Explain in detail",
        conversation_history,
        "Follow-up: Elaborate on EBITDA"
    )
    if user_turn3 and assistant_turn3:
        conversation_history.append(user_turn3)
        conversation_history.append(assistant_turn3)
    
    time.sleep(2)
    
    # Test 4: New topic (should NOT inherit EBITDA context)
    print("\n📌 TEST 4: New Independent Query")
    user_turn4, assistant_turn4 = test_query(
        "What is GDP?",
        conversation_history,
        "New Query - Different Topic"
    )
    if user_turn4 and assistant_turn4:
        conversation_history.append(user_turn4)
        conversation_history.append(assistant_turn4)
    
    time.sleep(2)
    
    # Test 5: Ask about previous query again (should return "What is GDP?")
    print("\n📌 TEST 5: Ask About Previous Query (After New Topic)")
    user_turn5, assistant_turn5 = test_query(
        "What was my last question?",
        conversation_history,
        "Meta-question: Last Question After Topic Change"
    )
    if user_turn5 and assistant_turn5:
        conversation_history.append(user_turn5)
        conversation_history.append(assistant_turn5)
    
    time.sleep(2)
    
    # Test 6: "What about" follow-up
    print("\n📌 TEST 6: 'What About' Follow-up")
    user_turn6, assistant_turn6 = test_query(
        "What about inflation?",
        conversation_history,
        "Follow-up: What About Related Topic"
    )
    if user_turn6 and assistant_turn6:
        conversation_history.append(user_turn6)
        conversation_history.append(assistant_turn6)
    
    # Summary
    print(f"""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║                     TEST SUITE COMPLETE                        ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝

📊 CONVERSATION SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Conversation ID: {CONVERSATION_ID}
• Total Turns: {len(conversation_history)} messages
• Tests Completed: 6/6

🔑 KEY TESTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Initial financial query (EBITDA)
✓ "What was my previous query?" detection
✓ Follow-up elaboration ("Explain in detail")
✓ New independent query (GDP) - context reset
✓ Previous query retrieval after topic change
✓ "What about" follow-up pattern

📝 CONVERSATION HISTORY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
    
    for i, turn in enumerate(conversation_history, 1):
        role_icon = "👤" if turn["role"] == "user" else "🤖"
        content_preview = turn["content"][:80] + ("..." if len(turn["content"]) > 80 else "")
        print(f"{i}. {role_icon} [{turn['role'].upper()}]: {content_preview}")
    
    print("\n" + "="*80)
    print("✅ All tests completed! Check the results above.")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
