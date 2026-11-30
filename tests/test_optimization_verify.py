"""
Quick verification test for token optimizations.
Tests that our optimizations are actually reducing token usage.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.agents.router import router_agent
from app.agents.planner import planner_agent
from app.agents.reader import reader_agent
from app.agents.writer import writer_agent
from app.agents.critic import critic_agent


async def test_router_fast_path():
    """Test that Router uses fast-path for comparison queries (0 tokens)."""
    print("\n🧪 Test 1: Router Fast-Path")
    print("-" * 60)
    
    query = "Compare Tesla and Toyota financial performance"
    result = await router_agent.route(query)
    
    print(f"Query: {query}")
    print(f"Route: {result.route}")
    print(f"Reason: {result.reason}")
    
    if "fast-path" in result.reason.lower():
        print("✅ PASS: Router used fast-path (0 LLM tokens)")
        return True
    else:
        print(f"❌ FAIL: Router used LLM instead of fast-path")
        return False


async def test_planner_template():
    """Test that Planner uses template for comparison queries (0 tokens)."""
    print("\n🧪 Test 2: Planner Template System")
    print("-" * 60)
    
    queries = [
        "Compare Tesla and Toyota",
        "Compare HDFC Bank and ICICI Bank financial performance",
        "Compare defence budget of India and USA"
    ]
    
    passed = 0
    for query in queries:
        result = await planner_agent.plan(query)
        
        print(f"\nQuery: {query}")
        print(f"Strategy: {result.get('strategy', 'N/A')}")
        print(f"Tasks: {len(result.get('tasks', []))}")
        
        if "Direct comparison" in result.get('strategy', ''):
            print("✅ Template matched (0 LLM tokens)")
            passed += 1
        else:
            print("❌ LLM planning used")
    
    if passed == len(queries):
        print(f"\n✅ PASS: All {passed}/{len(queries)} queries used templates")
        return True
    else:
        print(f"\n⚠️  PARTIAL: {passed}/{len(queries)} queries used templates")
        return passed > 0


async def test_reader_optimization():
    """Test that Reader processes fewer results with shorter snippets."""
    print("\n🧪 Test 3: Reader Agent Optimization")
    print("-" * 60)
    
    # Create mock search results
    mock_results = [
        {"title": f"Result {i}", "url": f"https://example.com/{i}", "content": "x" * 1000}
        for i in range(10)
    ]
    
    mock_task = {
        "description": "Test task",
        "expected_info": "Test info"
    }
    
    # Format results using Reader's method
    formatted = reader_agent._format_search_results(mock_results)
    
    # Count results processed
    result_count = formatted.count("[")
    
    # Check content length per result
    lines = formatted.split('\n')
    content_lines = [l for l in lines if l.strip().startswith("x")]
    
    print(f"Results processed: {result_count} (target: 3)")
    print(f"Formatted output length: {len(formatted)} chars")
    
    if result_count == 3:
        print("✅ PASS: Reader processes 3 results (reduced from 5)")
        
        # Check snippet length
        if len(formatted) < 2000:  # 3 results × ~400 chars each + formatting
            print("✅ PASS: Snippet size reduced (< 2000 chars)")
            return True
        else:
            print(f"⚠️  Snippets still large: {len(formatted)} chars")
            return False
    else:
        print(f"❌ FAIL: Reader processes {result_count} results (expected 3)")
        return False


async def test_writer_optimization():
    """Test that Writer uses compact evidence formatting."""
    print("\n🧪 Test 4: Writer Agent Optimization")
    print("-" * 60)
    
    # Create mock evidence
    mock_evidence = [
        {
            "claim": "Test claim " * 50,  # Long claim
            "evidence_text": "x" * 1000,  # 1000 chars
            "source_title": "Test Source",
            "source_url": "https://example.com",
            "confidence": 0.9
        }
        for i in range(10)
    ]
    
    # Format evidence using Writer's method
    formatted = writer_agent._format_evidence(mock_evidence)
    
    # Check: Should limit to 7 items
    item_count = formatted.count("[")
    
    # Check: Each item should be truncated to ~400 chars
    print(f"Evidence items formatted: {item_count} (target: 7)")
    print(f"Total formatted length: {len(formatted)} chars")
    print(f"Avg per item: {len(formatted) // item_count if item_count > 0 else 0} chars")
    
    if item_count == 7:
        print("✅ PASS: Writer limits to 7 evidence items")
        
        avg_per_item = len(formatted) // item_count
        if avg_per_item < 600:  # ~400 chars + formatting
            print(f"✅ PASS: Evidence truncated efficiently ({avg_per_item} chars/item)")
            return True
        else:
            print(f"⚠️  Evidence items still large: {avg_per_item} chars/item")
            return False
    else:
        print(f"❌ FAIL: Writer formatted {item_count} items (expected 7)")
        return False


async def test_critic_deterministic():
    """Test that Critic uses deterministic validation first."""
    print("\n🧪 Test 5: Critic Deterministic Validation")
    print("-" * 60)
    
    # Create a good answer that should pass validation
    good_answer = {
        "sections": [
            {
                "type": "text",
                "title": "Test",
                "content": "Tesla revenue is $50B (FY2026) while Toyota revenue is $280B (FY2026). " * 5
            }
        ]
    }
    
    good_evidence = [
        {"claim": "Tesla $50B", "source_url": "https://example.com"},
        {"claim": "Toyota $280B", "source_url": "https://example2.com"}
    ]
    
    query = "Compare Tesla and Toyota revenue"
    
    result = await critic_agent.critique(query, good_answer, good_evidence)
    
    print(f"Quality Score: {result['quality_score']}")
    print(f"Acceptable: {result['is_acceptable']}")
    print(f"Feedback: {result['feedback']}")
    
    if "Deterministic" in result['feedback']:
        print("✅ PASS: Critic used deterministic validation (0 LLM tokens)")
        return True
    else:
        print("❌ FAIL: Critic used LLM instead of deterministic check")
        return False


async def main():
    print("="*60)
    print("TOKEN OPTIMIZATION VERIFICATION")
    print("="*60)
    
    results = []
    
    # Run all tests
    results.append(await test_router_fast_path())
    results.append(await test_planner_template())
    results.append(await test_reader_optimization())
    results.append(await test_writer_optimization())
    results.append(await test_critic_deterministic())
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    passed = sum(results)
    total = len(results)
    
    print(f"Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("✅ ALL OPTIMIZATIONS WORKING")
    elif passed >= total * 0.6:
        print("⚠️  MOST OPTIMIZATIONS WORKING")
    else:
        print("❌ OPTIMIZATIONS NEED FIXING")
    
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
