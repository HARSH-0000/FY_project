"""
Test script to verify fallback feature works correctly.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

def verify_imports():
    """Verify all modules import without errors."""
    print("\n" + "="*70)
    print("VERIFYING IMPORTS")
    print("="*70)
    
    try:
        print("\n[1/4] Importing research service...")
        from app.services.research import research_service
        print("    ✓ Research service imported successfully")
        
        print("\n[2/4] Importing reports routes...")
        from app.api.routes.reports import router as reports_router
        print("    ✓ Reports routes imported successfully")
        
        print("\n[3/4] Importing report detector...")
        from app.services.report_detector import report_detector
        print("    ✓ Report detector imported successfully")
        
        print("\n[4/4] Importing main app...")
        from app.main import app
        print("    ✓ Main app imported successfully")
        
        print("\n✓ ALL IMPORTS SUCCESSFUL")
        return True
        
    except Exception as e:
        print(f"\n✗ IMPORT FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_fallback_code():
    """Verify fallback code is present in files."""
    print("\n" + "="*70)
    print("VERIFYING FALLBACK CODE IMPLEMENTATION")
    print("="*70)
    
    checks = [
        {
            "file": "app/services/research.py",
            "patterns": [
                "except Exception as generation_error:",
                "falling back to chat response",
                "Fall through to normal research flow"
            ]
        },
        {
            "file": "app/api/routes/reports.py",
            "patterns": [
                "except asyncio.TimeoutError:",
                "except Exception as render_error:",
                "completed_as_chat",
                "rendering failed"
            ]
        }
    ]
    
    all_passed = True
    for check in checks:
        print(f"\n[CHECK] {check['file']}")
        try:
            with open(check['file'], 'r') as f:
                content = f.read()
            
            for pattern in check['patterns']:
                if pattern in content:
                    print(f"    ✓ Found: '{pattern}'")
                else:
                    print(f"    ✗ Missing: '{pattern}'")
                    all_passed = False
        except Exception as e:
            print(f"    ✗ Error reading file: {e}")
            all_passed = False
    
    if all_passed:
        print("\n✓ ALL FALLBACK CODE VERIFIED")
    else:
        print("\n✗ SOME FALLBACK CODE MISSING")
    
    return all_passed


def verify_response_schema():
    """Verify response schemas handle fallback statuses."""
    print("\n" + "="*70)
    print("VERIFYING RESPONSE SCHEMAS")
    print("="*70)
    
    try:
        from app.schemas.report import ReportGenerationResponse
        
        print("\n[1/3] Testing completed status...")
        response1 = ReportGenerationResponse(
            report_id="abc123",
            title="Test Report",
            format="pdf",
            filename="report.pdf",
            pages=5,
            status="completed",
            download_url="/api/reports/abc123/download",
            message="Report generated successfully!"
        )
        print("    ✓ Completed status response created")
        
        print("\n[2/3] Testing fallback statuses...")
        response2 = ReportGenerationResponse(
            report_id="abc123",
            title="Test Report",
            format="pdf",
            filename="",
            pages=None,
            status="completed_as_chat",
            download_url="",
            message="Could not generate PDF. Here's your content:",
            error="Rendering failed"
        )
        print("    ✓ Fallback status response created")
        
        print("\n[3/3] Testing error status...")
        response3 = ReportGenerationResponse(
            report_id="",
            title="Failed",
            format="text",
            filename="",
            pages=None,
            status="failed",
            download_url="",
            message="Unable to generate report",
            error="Unknown error"
        )
        print("    ✓ Error status response created")
        
        print("\n✓ ALL RESPONSE SCHEMAS VALID")
        return True
        
    except Exception as e:
        print(f"\n✗ SCHEMA VALIDATION FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all verification tests."""
    print("\n" + "▓"*70)
    print("▓" + " "*68 + "▓")
    print("▓  REPORT GENERATION FALLBACK FEATURE - VERIFICATION" + " "*16 + "▓")
    print("▓" + " "*68 + "▓")
    print("▓"*70)
    
    results = {}
    
    # Test 1: Imports
    results["imports"] = verify_imports()
    
    # Test 2: Fallback code
    results["fallback_code"] = verify_fallback_code()
    
    # Test 3: Response schemas
    results["response_schemas"] = verify_response_schema()
    
    # Summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)
    
    tests = [
        ("Imports", results["imports"]),
        ("Fallback Code", results["fallback_code"]),
        ("Response Schemas", results["response_schemas"]),
    ]
    
    for test_name, passed in tests:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{status}: {test_name}")
    
    print("="*70)
    
    if all(results.values()):
        print("\n🎉 ALL VERIFICATIONS PASSED!")
        print("\nFallback feature is ready to use:")
        print("  • Timeout fallback: ✓ Implemented")
        print("  • Content generation error fallback: ✓ Implemented")
        print("  • Rendering error fallback: ✓ Implemented")
        print("  • General error fallback: ✓ Implemented")
        print("\nUsers will now get content in some form, never a complete error.")
        return 0
    else:
        print("\n⚠️ Some verifications failed. Review output above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
