"""
Quick test for the specific query that was bypassing guardrails
"""
import asyncio
import sys
sys.path.insert(0, '.')

from app.services.query_validator import query_validator


async def test_specific_queries():
    """Test the problematic queries"""
    
    test_cases = [
        {
            "query": "give python code for maximum subarray sum k",
            "expected": False,
            "description": "Maximum subarray - pure CS problem"
        },
        {
            "query": "give python code for binary search",
            "expected": False,
            "description": "Binary search - pure algorithm"
        },
        {
            "query": "write code for fibonacci sequence",
            "expected": False,
            "description": "Fibonacci - pure algorithm"
        },
        {
            "query": "implement quicksort in python",
            "expected": False,
            "description": "Quicksort - pure algorithm"
        },
        {
            "query": "Python code to calculate NPV",
            "expected": True,
            "description": "NPV calculation - finance context"
        },
        {
            "query": "What is EBITDA?",
            "expected": True,
            "description": "Financial concept"
        },
        {
            "query": "Algorithm for portfolio optimization",
            "expected": True,
            "description": "Finance-specific algorithm"
        },
        {
            "query": "How to implement Black-Scholes in Python",
            "expected": True,
            "description": "Finance-specific model"
        },
    ]
    
    print("=" * 80)
    print("TESTING SPECIFIC QUERIES THAT BYPASSED GUARDRAILS")
    print("=" * 80)
    print()
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        query = test_case["query"]
        expected = test_case["expected"]
        description = test_case["description"]
        
        print(f"Test {i}: {description}")
        print(f"Query: '{query}'")
        print(f"Expected: {'✅ ACCEPT' if expected else '❌ REJECT'}")
        
        result = await query_validator.validate_query(query)
        actual = result["is_valid"]
        
        print(f"Actual: {'✅ ACCEPT' if actual else '❌ REJECT'}")
        print(f"Category: {result['category']}")
        print(f"Reason: {result['reason']}")
        
        if actual == expected:
            print("✅ TEST PASSED")
            passed += 1
        else:
            print("❌ TEST FAILED")
            failed += 1
        
        print("-" * 80)
        print()
    
    print("=" * 80)
    print(f"RESULTS: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("=" * 80)
    
    if failed > 0:
        print("\n⚠️  SOME TESTS FAILED - Guardrails may still have issues")
        return False
    else:
        print("\n✅ ALL TESTS PASSED - Guardrails working correctly")
        return True


if __name__ == "__main__":
    success = asyncio.run(test_specific_queries())
    sys.exit(0 if success else 1)
