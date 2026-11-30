"""
DOCX Report Generator

Generates professional Word documents (DOCX) using python-docx.
Creates editable reports with proper styles, headings, tables, and formatting.
"""

from pathlib import Path
from typing import List, Dict
from datetime import datetime

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from app.schemas.report import ReportContent, ReportSection, ReportReference
from app.core import logger


class DOCXReportGenerator:
    """Generates professional DOCX reports from ReportContent."""
    
    def __init__(self):
        pass
    
    def generate(self, report: ReportContent, output_path: Path) -> Path:
        """
        Generate DOCX report from ReportContent.
        
        Args:
            report: Structured report content
            output_path: Where to save the DOCX file
            
        Returns:
            Path to generated DOCX file
        """
        logger.info(f"Generating DOCX report: {report.title}")
        
        # Create document
        doc = Document()
        
        # Set document properties
        doc.core_properties.title = report.title
        doc.core_properties.author = report.author
        doc.core_properties.created = report.generated_at
        
        # Setup styles
        self._setup_styles(doc)
        
        # Title page
        self._build_title_page(doc, report)
        
        # Executive summary
        if report.executive_summary:
            doc.add_page_break()
            self._build_executive_summary(doc, report.executive_summary)
        
        # Main sections
        for section in report.sections:
            self._build_section(doc, section)
        
        # Conclusion
        if report.conclusion:
            self._build_conclusion(doc, report.conclusion)
        
        # References
        if report.references:
            doc.add_page_break()
            self._build_references(doc, report.references)
        
        # Appendix
        if report.appendix:
            doc.add_page_break()
            self._build_appendix(doc, report.appendix)
        
        # Add page numbers (footer)
        self._add_page_numbers(doc)
        
        # Save document
        doc.save(str(output_path))
        logger.info(f"DOCX report generated: {output_path}")
        
        return output_path
    
    def _setup_styles(self, doc: Document):
        """Setup custom styles for the document."""
        styles = doc.styles
        
        # Report Title style
        try:
            title_style = styles.add_style('ReportTitle', WD_STYLE_TYPE.PARAGRAPH)
            title_style.font.name = 'Calibri'
            title_style.font.size = Pt(28)
            title_style.font.bold = True
            title_style.font.color.rgb = RGBColor(26, 86, 219)  # Blue
            title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            title_style.paragraph_format.space_after = Pt(6)
        except:
            pass  # Style might already exist
        
        # Report Subtitle style
        try:
            subtitle_style = styles.add_style('ReportSubtitle', WD_STYLE_TYPE.PARAGRAPH)
            subtitle_style.font.name = 'Calibri'
            subtitle_style.font.size = Pt(14)
            subtitle_style.font.color.rgb = RGBColor(128, 128, 128)
            subtitle_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            subtitle_style.paragraph_format.space_after = Pt(20)
        except:
            pass
        
        # Metadata style
        try:
            meta_style = styles.add_style('Metadata', WD_STYLE_TYPE.PARAGRAPH)
            meta_style.font.name = 'Calibri'
            meta_style.font.size = Pt(10)
            meta_style.font.color.rgb = RGBColor(107, 114, 128)
            meta_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        except:
            pass
    
    def _build_title_page(self, doc: Document, report: ReportContent):
        """Build title page."""
        # Add spacing
        for _ in range(3):
            doc.add_paragraph()
        
        # Title
        title = doc.add_paragraph(report.title, style='ReportTitle')
        
        # Subtitle
        if report.subtitle:
            subtitle = doc.add_paragraph(report.subtitle, style='ReportSubtitle')
        
        # Add spacing
        doc.add_paragraph()
        
        # Author
        author_para = doc.add_paragraph(style='Metadata')
        author_para.add_run('Prepared by: ').bold = True
        author_para.add_run(report.author)
        
        # Date
        date_para = doc.add_paragraph(style='Metadata')
        date_para.add_run('Date: ').bold = True
        date_para.add_run(report.date)
        
        # Topic
        if report.topic:
            doc.add_paragraph()
            topic_para = doc.add_paragraph()
            topic_para.add_run('Topic: ').bold = True
            topic_para.add_run(report.topic)
    
    def _build_executive_summary(self, doc: Document, summary: str):
        """Build executive summary section."""
        doc.add_heading('Executive Summary', level=1)
        
        for para in summary.split('\n\n'):
            if para.strip():
                doc.add_paragraph(para.strip())
    
    def _build_section(self, doc: Document, section: ReportSection):
        """Build a report section."""
        # Section heading (use Word heading levels)
        doc.add_heading(section.heading, level=min(section.level, 9))
        
        # Content based on type
        if section.content_type == "paragraph" and isinstance(section.content, str):
            for para in section.content.split('\n\n'):
                if para.strip():
                    doc.add_paragraph(para.strip())
        
        elif section.content_type == "list" and isinstance(section.content, list):
            for item in section.content:
                if item:
                    doc.add_paragraph(item, style='List Bullet')
        
        elif section.content_type == "numbered_list" and isinstance(section.content, list):
            for item in section.content:
                if item:
                    doc.add_paragraph(item, style='List Number')
        
        elif section.content_type == "table" and isinstance(section.content, dict):
            self._build_table(doc, section.content)
        
        # Citations
        if section.citations:
            citation_para = doc.add_paragraph()
            citation_para.add_run(f"[{', '.join(str(c) for c in section.citations)}]").font.size = Pt(9)
            citation_para.paragraph_format.left_indent = Inches(0.5)
    
    def _build_table(self, doc: Document, table_data: Dict):
        """Build a table."""
        headers = table_data.get('headers', [])
        rows = table_data.get('rows', [])
        caption = table_data.get('caption')
        
        if not headers or not rows:
            return
        
        # Create table
        table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.style = 'Light Grid Accent 1'
        
        # Header row
        header_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            header_cells[i].text = str(header)
            # Make header bold
            for paragraph in header_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
        
        # Data rows
        for row_idx, row_data in enumerate(rows, start=1):
            row_cells = table.rows[row_idx].cells
            for col_idx, cell_data in enumerate(row_data):
                row_cells[col_idx].text = str(cell_data)
        
        # Caption
        if caption:
            caption_para = doc.add_paragraph(caption)
            caption_para.runs[0].font.italic = True
            caption_para.runs[0].font.size = Pt(9)
    
    def _build_conclusion(self, doc: Document, conclusion: str):
        """Build conclusion section."""
        doc.add_heading('Conclusion', level=1)
        
        for para in conclusion.split('\n\n'):
            if para.strip():
                doc.add_paragraph(para.strip())
    
    def _build_references(self, doc: Document, references: List[ReportReference]):
        """Build references section."""
        doc.add_heading('References', level=1)
        
        for ref in sorted(references, key=lambda r: r.ref_id):
            para = doc.add_paragraph()
            
            # Reference number
            para.add_run(f"[{ref.ref_id}] ").bold = True
            
            # Title
            para.add_run(ref.title).bold = True
            para.add_run(". ")
            
            # Source
            if ref.source:
                para.add_run(ref.source)
                para.add_run(". ")
            
            # URL
            if ref.url:
                self._add_hyperlink(para, ref.url, ref.url)
                para.add_run(". ")
            
            # Date
            if ref.date:
                para.add_run(f"({ref.date})")
            
            # Styling
            para.paragraph_format.left_indent = Inches(0.5)
            para.paragraph_format.space_after = Pt(6)
    
    def _build_appendix(self, doc: Document, appendix: List[ReportSection]):
        """Build appendix section."""
        doc.add_heading('Appendix', level=1)
        
        for section in appendix:
            self._build_section(doc, section)
    
    def _add_hyperlink(self, paragraph, url: str, text: str):
        """Add a hyperlink to a paragraph."""
        # This is a workaround for python-docx not having built-in hyperlink support
        part = paragraph.part
        r_id = part.relate_to(url, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink', is_external=True)
        
        hyperlink = OxmlElement('w:hyperlink')
        hyperlink.set(qn('r:id'), r_id)
        
        new_run = OxmlElement('w:r')
        rPr = OxmlElement('w:rPr')
        
        # Hyperlink styling
        new_run.append(rPr)
        new_run.text = text
        hyperlink.append(new_run)
        
        paragraph._element.append(hyperlink)
        
        return hyperlink
    
    def _add_page_numbers(self, doc: Document):
        """Add page numbers to the document footer."""
        for section in doc.sections:
            footer = section.footer
            footer_para = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
            footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Add page number field
            run = footer_para.add_run()
            fldChar1 = OxmlElement('w:fldChar')
            fldChar1.set(qn('w:fldCharType'), 'begin')
            
            instrText = OxmlElement('w:instrText')
            instrText.set(qn('xml:space'), 'preserve')
            instrText.text = 'PAGE'
            
            fldChar2 = OxmlElement('w:fldChar')
            fldChar2.set(qn('w:fldCharType'), 'end')
            
            run._element.append(fldChar1)
            run._element.append(instrText)
            run._element.append(fldChar2)


# Global instance
docx_generator = DOCXReportGenerator()
