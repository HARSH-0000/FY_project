"""
Comprehensive Test Suite for Report Generation Feature
Tests report detection, content generation, PDF/DOCX rendering, and API endpoints.
"""

import asyncio
import os
import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.services.report_detector import ReportDetector
from app.services.report_content_generator import ReportContentGenerator
from app.services.pdf_generator import PDFReportGenerator
from app.services.docx_generator import DOCXReportGenerator
from app.schemas.report import ReportRequest, ReportContent, ReportSection, ReportReference

client = TestClient(app)


def test_report_detection_positive_cases():
    """Verify report detector correctly identifies report requests."""
    detector = ReportDetector()
    
    # Explicit report keywords
    assert detector.is_report_request("Generate a PDF report on AI in accounting")
    assert detector.is_report_request("Create a Word document about inflation")
    assert detector.is_report_request("Generate report on market trends")
    assert detector.is_report_request("create a pdf on EBITDA analysis")
    assert detector.is_report_request("make a docx file about fintech regulations")
    
    # With page specifications
    assert detector.is_report_request("Generate a 3-page PDF on blockchain")
    assert detector.is_report_request("Create 5 page report on crypto markets")
    
    print("✓ Report detection positive cases passed")


def test_report_detection_negative_cases():
    """Verify report detector correctly rejects non-report queries."""
    detector = ReportDetector()
    
    # Regular questions
    assert not detector.is_report_request("What is EBITDA?")
    assert not detector.is_report_request("Explain inflation")
    assert not detector.is_report_request("Compare HDFC vs ICICI Bank")
    assert not detector.is_report_request("Search for Apple earnings")
    assert not detector.is_report_request("Tell me about AI in finance")
    
    # Edge cases
    assert not detector.is_report_request("I reported a bug")
    assert not detector.is_report_request("The document shows...")
    
    print("✓ Report detection negative cases passed")


def test_report_content_structure():
    """Verify ReportContent schema structure."""
    content = ReportContent(
        title="AI in Accounting",
        subtitle="Applications and Impact",
        author="IRIUM Research Assistant",
        topic="Artificial Intelligence in Financial Accounting",
        sections=[
            ReportSection(
                heading="Introduction",
                content="AI is transforming accounting practices..."
            ),
            ReportSection(
                heading="Applications",
                content="Key applications include automated bookkeeping..."
            )
        ],
        references=[
            ReportReference(
                title="AI in Finance Report 2024",
                url="https://example.com/report"
            )
        ],
        metadata={
            "generated_at": "2024-01-15T10:30:00Z",
            "word_count": 1200
        }
    )
    
    assert content.title == "AI in Accounting"
    assert len(content.sections) == 2
    assert content.sections[0].heading == "Introduction"
    assert len(content.references) == 1
    assert content.metadata["word_count"] == 1200
    
    print("✓ Report content structure validation passed")


def test_pdf_generation_basic():
    """Test PDF generation from ReportContent."""
    content = ReportContent(
        title="Test PDF Report",
        subtitle="Automated Test",
        author="IRIUM Test Suite",
        topic="PDF Generation Testing",
        sections=[
            ReportSection(
                heading="Section 1",
                content="This is the first section with some test content. " * 10
            ),
            ReportSection(
                heading="Section 2",
                content="This is the second section with more test content. " * 15
            )
        ],
        references=[
            ReportReference(
                title="Test Reference 1",
                url="https://example.com/test1"
            ),
            ReportReference(
                title="Test Reference 2",
                url="https://example.com/test2"
            )
        ],
        metadata={}
    )
    
    generator = PDFReportGenerator()
    output_path = "data/reports/test_report.pdf"
    
    # Ensure reports directory exists
    os.makedirs("data/reports", exist_ok=True)
    
    # Generate PDF
    result_path = generator.generate(content, output_path)
    
    # Verify file exists
    assert os.path.exists(result_path)
    assert result_path.endswith(".pdf")
    
    # Verify file size is reasonable
    file_size = os.path.getsize(result_path)
    assert file_size > 1000, "PDF file should be larger than 1KB"
    
    # Cleanup
    if os.path.exists(result_path):
        os.remove(result_path)
    
    print("✓ PDF generation basic test passed")


