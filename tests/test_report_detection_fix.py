"""
Test script to verify report detection fix in research flow.
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

async def test_report_detection():
    """Test that report requests are properly detected in research flow."""
    from app.services.report_detector import report_detector
    
    print("\n" + "="*70)
    print("TESTING REPORT DETECTION FIX")
    print("="*70)
    
    test_cases = [
        ("Generate a PDF report on AI in accounting", True),
        ("Create a Word document about blockchain", True),
        ("What is EBITDA?", False),
        ("Explain cryptocurrency", False),
        ("Generate report on fintech trends", True),
    ]
    
    passed = 0
    failed = 0
    
    for query, should_be_report in test_cases:
        print(f"\n[TEST] Query: '{query}'")
        print(f"  Expected: {'REPORT' if should_be_report else 'NORMAL CHAT'}")
        
        try:
            detection = await report_detector.detect(query)
            is_report = detection.is_report_request
            
            if is_report == should_be_report:
                print(f"  ✓ PASS - Detected as: {'REPORT' if is_report else 'NORMAL CHAT'}")
                if is_report:
                    print(f"    Topic: {detection.topic}")
                    print(f"    Format: {detection.format}")
                passed += 1
            else:
                print(f"  ✗ FAIL - Detected as: {'REPORT' if is_report else 'NORMAL CHAT'}")
                failed += 1
        except Exception as e:
            print(f"  ✗ ERROR: {e}")
            failed += 1
    
    print("\n" + "="*70)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*70)
    
    return failed == 0


async def test_research_service_integration():
    """Test that research service properly routes report requests."""
    from app.services.research import research_service
    
    print("\n" + "="*70)
    print("TESTING RESEARCH SERVICE INTEGRATION")
    print("="*70)
    
    # This should be detected as a report request and generate a report
    query = "Generate a PDF report on artificial intelligence in finance"
    
    print(f"\n[TEST] Query: '{query}'")
    print("  Expected: Report generation response with download URL")
    
    try:
        result = await research_service.execute_research(
            query=query,
            bypass_cache=True,
            user_id=None,
            session_id=None
        )
        
        # Check if it's a report response
        if result.get("type") == "report":
            print("  ✓ PASS - Report response received")
            print(f"    Report ID: {result.get('report_id')}")
            print(f"    Title: {result.get('title')}")
            print(f"    Format: {result.get('format')}")
            print(f"    Download URL: {result.get('download_url')}")
            print(f"    Pages: {result.get('pages', '?')}")
            
            # Verify file exists
            import os
            report_id = result.get('report_id')
            report_format = result.get('format')
            file_path = f"data/reports/report_{report_id}.{report_format}"
            
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                print(f"    File exists: {file_path} ({file_size:,} bytes)")
                
                # Cleanup test file
                os.remove(file_path)
                print(f"    Cleaned up test file")
                
                return True
            else:
                print(f"    ✗ FAIL - File not found: {file_path}")
                return False
        else:
            print(f"  ✗ FAIL - Got normal response instead of report")
            print(f"    Response type: {result.get('route', 'unknown')}")
            print(f"    Answer preview: {str(result.get('answer', ''))[:100]}")
            return False
            
    except Exception as e:
        print(f"  ✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("\n" + "▓"*70)
    print("▓" + " "*68 + "▓")
    print("▓  REPORT GENERATION FIX - VERIFICATION TESTS" + " "*23 + "▓")
    print("▓" + " "*68 + "▓")
    print("▓"*70)
    
    # Test 1: Report detection
    test1_passed = await test_report_detection()
    
    # Test 2: Research service integration
    test2_passed = await test_research_service_integration()
    
    # Summary
    print("\n" + "="*70)
    print("FINAL RESULTS")
    print("="*70)
    print(f"Report Detection: {'✓ PASSED' if test1_passed else '✗ FAILED'}")
    print(f"Research Service Integration: {'✓ PASSED' if test2_passed else '✗ FAILED'}")
    print("="*70)
    
    if test1_passed and test2_passed:
        print("\n🎉 All tests PASSED! Report generation fix is working correctly.")
        return 0
    else:
        print("\n⚠️  Some tests FAILED. Please review the output above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
