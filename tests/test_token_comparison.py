"""
Token Usage Comparison Test
Evaluates token consumption across different approaches for complex queries.

Approaches tested:
1. Single LLM Call - Direct query without context
2. RAG - Search + Single synthesis
3. Single Agent - Simple agent workflow
4. Multi-Agent - Full complex workflow (Router → Planner → Readers → Writer → Critic)
"""
import asyncio
import sys
import time
from pathlib import Path
from typing import Dict, List
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.llm import llm_service
from app.services.search import search_service
from app.agents.simple import simple_agent
from app.services.research import research_service
from app.core.model_config import TaskType
from app.core import logger


class TokenCounter:
    """Track token usage across different approaches."""
    
    def __init__(self):
        self.results = {
            "single_llm": {},
            "rag": {},
            "single_agent": {},
            "multi_agent": {}
        }
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation: 1 token ≈ 4 characters)."""
        return len(text) // 4
    
    def add_result(self, approach: str, data: dict):
        """Store results for an approach."""
        self.results[approach] = data
    
    def print_summary(self):
        """Print comprehensive comparison."""
        print("\n" + "="*80)
        print("TOKEN USAGE COMPARISON REPORT")
        print("="*80)
        
        for approach, data in self.results.items():
            if not data:
                continue
                
            print(f"\n{approach.upper().replace('_', ' ')}")
            print("-" * 80)
            print(f"  LLM Calls:          {data.get('llm_calls', 0)}")
            print(f"  Input Tokens:       {data.get('input_tokens', 0):,}")
            print(f"  Output Tokens:      {data.get('output_tokens', 0):,}")
            print(f"  Total Tokens:       {data.get('total_tokens', 0):,}")
            print(f"  Duration:           {data.get('duration_ms', 0):.0f}ms")
            print(f"  Cost (est):         ${data.get('cost_usd', 0):.4f}")
            
            if data.get('breakdown'):
                print(f"\n  Breakdown:")
                for component, tokens in data['breakdown'].items():
                    print(f"    - {component}: {tokens:,} tokens")
        
        # Comparison
        print("\n" + "="*80)
        print("COMPARISON")
        print("="*80)
        
        if all(self.results[k].get('total_tokens', 0) > 0 for k in self.results.keys()):
            base = self.results['single_llm']['total_tokens']
            
            for approach in ['rag', 'single_agent', 'multi_agent']:
                tokens = self.results[approach]['total_tokens']
                increase = ((tokens - base) / base) * 100
                print(f"  {approach.replace('_', ' ').title():20s}: {tokens:8,} tokens (+{increase:6.1f}%)")
        
        print("\n" + "="*80)


async def test_single_llm(query: str, counter: TokenCounter):
    """Test 1: Single LLM call without any context."""
    print("\n🔹 Testing: SINGLE LLM CALL")
    print(f"Query: {query}")
    
    start_time = time.time()
    
    system_prompt = """You are a financial expert. Provide a comprehensive answer to the user's question based on your knowledge."""
    
    # Estimate input tokens
    input_text = system_prompt + query
    input_tokens = counter.estimate_tokens(input_text)
    
    try:
        response = await llm_service.invoke(
            system_prompt=system_prompt,
            user_message=query,
            task_type=TaskType.SYNTHESIS_COMPLEX
        )
        
        # Estimate output tokens
        output_tokens = counter.estimate_tokens(response)
        total_tokens = input_tokens + output_tokens
        
        duration_ms = (time.time() - start_time) * 1000
        
        # Cost estimation (Groq pricing: ~$0.10 per 1M tokens for input, ~$0.10 per 1M tokens for output)
        cost_usd = (input_tokens * 0.10 / 1_000_000) + (output_tokens * 0.10 / 1_000_000)
        
        counter.add_result('single_llm', {
            'llm_calls': 1,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'total_tokens': total_tokens,
            'duration_ms': duration_ms,
            'cost_usd': cost_usd,
            'breakdown': {
                'System Prompt': counter.estimate_tokens(system_prompt),
                'User Query': counter.estimate_tokens(query),
                'LLM Response': output_tokens
            }
        })
        
        print(f"✅ Complete - {total_tokens:,} tokens in {duration_ms:.0f}ms")
        return response
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


