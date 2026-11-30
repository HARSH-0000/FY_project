"""
Simple Report Generation Tests
Focus on core functionality without full API integration.
"""

import os
from pathlib import Path
from datetime import datetime

# Add project root to path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.pdf_generator import PDFReportGenerator
from app.services.docx_generator import DOCXReportGenerator
from app.schemas.report import ReportContent, ReportSection, ReportReference


def test_pdf_basic_generation():
    """Test basic PDF generation."""
    print("\n[TEST] PDF Basic Generation...")
    
    content = ReportContent(
        title="Test Financial Report",
        subtitle="Quarterly Analysis Q4 2024",
        author="IRIUM Test Suite",
        topic="Financial Analysis Testing",
        format="pdf",
        sections=[
            ReportSection(
                heading="Executive Summary",
                level=1,
                content="This report provides an overview of Q4 2024 financial performance. Key metrics show positive growth across major sectors."
            ),
            ReportSection(
                heading="Market Overview",
                level=1,
                content="The financial markets experienced volatility in Q4, driven by macroeconomic factors including inflation rates and policy changes."
            ),
            ReportSection(
                heading="Key Findings",
                level=2,
                content_type="list",
                content=[
                    "Revenue increased by 15% year-over-year",
                    "Operating margins improved to 22%",
                    "Customer acquisition cost decreased by 8%",
                    "Net profit margin reached 18%"
                ]
            )
        ],
        references=[
            ReportReference(
                ref_id=1,
                title="Financial Market Report 2024",
                url="https://example.com/market-report",
                source="Financial Times"
            ),
            ReportReference(
                ref_id=2,
                title="Economic Outlook Q4 2024",
                url="https://example.com/outlook",
                source="Bloomberg"
            )
        ]
    )
    
    # Generate PDF
    generator = PDFReportGenerator()
    output_dir = Path("data/reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / "test_simple.pdf"
    result = generator.generate(content, str(output_path))
    
    assert os.path.exists(result), f"PDF file not created at {result}"
    assert os.path.getsize(result) > 1000, "PDF file is too small"
    
    print(f"✓ PDF generated successfully: {result}")
    print(f"  File size: {os.path.getsize(result):,} bytes")
    
    return result


def test_docx_basic_generation():
    """Test basic DOCX generation."""
    print("\n[TEST] DOCX Basic Generation...")
    
    content = ReportContent(
        title="AI in Financial Services",
        subtitle="Opportunities and Challenges",
        author="IRIUM Research Team",
        topic="Artificial Intelligence in Finance",
        format="docx",
        sections=[
            ReportSection(
                heading="Introduction",
                level=1,
                content="Artificial Intelligence is transforming the financial services industry, enabling automation, enhanced risk management, and improved customer experiences."
            ),
            ReportSection(
                heading="Key Applications",
                level=1,
                content_type="numbered_list",
                content=[
                    "Fraud detection and prevention systems",
                    "Algorithmic trading and portfolio management",
                    "Credit scoring and lending decisions",
                    "Customer service chatbots and virtual assistants",
                    "Regulatory compliance and reporting"
                ]
            ),
            ReportSection(
                heading="Benefits",
                level=2,
                content="AI technologies offer numerous benefits including cost reduction, improved accuracy, real-time processing, and enhanced decision-making capabilities."
            ),
            ReportSection(
                heading="Challenges",
                level=2,
                content="Despite the benefits, organizations face challenges such as data quality issues, regulatory compliance, explainability requirements, and integration with legacy systems."
            )
        ],
        references=[
            ReportReference(
                ref_id=1,
                title="AI in Finance: Current Trends",
                url="https://example.com/ai-finance",
                source="McKinsey & Company"
            )
        ]
    )
    
    # Generate DOCX
    generator = DOCXReportGenerator()
    output_dir = Path("data/reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / "test_simple.docx"
    result = generator.generate(content, str(output_path))
    
    assert os.path.exists(result), f"DOCX file not created at {result}"
    assert os.path.getsize(result) > 5000, "DOCX file is too small"
    
    print(f"✓ DOCX generated successfully: {result}")
    print(f"  File size: {os.path.getsize(result):,} bytes")
    
    return result


def test_pdf_multi_section():
    """Test PDF with multiple sections and complex content."""
    print("\n[TEST] PDF Multi-Section Generation...")
    
    content = ReportContent(
        title="Blockchain Technology in Banking",
        subtitle="A Comprehensive Analysis",
        author="IRIUM AI Research",
        topic="Blockchain in Financial Sector",
        format="pdf",
        sections=[
            ReportSection(
                heading="Introduction",
                level=1,
                content="Blockchain technology represents a paradigm shift in how financial transactions are recorded, verified, and settled. This report examines the current state and future potential of blockchain in banking."
            ),
            ReportSection(
                heading="Technology Overview",
                level=1,
                content="Blockchain is a distributed ledger technology that enables secure, transparent, and immutable record-keeping across a network of participants without requiring a central authority."
            ),
            ReportSection(
                heading="Use Cases",
                level=2,
                content_type="list",
                content=[
                    "Cross-border payments and remittances",
                    "Trade finance and supply chain tracking",
                    "Securities settlement and clearing",
                    "Digital identity verification",
                    "Smart contracts for automated transactions"
                ]
            ),
            ReportSection(
                heading="Benefits for Financial Institutions",
                level=2,
                content="Banks can achieve significant cost savings through reduced intermediaries, faster settlement times, enhanced security, and improved transparency in transactions."
            ),
            ReportSection(
                heading="Implementation Challenges",
                level=2,
                content="Key challenges include scalability limitations, regulatory uncertainty, interoperability between different blockchain networks, and the need for industry-wide standards."
            ),
            ReportSection(
                heading="Conclusion",
                level=1,
                content="While blockchain technology shows immense promise for transforming banking operations, successful implementation requires careful consideration of technical, regulatory, and business factors."
            )
        ],
        references=[
            ReportReference(
                ref_id=1,
                title="Blockchain in Banking: Reality vs. Hype",
                url="https://example.com/blockchain-banking",
                source="Deloitte Insights"
            ),
            ReportReference(
                ref_id=2,
                title="Distributed Ledger Technology in Finance",
                url="https://example.com/dlt-finance",
                source="World Economic Forum"
            ),
            ReportReference(
                ref_id=3,
                title="The Future of Payments",
                url="https://example.com/future-payments",
                source="JP Morgan Research"
            )
        ]
    )
    
    generator = PDFReportGenerator()
    output_dir = Path("data/reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / "test_multi_section.pdf"
    result = generator.generate(content, str(output_path))
    
    assert os.path.exists(result)
    file_size = os.path.getsize(result)
    assert file_size > 5000, "PDF should be substantial with multiple sections"
    
    print(f"✓ Multi-section PDF generated: {result}")
    print(f"  Sections: {len(content.sections)}")
    print(f"  References: {len(content.references)}")
    print(f"  File size: {file_size:,} bytes")
    
    return result


def test_pdf_page_counting():
    """Test PDF page counting."""
    print("\n[TEST] PDF Page Counting...")
    
    from app.services.pdf_page_counter import count_pdf_pages
    
    # Generate a PDF first
    pdf_path = test_pdf_multi_section()
    
    # Count pages
    page_count = count_pdf_pages(Path(pdf_path))
    
    assert page_count > 0, "Should have at least one page"
    assert isinstance(page_count, int)
    
    print(f"✓ PDF has {page_count} page(s)")
    
    return page_count


def cleanup_test_files():
    """Clean up generated test files."""
    print("\n[CLEANUP] Removing test files...")
    
    test_files = [
        "data/reports/test_simple.pdf",
        "data/reports/test_simple.docx",
        "data/reports/test_multi_section.pdf"
    ]
    
    removed_count = 0
    for filepath in test_files:
        if os.path.exists(filepath):
            os.remove(filepath)
            removed_count += 1
            print(f"  Removed: {filepath}")
    
    print(f"✓ Cleaned up {removed_count} test file(s)")


if __name__ == "__main__":
    print("="*70)
    print("IRIUM Report Generation - Simple Test Suite")
    print("="*70)
    
    tests = [
        ("PDF Basic Generation", test_pdf_basic_generation),
        ("DOCX Basic Generation", test_docx_basic_generation),
        ("PDF Multi-Section", test_pdf_multi_section),
        ("PDF Page Counting", test_pdf_page_counting),
    ]
    
    passed = 0
    failed = 0
    results = []
    
    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
            results.append((test_name, "PASSED"))
        except Exception as e:
            failed += 1
            results.append((test_name, f"FAILED: {str(e)}"))
            print(f"✗ {test_name} FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    # Cleanup
    try:
        cleanup_test_files()
    except Exception as e:
        print(f"⚠ Cleanup failed: {e}")
    
    # Summary
    print("\n" + "="*70)
    print("TEST RESULTS SUMMARY")
    print("="*70)
    
    for test_name, result in results:
        status_icon = "✓" if "PASSED" in result else "✗"
        print(f"{status_icon} {test_name}: {result}")
    
    print("\n" + "-"*70)
    print(f"Total: {len(tests)} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("-"*70)
    
    if failed == 0:
        print("\n🎉 All tests passed successfully!")
        sys.exit(0)
    else:
        print(f"\n⚠️ {failed} test(s) failed")
        sys.exit(1)
