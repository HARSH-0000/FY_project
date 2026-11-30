"""
Test LangSmith Integration
Tests that LangSmith tracing is properly integrated into Irium services.
"""
import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import settings
from app.core.langsmith_config import initialize_langsmith, get_langsmith_url
from app.services.llm import llm_service
from app.core.model_config import TaskType


async def test_langsmith_initialization():
    """Test LangSmith initialization."""
    print("\n" + "="*60)
    print("TEST 1: LangSmith Initialization")
    print("="*60)
    
    print(f"\nConfiguration:")
    print(f"  LANGCHAIN_TRACING_V2: {settings.LANGCHAIN_TRACING_V2}")
    print(f"  LANGCHAIN_PROJECT: {settings.LANGCHAIN_PROJECT}")
    print(f"  LANGCHAIN_ENDPOINT: {settings.LANGCHAIN_ENDPOINT}")
    print(f"  LANGCHAIN_API_KEY: {'***' + settings.LANGCHAIN_API_KEY[-8:] if settings.LANGCHAIN_API_KEY else 'Not Set'}")
    
    is_enabled = initialize_langsmith()
    
    if is_enabled:
        print(f"\n✅ LangSmith initialized successfully!")
        project_url = get_langsmith_url()
        print(f"   Project URL: {project_url}")
    else:
        print(f"\n⚠️  LangSmith is disabled")
        if not settings.LANGCHAIN_API_KEY:
            print(f"   Reason: LANGCHAIN_API_KEY not set")
        if not settings.LANGCHAIN_TRACING_V2:
            print(f"   Reason: LANGCHAIN_TRACING_V2 is false")
    
    return is_enabled


async def test_llm_service_tracing():
    """Test LangSmith tracing in LLM service."""
    print("\n" + "="*60)
    print("TEST 2: LLM Service Tracing")
    print("="*60)
    
    if not settings.LANGCHAIN_API_KEY:
        print("\n⚠️  Skipping - LANGCHAIN_API_KEY not set")
        print("   To test: Set LANGCHAIN_API_KEY in .env and set LANGCHAIN_TRACING_V2=true")
        return False
    
    try:
        print("\nInvoking LLM with test query...")
        print("System: You are a helpful assistant.")
        print("User: What is 2+2?")
        
        response = await llm_service.invoke(
            system_prompt="You are a helpful assistant. Answer briefly.",
            user_message="What is 2+2?",
            temperature=0.0,
            task_type=TaskType.QA_STANDARD
        )
        
        print(f"\n✅ LLM Response: {response[:100]}...")
        
        if settings.LANGCHAIN_TRACING_V2:
            print(f"\n📊 Check LangSmith for trace:")
            print(f"   {get_langsmith_url()}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


async def test_research_workflow_tracing():
    """Test LangSmith tracing in research workflow."""
    print("\n" + "="*60)
    print("TEST 3: Research Workflow Tracing")
    print("="*60)
    
    if not settings.LANGCHAIN_API_KEY:
        print("\n⚠️  Skipping - LANGCHAIN_API_KEY not set")
        return False
    
    try:
        from app.services.research import research_service
        
        print("\nExecuting research query...")
        print("Query: What is liquidity?")
        
        result = await research_service.execute_research(
            query="What is liquidity?",
            bypass_cache=True
        )
        
        print(f"\n✅ Research completed!")
        print(f"   Route: {result.get('route', 'N/A')}")
        print(f"   Duration: {result.get('duration_ms', 0):.2f}ms")
        print(f"   Trace ID: {result.get('trace_id', 'N/A')}")
        
        if settings.LANGCHAIN_TRACING_V2:
            print(f"\n📊 View full trace in LangSmith:")
            print(f"   {get_langsmith_url()}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_environment_variables():
    """Test environment variable configuration."""
    print("\n" + "="*60)
    print("TEST 4: Environment Variables")
    print("="*60)
    
    env_vars = {
        "LANGCHAIN_TRACING_V2": os.getenv("LANGCHAIN_TRACING_V2"),
        "LANGCHAIN_API_KEY": os.getenv("LANGCHAIN_API_KEY"),
        "LANGCHAIN_PROJECT": os.getenv("LANGCHAIN_PROJECT"),
        "LANGCHAIN_ENDPOINT": os.getenv("LANGCHAIN_ENDPOINT"),
    }
    
    print("\nEnvironment Variables:")
    for key, value in env_vars.items():
        if key == "LANGCHAIN_API_KEY" and value:
            display_value = f"***{value[-8:]}"
        else:
            display_value = value or "Not Set"
        
        status = "✅" if value else "❌"
        print(f"  {status} {key}: {display_value}")
    
    all_set = all(env_vars.values())
    
    if all_set:
        print("\n✅ All environment variables configured!")
    else:
        print("\n⚠️  Some environment variables missing")
        print("\nTo enable LangSmith tracing:")
        print("1. Sign up at https://smith.langchain.com")
        print("2. Get your API key from Settings → API Keys")
        print("3. Update .env file:")
        print("   LANGCHAIN_TRACING_V2=true")
        print("   LANGCHAIN_API_KEY=lsv2_pt_your_key_here")
        print("4. Restart the server")
    
    return all_set


async def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("🔬 LANGSMITH INTEGRATION TEST SUITE")
    print("="*60)
    
    results = {}
    
    # Test 1: Initialization
    results['initialization'] = await test_langsmith_initialization()
    
    # Test 2: Environment Variables
    results['env_vars'] = await test_environment_variables()
    
    # Test 3: LLM Service (only if API key is set)
    if settings.LANGCHAIN_API_KEY and settings.GROQ_API_KEY:
        results['llm_service'] = await test_llm_service_tracing()
    else:
        print("\n⚠️  Skipping LLM service test - API keys not configured")
        results['llm_service'] = None
    
    # Test 4: Research Workflow (only if API keys are set)
    if settings.LANGCHAIN_API_KEY and settings.GROQ_API_KEY:
        results['research_workflow'] = await test_research_workflow_tracing()
    else:
        print("\n⚠️  Skipping research workflow test - API keys not configured")
        results['research_workflow'] = None
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    for test_name, result in results.items():
        if result is True:
            status = "✅ PASS"
        elif result is False:
            status = "❌ FAIL"
        else:
            status = "⏭️  SKIP"
        
        print(f"  {status} - {test_name.replace('_', ' ').title()}")
    
    # Final verdict
    print("\n" + "="*60)
    if settings.LANGCHAIN_TRACING_V2 and settings.LANGCHAIN_API_KEY:
        print("✅ LangSmith is ENABLED and CONFIGURED")
        print(f"\n📊 View traces at: {get_langsmith_url()}")
    else:
        print("⚠️  LangSmith is DISABLED or NOT CONFIGURED")
        print("\nQuick Setup:")
        print("1. Get API key: https://smith.langchain.com")
        print("2. Update .env: LANGCHAIN_TRACING_V2=true")
        print("3. Update .env: LANGCHAIN_API_KEY=your_key")
        print("4. Restart server")
        print("\nSee LANGSMITH_SETUP.md for detailed instructions")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
