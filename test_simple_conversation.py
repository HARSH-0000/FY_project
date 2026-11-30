#!/usr/bin/env python3
"""Simple test for conversation history with 'previous query' functionality."""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_conversation():
    """Test conversation with 'What was my previous query?' functionality."""
    
    # Test 1: First query
    print("\n=== Test 1: First Query ===")
    response1 = requests.post(
        f"{BASE_URL}/api/research",
        json={"query": "What is EBITDA?"},
        timeout=30
    )
    print(f"Status: {response1.status_code}")
    if response1.ok:
        result1 = response1.json()
        print(f"Result: {result1.get('result', '')[:200]}...")
    else:
        print(f"Error: {response1.text}")
    
    # Test 2: Ask about previous query
    print("\n=== Test 2: Ask About Previous Query ===")
    response2 = requests.post(
        f"{BASE_URL}/api/research",
        json={"query": "What was my previous query?"},
        timeout=30
    )
    print(f"Status: {response2.status_code}")
    if response2.ok:
        result2 = response2.json()
        answer = result2.get('result', '')
        print(f"Result: {answer}")
        
        # Check if it mentions EBITDA
        if "EBITDA" in answer or "ebitda" in answer.lower():
            print("✅ SUCCESS: Bot correctly recalled previous query about EBITDA!")
        else:
            print("❌ FAILED: Bot did not recall the previous query correctly")
            print(f"Full response: {answer}")
    else:
        print(f"Error: {response2.text}")

if __name__ == "__main__":
    try:
        test_conversation()
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
