"""
PDF Page Counter

Utility to count pages in generated PDF files.
"""

from pathlib import Path
import fitz  # PyMuPDF

from app.core import logger


def count_pdf_pages(pdf_path: Path) -> int:
    """
    Count the number of pages in a PDF file.
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        Number of pages in the PDF
    """
    try:
        doc = fitz.open(str(pdf_path))
        page_count = len(doc)
        doc.close()
        return page_count
    except Exception as e:
        logger.error(f"Failed to count PDF pages: {e}")
        return 0
