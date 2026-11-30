"""
Manual test scenarios to verify the fixes.
Simulates actual API calls to reproduce the issues.
"""

import asyncio
import httpx
import json
import sys


API_BASE = "http://localhost:8000"


async def test_scenario_1():
    """TEST 1: Explain the influence of Middle East conflicts on GDP growth."""
    print("\n" + "="*60)
    print("TEST 1: Middle East conflicts on GDP growth")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        try:
            request_body = {
                "query": "Explain the influence of Middle East conflicts on GDP growth",
                "conversation_id": "test_conv_1",
                "conversation_history": []
            }
            
            print(f"Sending request: {request_body['query']}")
            
            response = await client.post(
                f"{API_BASE}/api/research/stream",
                json=request_body,
                timeout=60.0
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[X] FAIL: HTTP {response.status_code}")
                print(response.text)
                return False
            
            # Parse SSE stream
            chunks = []
            result = None
            error = None
            got_done = False
            
            async for line in response.aiter_lines():
                if not line.strip() or not line.startswith('data:'):
                    continue
                
                try:
                    json_str = line[5:].strip()
                    event = json.loads(json_str)
                    
                    if event.get('type') == 'chunk':
                        chunks.append(event.get('text', ''))
                    elif event.get('type') == 'result':
                        result = event.get('data')
                    elif event.get('type') == 'error':
                        error = event.get('message')
                    elif event.get('type') == 'done':
                        got_done = True
                        break
                except Exception as e:
                    print(f"Parse error: {e}, line: {line}")
            
            if error:
                print(f"❌ FAIL: Got error: {error}")
                return False
            
            if not got_done:
                print(f"❌ FAIL: Stream did not send 'done' event")
                return False
            
            if not result:
                print(f"❌ FAIL: No result received")
                return False
            
            answer = result.get('answer', '')
            if not answer or len(str(answer)) < 50:
                print(f"❌ FAIL: Answer too short or empty")
                return False
            
            print(f"✅ PASS: Got valid response")
            print(f"   Chunks received: {len(chunks)}")
            print(f"   Answer length: {len(str(answer))}")
            print(f"   Route: {result.get('route')}")
            return True
            
        except Exception as e:
            print(f"❌ FAIL: Exception: {e}")
            return False


async def test_scenario_2():
    """TEST 2: Follow-up 'Explain in detail'."""
    print("\n" + "="*60)
    print("TEST 2: Follow-up - Explain in detail")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        try:
            # First query
            first_query = {
                "query": "Explain the influence of Middle East conflicts on GDP growth",
                "conversation_id": "test_conv_2",
                "conversation_history": []
            }
            
            print(f"First query: {first_query['query']}")
            
            response1 = await client.post(
                f"{API_BASE}/api/research/stream",
                json=first_query,
                timeout=60.0
            )
            
            # Collect first response
            history = [{"role": "user", "content": first_query['query']}]
            
            async for line in response1.aiter_lines():
                if not line.strip() or not line.startswith('data:'):
                    continue
                try:
                    event = json.loads(line[5:].strip())
                    if event.get('type') == 'result':
                        answer = event.get('data', {}).get('answer', '')
                        history.append({"role": "assistant", "content": str(answer)[:500]})
                        break
                except:
                    pass
            
            # Follow-up query
            followup_query = {
                "query": "Explain in detail",
                "conversation_id": "test_conv_2",
                "conversation_history": history
            }
            
            print(f"Follow-up query: {followup_query['query']}")
            print(f"History items: {len(history)}")
            
            response2 = await client.post(
                f"{API_BASE}/api/research/stream",
                json=followup_query,
                timeout=60.0
            )
            
            print(f"Response status: {response2.status_code}")
            
            if response2.status_code != 200:
                print(f"❌ FAIL: HTTP {response2.status_code}")
                return False
            
            # Check for error or clarification
            got_error = False
            got_clarification = False
            got_result = False
            
            async for line in response2.aiter_lines():
                if not line.strip() or not line.startswith('data:'):
                    continue
                try:
                    event = json.loads(line[5:].strip())
                    if event.get('type') == 'error':
                        got_error = True
                        print(f"Got error: {event.get('message')}")
                    elif event.get('type') == 'result':
                        result = event.get('data', {})
                        if result.get('requires_clarification'):
                            got_clarification = True
                            print(f"Got clarification request: {result.get('clarification_question')}")
                        else:
                            got_result = True
                        break
                except:
                    pass
            
            if got_error:
                print(f"❌ FAIL: Should not reject follow-up query")
                return False
            
            if got_clarification:
                print(f"❌ FAIL: Should not require clarification when history is available")
                return False
            
            if got_result:
                print(f"✅ PASS: Follow-up query processed correctly")
                return True
            else:
                print(f"❌ FAIL: No result received")
                return False
                
        except Exception as e:
            print(f"❌ FAIL: Exception: {e}")
            import traceback
            traceback.print_exc()
            return False


async def test_scenario_3():
    """TEST 3: Explain economics and monetary policy (standalone)."""
    print("\n" + "="*60)
    print("TEST 3: Explain economics and monetary policy")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        try:
            request_body = {
                "query": "Explain economics and monetary policy",
                "conversation_id": "test_conv_3",
                "conversation_history": []
            }
            
            print(f"Sending request: {request_body['query']}")
            
            response = await client.post(
                f"{API_BASE}/api/research/stream",
                json=request_body,
                timeout=60.0
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"❌ FAIL: HTTP {response.status_code}")
                return False
            
            got_error = False
            got_result = False
            
            async for line in response.aiter_lines():
                if not line.strip() or not line.startswith('data:'):
                    continue
                try:
                    event = json.loads(line[5:].strip())
                    if event.get('type') == 'error':
                        got_error = True
                        error_msg = event.get('message', '')
                        print(f"Got error: {error_msg}")
                        if 'specialized for finance' in error_msg.lower():
                            print(f"❌ FAIL: Valid economics query was rejected by guardrail")
                        break
                    elif event.get('type') == 'result':
                        got_result = True
                        break
                except:
                    pass
            
            if got_error:
                print(f"❌ FAIL: Economics query should not be rejected")
                return False
            
            if got_result:
                print(f"✅ PASS: Economics query accepted and processed")
                return True
            else:
                print(f"❌ FAIL: No result received")
                return False
                
        except Exception as e:
            print(f"❌ FAIL: Exception: {e}")
            return False


async def test_scenario_4():
    """TEST 4: UN Development Programme assessment with context."""
    print("\n" + "="*60)
    print("TEST 4: UN Development Programme assessment")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        try:
            # Simulate existing conversation about Middle East conflicts
            history = [
                {"role": "user", "content": "Explain the influence of Middle East conflicts on GDP growth"},
                {"role": "assistant", "content": "Middle East conflicts significantly impact GDP growth..."}
            ]
            
            request_body = {
                "query": "UN development Programme assessment",
                "conversation_id": "test_conv_4",
                "conversation_history": history
            }
            
            print(f"Sending request: {request_body['query']}")
            print(f"With history: {len(history)} turns")
            
            response = await client.post(
                f"{API_BASE}/api/research/stream",
                json=request_body,
                timeout=60.0
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"❌ FAIL: HTTP {response.status_code}")
                return False
            
            got_error = False
            got_result = False
            
            async for line in response.aiter_lines():
                if not line.strip() or not line.startswith('data:'):
                    continue
                try:
                    event = json.loads(line[5:].strip())
                    if event.get('type') == 'error':
                        got_error = True
                        print(f"Got error: {event.get('message')}")
                        break
                    elif event.get('type') == 'result':
                        got_result = True
                        break
                except:
                    pass
            
            if got_error:
                print(f"❌ FAIL: UNDP assessment query should not be rejected")
                return False
            
            if got_result:
                print(f"✅ PASS: UNDP assessment query accepted and processed")
                return True
            else:
                print(f"❌ FAIL: No result received")
                return False
                
        except Exception as e:
            print(f"❌ FAIL: Exception: {e}")
            return False


async def test_scenario_5():
    """TEST 5: Pure coding query (should be rejected)."""
    print("\n" + "="*60)
    print("TEST 5: Pure coding query (should be rejected)")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        try:
            request_body = {
                "query": "Write python code for binary search",
                "conversation_id": "test_conv_5",
                "conversation_history": []
            }
            
            print(f"Sending request: {request_body['query']}")
            
            response = await client.post(
                f"{API_BASE}/api/research/stream",
                json=request_body,
                timeout=60.0
            )
            
            print(f"Response status: {response.status_code}")
            
            got_error = False
            got_result = False
            
            async for line in response.aiter_lines():
                if not line.strip() or not line.startswith('data:'):
                    continue
                try:
                    event = json.loads(line[5:].strip())
                    if event.get('type') == 'error':
                        got_error = True
                        print(f"Got expected rejection: {event.get('message', '')[:100]}")
                        break
                    elif event.get('type') == 'result':
                        got_result = True
                        break
                except:
                    pass
            
            if got_error:
                print(f"✅ PASS: Pure coding query correctly rejected")
                return True
            elif got_result:
                print(f"❌ FAIL: Pure coding query should have been rejected")
                return False
            else:
                print(f"❌ FAIL: No response received")
                return False
                
        except Exception as e:
            print(f"❌ FAIL: Exception: {e}")
            return False


async def main():
    """Run all manual test scenarios."""
    print("\n" + "="*80)
    print("IRIUM MANUAL TEST SCENARIOS - INTEGRATION TESTS")
    print("="*80)
    print("Prerequisites: Server must be running on http://localhost:8000")
    print("="*80)
    
    # Check if server is running
    try:
        async with httpx.AsyncClient() as client:
            health = await client.get(f"{API_BASE}/health", timeout=5.0)
            if health.status_code != 200:
                print("[X] ERROR: Server is not responding properly")
                return 1
            print("[OK] Server is running and healthy")
    except Exception as e:
        print(f"[X] ERROR: Cannot connect to server: {e}")
        print("Please start the server with: uvicorn app.main:app --reload")
        return 1
    
    results = []
    
    # Run test scenarios
    results.append(await test_scenario_1())
    results.append(await test_scenario_2())
    results.append(await test_scenario_3())
    results.append(await test_scenario_4())
    results.append(await test_scenario_5())
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    passed = sum(results)
    failed = len(results) - passed
    
    print(f"Total scenarios: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed == 0:
        print("\n✅ ALL INTEGRATION TESTS PASSED")
        return 0
    else:
        print(f"\n❌ {failed} INTEGRATION TEST(S) FAILED")
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)