def test_docx_generation_basic():
    """Test DOCX generation from ReportContent."""
    content = ReportContent(
        title="Test Word Report",
        subtitle="Automated Test",
        author="IRIUM Test Suite",
        topic="DOCX Generation Testing",
        sections=[
            ReportSection(
                heading="Introduction",
                content="This is an introduction section for testing Word document generation. " * 10
            ),
            ReportSection(
                heading="Main Content",
                content="This is the main content section with substantial text. " * 20
            ),
            ReportSection(
                heading="Conclusion",
                content="This is the conclusion section wrapping up the test document. " * 10
            )
        ],
        references=[
            ReportReference(
                title="Word Test Reference",
                url="https://example.com/word-test"
            )
        ],
        metadata={}
    )
    
    generator = DOCXReportGenerator()
    output_path = "data/reports/test_report.docx"
    
    # Ensure reports directory exists
    os.makedirs("data/reports", exist_ok=True)
    
    # Generate DOCX
    result_path = generator.generate(content, output_path)
    
    # Verify file exists
    assert os.path.exists(result_path)
    assert result_path.endswith(".docx")
    
    # Verify file size is reasonable
    file_size = os.path.getsize(result_path)
    assert file_size > 5000, "DOCX file should be larger than 5KB"
    
    # Cleanup
    if os.path.exists(result_path):
        os.remove(result_path)
    
    print("✓ DOCX generation basic test passed")


def test_pdf_page_counting():
    """Test PDF page counting functionality."""
    from app.services.pdf_page_counter import count_pdf_pages
    
    # Generate a multi-section PDF
    content = ReportContent(
        title="Multi-Page Test Report",
        subtitle="Page Counting Test",
        author="IRIUM Test Suite",
        topic="Testing PDF Page Count",
        sections=[
            ReportSection(
                heading=f"Section {i}",
                content="Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 50
            ) for i in range(1, 6)  # 5 sections with substantial content
        ],
        references=[],
        metadata={}
    )
    
    generator = PDFReportGenerator()
    output_path = "data/reports/test_multipage.pdf"
    os.makedirs("data/reports", exist_ok=True)
    
    result_path = generator.generate(content, output_path)
    
    # Count pages
    page_count = count_pdf_pages(result_path)
    
    assert page_count > 1, "Multi-section report should have multiple pages"
    assert isinstance(page_count, int)
    
    # Cleanup
    if os.path.exists(result_path):
        os.remove(result_path)
    
    print(f"✓ PDF page counting test passed (counted {page_count} pages)")