async def test_rag(query: str, counter: TokenCounter):
    """Test 2: RAG approach - Search then single LLM synthesis."""
    print("\n🔹 Testing: RAG (Retrieval-Augmented Generation)")
    print(f"Query: {query}")
    
    start_time = time.time()
    
    try:
        # Step 1: Search for context
        search_results = await search_service.search(query, max_results=3)
        
        # Build context from search results
        context = []
        context_tokens = 0
        for result in search_results:
            snippet = result.get('content', result.get('snippet', ''))[:500]
            context.append(f"Source: {result.get('title', 'N/A')}\n{snippet}")
            context_tokens += counter.estimate_tokens(snippet)
        
        context_text = "\n\n".join(context)
        
        # Step 2: Single LLM call with context
        system_prompt = """You are a financial expert. Use the provided context to answer the user's question comprehensively."""
        
        user_message = f"""Context:
{context_text}

Question: {query}

Provide a comprehensive answer based on the context above."""
        
        # Estimate tokens
        input_tokens = counter.estimate_tokens(system_prompt + user_message)
        
        response = await llm_service.invoke(
            system_prompt=system_prompt,
            user_message=user_message,
            task_type=TaskType.SYNTHESIS_COMPLEX
        )
        
        output_tokens = counter.estimate_tokens(response)
        total_tokens = input_tokens + output_tokens
        
        duration_ms = (time.time() - start_time) * 1000
        cost_usd = (input_tokens * 0.10 / 1_000_000) + (output_tokens * 0.10 / 1_000_000)
        
        counter.add_result('rag', {
            'llm_calls': 1,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'total_tokens': total_tokens,
            'duration_ms': duration_ms,
            'cost_usd': cost_usd,
            'breakdown': {
                'System Prompt': counter.estimate_tokens(system_prompt),
                'Search Context': context_tokens,
                'User Query': counter.estimate_tokens(query),
                'LLM Response': output_tokens
            }
        })
        
        print(f"✅ Complete - {total_tokens:,} tokens in {duration_ms:.0f}ms")
        print(f"   Search returned {len(search_results)} results")
        return response
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


