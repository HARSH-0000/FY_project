"""
Optional Docling-based parser for layout-aware PDF/DOCX extraction.

Docling is an optional dependency to keep the default EC2 image lightweight.
Set DOCUMENT_PARSER_BACKEND=docling and install requirements-docling.txt to enable it.
"""
from collections import defaultdict
import threading
from typing import Any, Dict
from app.core import logger


class DoclingParser:
    _converter = None
    _converter_lock = threading.Lock()
    _conversion_lock = threading.Lock()

    @classmethod
    def _get_converter(cls):
        if cls._converter is not None:
            return cls._converter
        with cls._converter_lock:
            if cls._converter is None:
                from docling.datamodel.base_models import InputFormat
                from docling.datamodel.pipeline_options import PdfPipelineOptions
                from docling.document_converter import DocumentConverter, PdfFormatOption

                options = PdfPipelineOptions(
                    do_ocr=True,
                    do_table_structure=True,
                    generate_page_images=False,
                    generate_picture_images=False,
                )
                cls._converter = DocumentConverter(
                    allowed_formats=[InputFormat.PDF, InputFormat.DOCX],
                    format_options={
                        InputFormat.PDF: PdfFormatOption(pipeline_options=options)
                    },
                )
        return cls._converter

    def parse(self, file_path: str, file_type: str) -> Dict[str, Any]:
        with self._conversion_lock:
            result = self._get_converter().convert(file_path)
        doc = result.document
        page_blocks = defaultdict(list)
        document_items = []

        for item, level in doc.iterate_items():
            provenance = getattr(item, "prov", None) or []
            page_number = getattr(provenance[0], "page_no", 1) if provenance else 1
            label = getattr(getattr(item, "label", None), "name", "text").lower()
            text = (getattr(item, "text", None) or "").strip()

            if "table" in label:
                try:
                    text = item.export_to_markdown()
                except TypeError:
                    try:
                        text = item.export_to_markdown(doc=doc)
                    except Exception:
                        pass
                except Exception:
                    pass
            if not text:
                continue

            if "section_header" in label:
                text = f"{'#' * max(2, min(int(getattr(item, 'level', level) or 1) + 1, 6))} {text}"
            elif "list_item" in label:
                text = f"- {text}"

            page_blocks[page_number].append(text)
            document_items.append({"page_number": page_number, "label": label})

        pages = [
            {"page_number": page_no, "text": "\n\n".join(blocks), "structure_aware": True}
            for page_no, blocks in sorted(page_blocks.items())
        ]
        if not pages:
            markdown = doc.export_to_markdown()
            pages = [{"page_number": 1, "text": markdown, "structure_aware": True}]

        full_text = "\n\n".join(
            f"--- Page {page['page_number']} ---\n{page['text']}" for page in pages
        )
        if not full_text.strip():
            raise ValueError("Docling could not extract readable content from this document.")

        metadata = {
            "parser": "docling",
            "structure_aware": True,
            "total_pages": max((p["page_number"] for p in pages), default=1),
            "item_count": len(document_items),
            "table_count": sum("table" in item["label"] for item in document_items),
        }
        logger.info(
            "Docling parsed %s: %s pages, %s structured items, %s tables",
            file_type, metadata["total_pages"], metadata["item_count"], metadata["table_count"],
        )
        return {"text_content": full_text, "metadata": metadata, "pages": pages}
