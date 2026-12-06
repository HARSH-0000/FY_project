"""
Main Document Parser for Irium
Delegates to specific parsers based on file type (PDF, Images, DOCX, TXT).
"""

from typing import Dict, Any
from app.documents.pdf_parser import pdf_parser
from app.documents.image_parser import image_parser
from app.documents.docx_parser import docx_parser
from app.core import logger, settings
import importlib.util


class DocumentParser:
    """Main document parser that delegates to specific parsers."""

    IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    def parse(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """
        Parse document based on file type.

        Args:
            file_path: Path to file
            file_type: File type (pdf, png, jpg, jpeg, webp, docx, txt)

        Returns:
            Dict with text_content, metadata, and optional pages list.
        """
        file_type = file_type.lower()
        try:
            if file_type in {"pdf", "docx"}:
                if settings.DOCUMENT_PARSER_BACKEND == "legacy":
                    logger.warning("Explicit legacy parser override selected for %s.", file_type)
                    if file_type == "pdf":
                        return pdf_parser.parse(file_path)
                    return docx_parser.parse(file_path)

                if importlib.util.find_spec("docling") is None:
                    # Keep PDF/DOCX uploads working in lightweight deployments where
                    # the optional Docling extra is not installed (including the
                    # standard EC2 image). Use the existing parsers only for this
                    # missing-dependency case; real Docling conversion errors remain
                    # visible instead of being silently hidden by a second parser.
                    logger.warning(
                        "Docling is not installed; using the legacy %s parser. "
                        "Install the 'docling' optional extra for layout-aware parsing.",
                        file_type.upper(),
                    )
                    if file_type == "pdf":
                        return pdf_parser.parse(file_path)
                    return docx_parser.parse(file_path)
                from app.documents.docling_parser import DoclingParser
                # No silent fallback: surface parsing failures rather than returning
                # lower-quality or incomplete text without telling the caller.
                return DoclingParser().parse(file_path, file_type)

            logger.info(f"Parsing document: {file_path} (type: {file_type})")

            if file_type == "pdf":
                return pdf_parser.parse(file_path)
            elif file_type in self.IMAGE_EXTENSIONS:
                return image_parser.parse(file_path, file_type)
            elif file_type == "docx":
                return docx_parser.parse(file_path)
            elif file_type == "txt":
                return self._parse_txt(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")

        except Exception as e:
            logger.error(f"Document parsing failed for {file_path}: {e}")
            raise

    def _parse_txt(self, file_path: str) -> Dict[str, Any]:
        """Parse plain text file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                text_content = f.read()

            metadata = {
                "total_pages": 1,
                "char_count": len(text_content),
                "line_count": text_content.count("\n") + 1,
                "pages": [{
                    "page_number": 1,
                    "char_count": len(text_content)
                }]
            }

            logger.info(f"TXT parsed successfully: {len(text_content)} characters")

            return {
                "text_content": f"--- Page 1 ---\n{text_content}",
                "metadata": metadata,
                "pages": [{
                    "page_number": 1,
                    "text": text_content
                }]
            }

        except Exception as e:
            logger.error(f"Failed to parse TXT {file_path}: {e}")
            raise


# Global document parser instance
document_parser = DocumentParser()
