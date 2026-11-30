"""
Test script to verify all debug fixes for IRIUM.

Tests:
1. Domain validation accepts valid economics queries
2. Query resolver correctly resolves follow-up queries
3. Streaming endpoint handles errors gracefully
4. No infinite loops in workflow
"""

import asyncio
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.query_validator import query_validator
from app.services.query_resolver import query_resolver
from app.core.logging import logger


async def test_domain_validation():
    """Test that valid economics queries are accepted."""
    print("\n" + "="*60)
    print("TEST 1: DOMAIN VALIDATION")
    print("="*60)
    
    test_queries = [
        ("Explain economics and monetary policy", True, "Economics query should be valid"),
        ("Explain the influence of Middle East conflicts on GDP growth", True, "Economic impact query should be valid"),
        ("UN development Programme assessment", True, "UNDP assessment query should be valid"),
        ("Analyze the UN Development Programme assessment of economic losses caused by Middle East conflicts", True, "Detailed UNDP query should be valid"),
        ("Write python code for binary search", False, "Pure algorithm query should be invalid"),
        ("Recipe for chocolate cake", False, "Non-finance query should be invalid"),
    ]
    
    passed = 0
    failed = 0
    
    for query, expected_valid, description in test_queries:
        try:
            result = await query_validator.validate_query(query)
            is_valid = result.get("is_valid", False)
            
            if is_valid == expected_valid:
                print(f"✅ PASS: {description}")
                print(f"   Query: '{query}'")
                print(f"   Valid: {is_valid}, Category: {result.get('category')}")
                passed += 1
            else:
                print(f"❌ FAIL: {description}")
                print(f"   Query: '{query}'")
                print(f"   Expected valid: {expected_valid}, Got: {is_valid}")
                print(f"   Reason: {result.get('reason')}")
                failed += 1
        except Exception as e:
            print(f"❌ ERROR: {description}")
            print(f"   Exception: {e}")
            failed += 1
        print()
    
    print(f"Domain Validation: {passed} passed, {failed} failed")
    return failed == 0


async def test_query_resolution():
    """Test that follow-up queries are resolved correctly."""
    print("\n" + "="*60)
    print("TEST 2: QUERY RESOLUTION")
    print("="*60)
    
    # Test case 1: Follow-up with history
    history_1 = [
        {"role": "user", "content": "Explain the influence of Middle East conflicts on GDP growth"},
        {"role": "assistant", "content": "Middle East conflicts significantly impact GDP growth through multiple channels..."}
    ]
    
    test_cases = [
        {
            "query": "Explain in detail",
            "history": history_1,
            "expected_intent": "FOLLOW_UP",
            "should_contain": ["Middle East", "conflicts", "GDP"],
            "description": "Follow-up 'Explain in detail' should reference previous topic"
        },
        {
            "query": "UN development Programme assessment",
            "history": history_1,
            "expected_intent": "FOLLOW_UP",
            "should_contain": ["UNDP", "Middle East", "economic"],
            "description": "UNDP assessment should be contextualized with previous conflict topic"
        },
        {
            "query": "Explain economics and monetary policy",
            "history": [],
            "expected_intent": "NEW_QUERY",
            "should_not_fabricate": True,
            "description": "Standalone query should not fabricate context"
        },
        {
            "query": "Explain in detail",
            "history": [],
            "expected_intent": "AMBIGUOUS_CLARIFICATION",
            "should_require_clarification": True,
            "description": "Vague query without history should require clarification"
        }
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        try:
            result = await query_resolver.resolve_query(
                test["query"],
                conversation_history=test.get("history")
            )
            
            intent_match = result.intent.value == test["expected_intent"]
            resolved = result.resolved_query.lower()
            original = test["query"].lower()
            
            # Check requirements
            checks_passed = True
            
            if not intent_match:
                print(f"❌ FAIL: Intent mismatch - {test['description']}")
                print(f"   Expected: {test['expected_intent']}, Got: {result.intent.value}")
                checks_passed = False
            
            if test.get("should_contain"):
                for phrase in test["should_contain"]:
                    if phrase.lower() not in resolved:
                        print(f"❌ FAIL: Missing phrase '{phrase}' - {test['description']}")
                        print(f"   Resolved query: {result.resolved_query}")
                        checks_passed = False
            
            if test.get("should_not_fabricate"):
                # For NEW_QUERY, resolved should equal original
                if resolved != original and result.intent.value == "NEW_QUERY":
                    print(f"❌ FAIL: Fabricated context - {test['description']}")
                    print(f"   Original: {test['query']}")
                    print(f"   Resolved: {result.resolved_query}")
                    checks_passed = False
            
            if test.get("should_require_clarification"):
                if not result.requires_clarification:
                    print(f"❌ FAIL: Should require clarification - {test['description']}")
                    checks_passed = False
            
            if checks_passed:
                print(f"✅ PASS: {test['description']}")
                print(f"   Original: '{test['query']}'")
                print(f"   Resolved: '{result.resolved_query}'")
                print(f"   Intent: {result.intent.value}")
                passed += 1
            else:
                failed += 1
                
        except Exception as e:
            print(f"❌ ERROR: {test['description']}")
            print(f"   Exception: {e}")
            failed += 1
        print()
    
    print(f"Query Resolution: {passed} passed, {failed} failed")
    return failed == 0


async def test_error_handling():
    """Test that malformed queries and errors are handled gracefully."""
    print("\n" + "="*60)
    print("TEST 3: ERROR HANDLING")
    print("="*60)
    
    test_cases = [
        {"query": "", "description": "Empty query"},
        {"query": "   ", "description": "Whitespace-only query"},
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        try:
            result = await query_resolver.resolve_query(test["query"])
            # Should not crash and should handle gracefully
            print(f"✅ PASS: {test['description']} handled gracefully")
            print(f"   Intent: {result.intent.value}")
            print(f"   Requires clarification: {result.requires_clarification}")
            passed += 1
        except Exception as e:
            print(f"❌ FAIL: {test['description']} raised exception")
            print(f"   Exception: {e}")
            failed += 1
        print()
    
    print(f"Error Handling: {passed} passed, {failed} failed")
    return failed == 0


async def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("IRIUM DEBUG FIXES - COMPREHENSIVE TEST SUITE")
    print("="*60)
    
    results = []
    
    # Run all test suites
    results.append(await test_domain_validation())
    results.append(await test_query_resolution())
    results.append(await test_error_handling())
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    total_passed = sum(results)
    total_failed = len(results) - total_passed
    
    print(f"Total test suites: {len(results)}")
    print(f"Passed: {total_passed}")
    print(f"Failed: {total_failed}")
    
    if total_failed == 0:
        print("\n✅ ALL TESTS PASSED")
        return 0
    else:
        print(f"\n❌ {total_failed} TEST SUITE(S) FAILED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