async def test_single_agent(query: str, counter: TokenCounter):
    """Test 3: Single agent workflow (SIMPLE route)."""
    print("\n🔹 Testing: SINGLE AGENT (Simple Agent)")
    print(f"Query: {query}")
    
    start_time = time.time()
    
    try:
        # Call simple agent
        result = await simple_agent.answer(query)
        
        duration_ms = (time.time() - start_time) * 1000
        
        # Estimate tokens
        # Simple agent makes 1 LLM call with system prompt + query
        system_prompt_tokens = counter.estimate_tokens(
            "You are a comprehensive FinTech expert assistant..." # Approximate system prompt size
        ) + 1500  # System prompt is quite large
        
        query_tokens = counter.estimate_tokens(query)
        input_tokens = system_prompt_tokens + query_tokens
        
        # Output is the JSON response
        output_str = json.dumps(result.get('answer', {}))
        output_tokens = counter.estimate_tokens(output_str)
        
        total_tokens = input_tokens + output_tokens
        cost_usd = (input_tokens * 0.10 / 1_000_000) + (output_tokens * 0.10 / 1_000_000)
        
        counter.add_result('single_agent', {
            'llm_calls': 1,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'total_tokens': total_tokens,
            'duration_ms': duration_ms,
            'cost_usd': cost_usd,
            'breakdown': {
                'System Prompt': system_prompt_tokens,
                'User Query': query_tokens,
                'Agent Response': output_tokens
            }
        })
        
        print(f"✅ Complete - {total_tokens:,} tokens in {duration_ms:.0f}ms")
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_multi_agent(query: str, counter: TokenCounter):
    """Test 4: Full multi-agent workflow (COMPLEX route)."""
    print("\n🔹 Testing: MULTI-AGENT (Complex Workflow)")
    print(f"Query: {query}")
    
    start_time = time.time()
    
    try:
        # Execute full research workflow
        result = await research_service.execute_research(
            query=query,
            bypass_cache=True  # Force fresh execution
        )
        
        duration_ms = (time.time() - start_time) * 1000
        
        # Estimate tokens for multi-agent workflow
        # This is complex - multiple LLM calls:
        # 1. Router (small)
        # 2. Planner (medium)
        # 3. Readers (2-3 calls, large context each)
        # 4. Writer (large context, all evidence)
        # 5. Critic (optional, large)
        
        # Router
        router_input = counter.estimate_tokens("Route this query..." + query) + 800
        router_output = counter.estimate_tokens("COMPLEX") + 200
        
        # Planner
        planner_input = counter.estimate_tokens("Create research plan..." + query) + 1000
        planner_output = counter.estimate_tokens("Task 1... Task 2...") + 500
        
        # Readers (assume 2 tasks)
        reader_count = 2
        avg_search_context = 2000  # tokens per search result context
        reader_input = (counter.estimate_tokens(query) + avg_search_context + 800) * reader_count
        reader_output = 1500 * reader_count  # findings
        
        # Writer (gets all evidence)
        evidence_context = 3000  # All evidence combined
        writer_input = counter.estimate_tokens(query) + evidence_context + 1500
        writer_output = counter.estimate_tokens(json.dumps(result.get('answer', {})))
        
        # Critic (optional, might be skipped)
        critic_input = 2000
        critic_output = 500
        
        input_tokens = router_input + planner_input + reader_input + writer_input + critic_input
        output_tokens = router_output + planner_output + reader_output + writer_output + critic_output
        total_tokens = input_tokens + output_tokens
        
        llm_calls = 1 + 1 + reader_count + 1 + 1  # router, planner, readers, writer, critic
        
        cost_usd = (input_tokens * 0.10 / 1_000_000) + (output_tokens * 0.10 / 1_000_000)
        
        counter.add_result('multi_agent', {
            'llm_calls': llm_calls,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'total_tokens': total_tokens,
            'duration_ms': duration_ms,
            'cost_usd': cost_usd,
            'breakdown': {
                'Router Agent': router_input + router_output,
                'Planner Agent': planner_input + planner_output,
                f'Reader Agents ({reader_count}x)': reader_input + reader_output,
                'Writer Agent': writer_input + writer_output,
                'Critic Agent': critic_input + critic_output
            }
        })
        
        print(f"✅ Complete - {total_tokens:,} tokens in {duration_ms:.0f}ms")
        print(f"   LLM Calls: {llm_calls}")
        print(f"   Route: {result.get('route', 'N/A')}")
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


async def main():
    """Run all token comparison tests."""
    print("\n" + "="*80)
    print("TOKEN USAGE COMPARISON TEST")
    print("="*80)
    
    # Complex query for testing
    query = """Compare the financial performance and market position of Tesla and Toyota 
in 2026, focusing on revenue, profitability, market capitalization, and their strategies 
for electric vehicle production."""
    
    print(f"\nTest Query:")
    print(f'"{query}"')
    print(f"\nQuery Length: {len(query)} characters")
    
    counter = TokenCounter()
    
    # Test 1: Single LLM
    await test_single_llm(query, counter)
    await asyncio.sleep(2)  # Rate limit pause
    
    # Test 2: RAG
    await test_rag(query, counter)
    await asyncio.sleep(2)
    
    # Test 3: Single Agent
    await test_single_agent(query, counter)
    await asyncio.sleep(2)
    
    # Test 4: Multi-Agent
    await test_multi_agent(query, counter)
    
    # Print summary
    counter.print_summary()
    
    # Save results
    output_file = Path(__file__).parent / "token_comparison_results.json"
    with open(output_file, 'w') as f:
        json.dump(counter.results, f, indent=2)
    
    print(f"\n📊 Results saved to: {output_file}")
    print("\n" + "="*80)


if __name__ == "__main__":
    asyncio.run(main())
