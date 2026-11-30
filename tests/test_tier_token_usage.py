"""
Test token usage across all three tiers: SIMPLE, VERIFICATION, and COMPLEX
Verifies that optimizations work and compares token consumption by tier.
"""
import asyncio
import sys
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.research import research_service
from app.core import logger


class TierTokenTracker:
    """Track token usage for each tier."""
    
    def __init__(self):
        self.results = {}
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation: 1 token ≈ 4 characters)."""
        return len(text) // 4
    
    def add_result(self, tier: str, query: str, data: dict):
        """Store results for a tier."""
        self.results[tier] = {
            'query': query,
            'data': data
        }
    
    def print_summary(self):
        """Print tier comparison."""
        print("\n" + "="*80)
        print("TOKEN USAGE BY TIER COMPARISON")
        print("="*80)
        
        for tier, info in self.results.items():
            if not info or not info.get('data'):
                continue
                
            data = info['data']
            query = info['query']
            
            print(f"\n{tier.upper()} TIER")
            print("-" * 80)
            print(f"Query: {query}")
            print(f"Route: {data.get('route', 'N/A')}")
            print(f"LLM Calls: {data.get('llm_calls', 0)}")
            print(f"Total Tokens: {data.get('total_tokens', 0):,}")
            print(f"Duration: {data.get('duration_ms', 0):.0f}ms")
            print(f"Cost (est): ${data.get('cost_usd', 0):.4f}")
            
            if data.get('agent_breakdown'):
                print("\nAgent Breakdown:")
                for agent, tokens in data['agent_breakdown'].items():
                    print(f"  - {agent}: {tokens:,} tokens")
        
        # Comparison
        print("\n" + "="*80)
        print("TIER COMPARISON")
        print("="*80)
        
        if len(self.results) >= 2:
            tiers = ['simple', 'verification', 'complex']
            available_tiers = [t for t in tiers if t in self.results and self.results[t].get('data')]
            
            if available_tiers:
                base_tier = available_tiers[0]
                base_tokens = self.results[base_tier]['data'].get('total_tokens', 1)
                
                for tier in available_tiers:
                    tokens = self.results[tier]['data'].get('total_tokens', 0)
                    if tier == base_tier:
                        print(f"  {tier.title():15s}: {tokens:8,} tokens (baseline)")
                    else:
                        multiplier = tokens / base_tokens if base_tokens > 0 else 0
                        print(f"  {tier.title():15s}: {tokens:8,} tokens ({multiplier:.1f}x baseline)")
        
        print("\n" + "="*80)


async def test_simple_tier(tracker: TierTokenTracker):
    """Test SIMPLE tier query."""
    print("\n🔹 Testing: SIMPLE TIER")
    query = "What is EBITDA?"
    print(f"Query: {query}")
    
    start_time = time.time()
    
    # Call research service
    result = await research_service.execute_research(query, bypass_cache=True)
    
    duration_ms = (time.time() - start_time) * 1000
    
    # Extract observability data
    observability = result.get('observability', {})
    
    # Estimate cost (assuming Groq pricing)
    total_tokens = observability.get('total_tokens', 0)
    cost_usd = total_tokens * 0.10 / 1_000_000
    
    data = {
        'route': result.get('route', 'Unknown'),
        'llm_calls': observability.get('model_calls', 0),
        'total_tokens': total_tokens,
        'duration_ms': duration_ms,
        'cost_usd': cost_usd,
        'agent_breakdown': {}  # SIMPLE tier typically uses single agent
    }
    
    tracker.add_result('simple', query, data)
    
    print(f"✅ SIMPLE - Route: {data['route']}, Tokens: {data['total_tokens']:,}, Duration: {duration_ms:.0f}ms")
    return result


async def test_verification_tier(tracker: TierTokenTracker):
    """Test VERIFICATION tier query."""
    print("\n🔹 Testing: VERIFICATION TIER")
    query = "What is the current RBI repo rate?"
    print(f"Query: {query}")
    
    start_time = time.time()
    
    # Call research service
    result = await research_service.execute_research(query, bypass_cache=True)
    
    duration_ms = (time.time() - start_time) * 1000
    
    # Extract observability data
    observability = result.get('observability', {})
    
    # Estimate cost
    total_tokens = observability.get('total_tokens', 0)
    cost_usd = total_tokens * 0.10 / 1_000_000
    
    data = {
        'route': result.get('route', 'Unknown'),
        'llm_calls': observability.get('model_calls', 0),
        'total_tokens': total_tokens,
        'duration_ms': duration_ms,
        'cost_usd': cost_usd,
        'agent_breakdown': {}  # VERIFICATION tier breakdown
    }
    
    tracker.add_result('verification', query, data)
    
    print(f"✅ VERIFICATION - Route: {data['route']}, Tokens: {data['total_tokens']:,}, Duration: {duration_ms:.0f}ms")
    return result


async def test_complex_tier(tracker: TierTokenTracker):
    """Test COMPLEX tier query with optimizations."""
    print("\n🔹 Testing: COMPLEX TIER (OPTIMIZED)")
    query = "Compare Tesla and Toyota revenue in 2026"
    print(f"Query: {query}")
    
    start_time = time.time()
    
    # Call research service
    result = await research_service.execute_research(query, bypass_cache=True)
    
    duration_ms = (time.time() - start_time) * 1000
    
    # Extract observability data
    observability = result.get('observability', {})
    
    # Estimate cost
    total_tokens = observability.get('total_tokens', 0)
    cost_usd = total_tokens * 0.10 / 1_000_000
    
    # Try to extract agent breakdown if available
    agent_breakdown = {}
    
    data = {
        'route': result.get('route', 'Unknown'),
        'llm_calls': observability.get('model_calls', 0),
        'total_tokens': total_tokens,
        'duration_ms': duration_ms,
        'cost_usd': cost_usd,
        'agent_breakdown': agent_breakdown
    }
    
    tracker.add_result('complex', query, data)
    
    print(f"✅ COMPLEX - Route: {data['route']}, Tokens: {data['total_tokens']:,}, Duration: {duration_ms:.0f}ms")
    return result


async def main():
    print("="*80)
    print("TIER TOKEN USAGE VERIFICATION TEST")
    print("="*80)
    print("Testing optimized system across all three routing tiers:")
    print("- SIMPLE: Definitional queries (fast-path expected)")
    print("- VERIFICATION: Current data queries (search + single synthesis)")
    print("- COMPLEX: Multi-entity comparison (optimized multi-agent)")
    print("="*80)
    
    tracker = TierTokenTracker()
    
    try:
        # Test each tier
        await test_simple_tier(tracker)
        await test_verification_tier(tracker)
        await test_complex_tier(tracker)
        
        # Print summary
        tracker.print_summary()
        
        # Validate optimization expectations
        print("\n" + "="*80)
        print("OPTIMIZATION VALIDATION")
        print("="*80)
        
        results = tracker.results
        
        # Expected token ranges (based on optimizations)
        expectations = {
            'simple': {'min': 500, 'max': 3000, 'description': 'Single agent or fast-path'},
            'verification': {'min': 2000, 'max': 6000, 'description': 'Search + single synthesis'},
            'complex': {'min': 8000, 'max': 15000, 'description': 'Optimized multi-agent (was 19,666)'}
        }
        
        for tier, expect in expectations.items():
            if tier in results and results[tier].get('data'):
                tokens = results[tier]['data']['total_tokens']
                min_tokens = expect['min']
                max_tokens = expect['max']
                desc = expect['description']
                
                if min_tokens <= tokens <= max_tokens:
                    status = "✅ WITHIN EXPECTED RANGE"
                elif tokens < min_tokens:
                    status = "⚡ BETTER THAN EXPECTED"
                else:
                    status = "⚠️ HIGHER THAN EXPECTED"
                
                print(f"{tier.upper():12s}: {tokens:5,} tokens - {status}")
                print(f"             Expected: {min_tokens:,}-{max_tokens:,} ({desc})")
            else:
                print(f"{tier.upper():12s}: NO DATA")
        
        print("\n" + "="*80)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())