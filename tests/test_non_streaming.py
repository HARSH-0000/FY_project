"""
Quick test to verify non-streaming endpoint works correctly.
"""

import asyncio
import httpx
import json


async def test_non_streaming():
    """Test the non-streaming /api/research endpoint."""
    
    print("\n" + "="*60)
    print("Testing Non-Streaming /api/research Endpoint")
    print("="*60)
    
    test_queries = [
        "Explain economics and monetary policy",
        "What is GDP?",
        "Write python code for binary search"  # Should be rejected
    ]
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        for query in test_queries:
            print(f"\nQuery: {query}")
            print("-" * 60)
            
            try:
                response = await client.post(
                    "http://localhost:8000/api/research",
                    json={
                        "query": query,
                        "conversation_id": "test_123",
                        "conversation_history": []
                    }
                )
                
                print(f"Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    answer = data.get('answer', '')
                    if isinstance(answer, dict):
                        answer = answer.get('summary', str(answer)[:100])
                    elif isinstance(answer, str):
                        answer = answer[:100]
                    
                    print(f"[OK] Got response")
                    print(f"  Route: {data.get('route')}")
                    print(f"  Answer (first 100 chars): {answer}...")
                    print(f"  Sources: {len(data.get('sources', []))}")
                    
                elif response.status_code == 400:
                    error = response.json()
                    print(f"[REJECTED] {error.get('detail', {}).get('message', 'Unknown error')[:100]}...")
                    
                else:
                    print(f"[ERROR] Unexpected status: {response.status_code}")
                    
            except Exception as e:
                print(f"[ERROR] Exception: {e}")
    
    print("\n" + "="*60)
    print("Test Complete")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(test_non_streaming())
