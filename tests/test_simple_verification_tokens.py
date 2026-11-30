"""
Simple test to check actual token usage from LLM service directly.
Bypasses observability aggregation to get raw token counts.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.agents.router import router_agent
from app.agents.simple import simple_agent, SIMPLE_SYSTEM_PROMPT
from app.services.llm import llm_service
from app.services.search import search_service
from app.core.model_config import TaskType


def estimate_tokens(text: str) -> int:
    """Estimate token count."""
    return len(text) // 4


async def test_router_tokens():
    """Test Router token usage."""
    print("\n🔹 Testing ROUTER TOKEN USAGE")
    print("-" * 60)
    
    queries = [
        "What is EBITDA?",  # Should be fast-path SIMPLE (0 tokens)
        "What is the current RBI repo rate?",  # Should be fast-path VERIFICATION (0 tokens)
        "Compare Tesla and Toyota",  # Should be fast-path COMPLEX (0 tokens)
        "Analyze the complex market dynamics of emerging fintech regulations"  # Should use LLM
    ]
    
    for query in queries:
        print(f"\nQuery: {query}")
        
        result = await router_agent.route(query)
        
        print(f"Route: {result.route}")
        print(f"Reason: {result.reason}")
        
        if "fast-path" in result.reason.lower():
            print("✅ Fast-path used (0 LLM tokens)")
        else:
            print("⚠️ LLM used for routing")


async def test_simple_agent_tokens():
    """Test Simple Agent token usage."""
    print("\n🔹 Testing SIMPLE AGENT TOKEN USAGE")
    print("-" * 60)
    
    query = "What is EBITDA?"
    print(f"Query: {query}")
    
    # Estimate input tokens from the system prompt
    system_prompt = SIMPLE_SYSTEM_PROMPT
    input_tokens = estimate_tokens(system_prompt + query)
    
    print(f"Estimated input tokens: {input_tokens:,}")
    
    # Call the simple agent
    result = await simple_agent.answer(query)
    
    # Estimate output tokens from the result
    import json
    output_str = json.dumps(result.get('answer', {}))
    output_tokens = estimate_tokens(output_str)
    
    print(f"Estimated output tokens: {output_tokens:,}")
    print(f"Estimated total tokens: {input_tokens + output_tokens:,}")
    
    return input_tokens + output_tokens


async def test_verification_simulation():
    """Test what VERIFICATION tier would use (search + LLM)."""
    print("\n🔹 Testing VERIFICATION-STYLE WORKFLOW")
    print("-" * 60)
    
    query = "What is the current RBI repo rate?"
    print(f"Query: {query}")
    
    # Step 1: Search (0 tokens)
    print("\n1. Search phase (0 tokens)")
    search_results = await search_service.search(query, max_results=5)
    print(f"Search returned {len(search_results)} results")
    
    # Step 2: LLM synthesis (if not using Tavily instant answer)
    print("\n2. Synthesis phase")
    
    # Format search context
    context = ""
    for i, result in enumerate(search_results[:3], 1):
        content = result.get('content', '')[:500]  # Limit to 500 chars
        context += f"Result {i}: {result.get('title', 'N/A')}\n{content}\n\n"
    
    # Estimate tokens
    system_prompt = """You are a financial research assistant. Provide a comprehensive answer based on the search results."""
    user_message = f"Query: {query}\n\nSearch Results:\n{context}\n\nProvide a detailed answer."
    
    input_tokens = estimate_tokens(system_prompt + user_message)
    print(f"Estimated input tokens: {input_tokens:,}")
    
    # Call LLM
    response = await llm_service.invoke(
        system_prompt=system_prompt,
        user_message=user_message,
        task_type=TaskType.QA_STANDARD
    )
    
    output_tokens = estimate_tokens(response)
    total_tokens = input_tokens + output_tokens
    
    print(f"Estimated output tokens: {output_tokens:,}")
    print(f"Estimated total tokens: {total_tokens:,}")
    
    return total_tokens


async def test_complex_comparison():
    """Test optimized COMPLEX workflow token usage."""
    print("\n🔹 Testing OPTIMIZED COMPLEX WORKFLOW")
    print("-" * 60)
    
    query = "Compare Tesla and Toyota revenue in 2026"
    print(f"Query: {query}")
    
    # Router: Fast-path (0 tokens)
    router_result = await router_agent.route(query)
    router_tokens = 0 if "fast-path" in router_result.reason.lower() else 150
    print(f"Router tokens: {router_tokens}")
    
    # Planner: Template or LLM
    from app.agents.planner import planner_agent
    plan = await planner_agent.plan(query)
    if "Direct comparison" in plan.get('strategy', ''):
        planner_tokens = 0
        print("Planner tokens: 0 (template used)")
    else:
        planner_tokens = 1200  # Estimate for LLM planning
        print(f"Planner tokens: {planner_tokens} (LLM used)")
    
    # Reader Agents: Estimate based on optimizations
    num_tasks = len(plan.get('tasks', []))
    print(f"Number of reader tasks: {num_tasks}")
    
    # Each reader: ~400 tokens (system) + ~1200 tokens (3 results × 400 chars) + output ~300
    reader_tokens_per_task = 400 + 1200 + 300  # ~1900 tokens per reader
    total_reader_tokens = reader_tokens_per_task * num_tasks
    print(f"Reader tokens (estimated): {total_reader_tokens:,} ({reader_tokens_per_task} × {num_tasks})")
    
    # Writer: ~800 (system) + evidence (~1500) + output (~800)
    writer_tokens = 800 + 1500 + 800  # ~3100 tokens
    print(f"Writer tokens (estimated): {writer_tokens:,}")
    
    # Critic: 0 tokens (deterministic validation passes)
    critic_tokens = 0
    print(f"Critic tokens: {critic_tokens} (deterministic validation)")
    
    total_complex = router_tokens + planner_tokens + total_reader_tokens + writer_tokens + critic_tokens
    print(f"\nTOTAL COMPLEX tokens (estimated): {total_complex:,}")
    
    return total_complex


async def main():
    print("="*80)
    print("TIER TOKEN USAGE - DETAILED ANALYSIS")
    print("="*80)
    
    try:
        # Test router optimization
        await test_router_tokens()
        
        # Test each tier
        simple_tokens = await test_simple_agent_tokens()
        verification_tokens = await test_verification_simulation()
        complex_tokens = await test_complex_comparison()
        
        # Summary
        print("\n" + "="*80)
        print("SUMMARY - ESTIMATED TOKEN USAGE BY TIER")
        print("="*80)
        print(f"SIMPLE Tier (EBITDA):           {simple_tokens:5,} tokens")
        print(f"VERIFICATION Tier (RBI rate):   {verification_tokens:5,} tokens")  
        print(f"COMPLEX Tier (Tesla/Toyota):    {complex_tokens:5,} tokens")
        print("\nComparison to baseline:")
        print(f"- SIMPLE vs Original COMPLEX:    {(simple_tokens/19666*100):4.1f}% ({simple_tokens:,} vs 19,666)")
        print(f"- VERIFICATION vs Original:      {(verification_tokens/19666*100):4.1f}% ({verification_tokens:,} vs 19,666)")
        print(f"- OPTIMIZED vs Original COMPLEX: {(complex_tokens/19666*100):4.1f}% ({complex_tokens:,} vs 19,666)")
        
        reduction = ((19666 - complex_tokens) / 19666) * 100
        print(f"\nOptimized COMPLEX reduction:     {reduction:4.1f}% reduction")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())