def test_report_api_generate_endpoint():
    """Test /api/reports/generate endpoint."""
    response = client.post(
        "/api/reports/generate",
        json={
            "query": "Generate a 2-page PDF report on blockchain technology in finance",
            "format": "pdf",
            "pages": 2
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "report_id" in data
    assert "format" in data
    assert "status" in data
    assert data["format"] == "pdf"
    assert data["status"] in ["completed", "processing"]
    
    if data["status"] == "completed":
        assert "download_url" in data
        assert data["download_url"].startswith("/api/reports/")
        
        # Extract report_id and test download
        report_id = data["report_id"]
        download_response = client.get(f"/api/reports/{report_id}/download")
        
        assert download_response.status_code == 200
        assert download_response.headers["content-type"] == "application/pdf"
    
    print("✓ Report API generate endpoint test passed")


def test_report_api_invalid_format():
    """Test API validation for invalid report formats."""
    response = client.post(
        "/api/reports/generate",
        json={
            "query": "Generate a report on AI",
            "format": "invalid_format",  # Invalid format
            "pages": 3
        }
    )
    
    # Should return 422 validation error
    assert response.status_code == 422
    
    print("✓ Report API invalid format validation passed")


def test_report_api_status_endpoint():
    """Test /api/reports/{id}/status endpoint."""
    # First generate a report
    gen_response = client.post(
        "/api/reports/generate",
        json={
            "query": "Generate a 1-page PDF on fintech trends",
            "format": "pdf",
            "pages": 1
        }
    )
    
    assert gen_response.status_code == 200
    report_id = gen_response.json()["report_id"]
    
    # Check status
    status_response = client.get(f"/api/reports/{report_id}/status")
    
    assert status_response.status_code == 200
    status_data = status_response.json()
    
    assert "report_id" in status_data
    assert "status" in status_data
    assert status_data["report_id"] == report_id
    assert status_data["status"] in ["completed", "processing", "failed"]
    
    print("✓ Report API status endpoint test passed")


def test_report_api_download_nonexistent():
    """Test downloading a non-existent report returns 404."""
    response = client.get("/api/reports/nonexistent-id-12345/download")
    
    assert response.status_code == 404
    
    print("✓ Report API download non-existent test passed")


def test_content_generator_basic():
    """Test report content generator basic functionality."""
    async def _run():
        generator = ReportContentGenerator()
        
        request = ReportRequest(
            query="Generate a report on EBITDA analysis",
            format="pdf",
            pages=2
        )
        
        content = await generator.generate_content(request)
        
        assert content.title is not None
        assert len(content.title) > 0
        assert len(content.sections) > 0
        assert content.sections[0].heading is not None
        assert len(content.sections[0].content) > 100  # Should have substantial content
        
        print(f"✓ Content generator test passed (generated {len(content.sections)} sections)")
    
    asyncio.run(_run())


def test_format_detection_from_query():
    """Test automatic format detection from user query."""
    detector = ReportDetector()
    
    # PDF format detection
    is_report, metadata = detector.extract_report_metadata(
        "Generate a PDF report on AI"
    )
    assert is_report
    assert metadata["format"] == "pdf"
    
    # DOCX format detection
    is_report, metadata = detector.extract_report_metadata(
        "Create a Word document about inflation"
    )
    assert is_report
    assert metadata["format"] == "docx"
    
    # Page count detection
    is_report, metadata = detector.extract_report_metadata(
        "Generate a 5-page report on crypto"
    )
    assert is_report
    assert metadata["pages"] == 5
    
    print("✓ Format detection from query test passed")


def test_report_with_references():
    """Test that generated reports include proper references."""
    content = ReportContent(
        title="Test Report with References",
        subtitle="Reference Formatting Test",
        author="IRIUM",
        topic="Testing References",
        sections=[
            ReportSection(
                heading="Introduction",
                content="This report includes properly formatted references."
            )
        ],
        references=[
            ReportReference(
                title="Source 1: Financial Analysis Report 2024",
                url="https://example.com/financial-report-2024"
            ),
            ReportReference(
                title="Source 2: Market Trends Study",
                url="https://example.com/market-trends"
            ),
            ReportReference(
                title="Source 3: Economic Indicators",
                url="https://example.com/economic-indicators"
            )
        ],
        metadata={}
    )
    
    # Test PDF generation with references
    pdf_gen = PDFGenerator()
    pdf_path = "data/reports/test_references.pdf"
    os.makedirs("data/reports", exist_ok=True)
    
    result = pdf_gen.generate(content, pdf_path)
    assert os.path.exists(result)
    
    # Test DOCX generation with references
    docx_gen = DOCXGenerator()
    docx_path = "data/reports/test_references.docx"
    
    result = docx_gen.generate(content, docx_path)
    assert os.path.exists(result)
    
    # Cleanup
    if os.path.exists(pdf_path):
        os.remove(pdf_path)
    if os.path.exists(docx_path):
        os.remove(docx_path)
    
    print("✓ Report with references test passed")


if __name__ == "__main__":
    tests = [
        test_report_detection_positive_cases,
        test_report_detection_negative_cases,
        test_report_content_structure,
        test_pdf_generation_basic,
        test_docx_generation_basic,
        test_pdf_page_counting,
        test_format_detection_from_query,
        test_report_with_references,
        test_content_generator_basic,
        test_report_api_generate_endpoint,
        test_report_api_invalid_format,
        test_report_api_status_endpoint,
        test_report_api_download_nonexistent,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        print(f"\nRunning {test.__name__}...")
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print(f"\n{'='*60}")
    print(f"Test Results: {passed} passed, {failed} failed out of {len(tests)} total")
    print(f"{'='*60}")
    
    if failed == 0:
        print("🎉 All tests passed successfully!")
    else:
        print(f"⚠️  {failed} test(s) failed")
