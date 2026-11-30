"""
Test script to verify query validation guardrails
"""
import asyncio
import sys
sys.path.insert(0, '.')

from app.services.query_validator import query_validator


async def test_queries():
    """Test various queries to verify guardrail behavior"""
    
    test_cases = [
        # Should be REJECTED
        {
            "query": "give python code for binary search",
            "expected": False,
            "description": "Pure programming query"
        },
        {
            "query": "explain quicksort algorithm",
            "expected": False,
            "description": "Algorithm query without finance context"
        },
        {
            "query": "how to build a web server",
            "expected": False,
            "description": "Web development query"
        },
        {
            "query": "recipe for pizza",
            "expected": False,
            "description": "Cooking query"
        },
        
        # Should be ACCEPTED
        {
            "query": "What is EBITDA?",
            "expected": True,
            "description": "Financial definition"
        },
        {
            "query": "Calculate compound interest for 10000 at 5% for 3 years",
            "expected": True,
            "description": "Financial calculation"
        },
        {
            "query": "What is the current RBI repo rate?",
            "expected": True,
            "description": "Current financial information"
        },
        {
            "query": "Compare HDFC and ICICI banks",
            "expected": True,
            "description": "Financial comparison"
        },
        {
            "query": "Python code to calculate NPV",
            "expected": True,
            "description": "Programming with finance context"
        },
        {
            "query": "What is binary search in trading algorithms?",
            "expected": True,
            "description": "Algorithm with finance context"
        },
        {
            "query": "How does blockchain work in payments?",
            "expected": True,
            "description": "Fintech query"
        },
    ]
    
    print("=" * 80)
    print("QUERY VALIDATION GUARDRAIL TESTS")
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
        print(f"Expected: {'ACCEPT' if expected else 'REJECT'}")
        
        result = await query_validator.validate_query(query)
        actual = result["is_valid"]
        
        print(f"Actual: {'ACCEPT' if actual else 'REJECT'}")
        print(f"Category: {result['category']}")
        print(f"Reason: {result['reason']}")
        
        if actual == expected:
            print("✅ PASSED")
            passed += 1
        else:
            print("❌ FAILED")
            failed += 1
        
        print("-" * 80)
        print()
    
    print("=" * 80)
    print(f"RESULTS: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("=" * 80)
    
    return passed, failed


if __name__ == "__main__":
    passed, failed = asyncio.run(test_queries())
    sys.exit(0 if failed == 0 else 1)
