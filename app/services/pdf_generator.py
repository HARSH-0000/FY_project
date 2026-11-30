"""
PDF Report Generator

Generates professional PDF reports using ReportLab.
Handles headings, paragraphs, lists, tables, page numbering, and citations.
"""

from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import re

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    Table, TableStyle, ListFlowable, ListItem
)
from reportlab.pdfgen import canvas

from app.schemas.report import ReportContent, ReportSection, ReportReference
from app.core import logger


class NumberedCanvas(canvas.Canvas):
    """Custom canvas for page numbering and headers."""
    
    def __init__(self, *args, report_title='', **kwargs):
        self.report_title = report_title
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
    
    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()
    
    def save(self):
        """Add page numbers and headers to all pages."""
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            self.draw_header()
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)
    
    def draw_page_number(self, page_count):
        """Draw page number at bottom center."""
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.grey)
        page_num = f"Page {self._pageNumber} of {page_count}"
        self.drawCentredString(A4[0] / 2, 15 * mm, page_num)
    
    def draw_header(self):
        """Draw header with report title (except first page)."""
        if self._pageNumber > 1:
            self.setFont("Helvetica", 9)
            self.setFillColor(colors.grey)
            self.drawString(25 * mm, A4[1] - 15 * mm, self.report_title[:60])
            # Draw horizontal line
            self.setStrokeColor(colors.lightgrey)
            self.setLineWidth(0.5)
            self.line(25 * mm, A4[1] - 17 * mm, A4[0] - 25 * mm, A4[1] - 17 * mm)


class PDFReportGenerator:
    """Generates professional PDF reports from ReportContent."""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Create custom paragraph styles for the report."""
        
        # Title style
        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a56db'),
            spaceAfter=6,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='ReportSubtitle',
            parent=self.styles['Normal'],
            fontSize=14,
            textColor=colors.grey,
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica'
        ))
        
        # Metadata style (author, date)
        self.styles.add(ParagraphStyle(
            name='Metadata',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.grey,
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica'
        ))
        
        # Section heading styles (custom versions to avoid conflicts)
        for level in range(1, 5):
            font_sizes = {1: 18, 2: 16, 3: 14, 4: 12}
            space_befores = {1: 20, 2: 16, 3: 12, 4: 10}
            
            style_name = f'SectionHeading{level}'
            if style_name not in self.styles:
                self.styles.add(ParagraphStyle(
                    name=style_name,
                    parent=self.styles['Heading1'],
                    fontSize=font_sizes[level],
                    textColor=colors.HexColor('#1e40af'),
                    spaceBefore=space_befores[level],
                    spaceAfter=8,
                    fontName='Helvetica-Bold'
                ))
        
        # Body text with justification
        self.styles.add(ParagraphStyle(
            name='BodyJustify',
            parent=self.styles['BodyText'],
            fontSize=11,
            leading=14,
            alignment=TA_JUSTIFY,
            spaceAfter=12,
            fontName='Times-Roman'
        ))
        
        # Citation style
        self.styles.add(ParagraphStyle(
            name='Citation',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#6b7280'),
            leftIndent=20,
            fontName='Helvetica'
        ))
    
    def generate(self, report: ReportContent, output_path: Path) -> Path:
        """
        Generate PDF report from ReportContent.
        
        Args:
            report: Structured report content
            output_path: Where to save the PDF
            
        Returns:
            Path to generated PDF file
        """
        logger.info(f"Generating PDF report: {report.title}")
        
        # Create PDF document
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=25 * mm,
            leftMargin=25 * mm,
            topMargin=25 * mm,
            bottomMargin=25 * mm,
            title=report.title,
            author=report.author
        )
        
        # Build document content
        story = []
        
        # Title page
        story.extend(self._build_title_page(report))
        
        # Executive summary (if present)
        if report.executive_summary:
            story.append(PageBreak())
            story.extend(self._build_executive_summary(report.executive_summary))
        
        # Main sections
        for section in report.sections:
            story.extend(self._build_section(section))
        
        # Conclusion (if present)
        if report.conclusion:
            story.extend(self._build_conclusion(report.conclusion))
        
        # References
        if report.references:
            story.append(PageBreak())
            story.extend(self._build_references(report.references))
        
        # Appendix (if present)
        if report.appendix:
            story.append(PageBreak())
            story.extend(self._build_appendix(report.appendix))
        
        # Build PDF with custom canvas for page numbering
        doc.build(
            story,
            canvasmaker=lambda *args, **kwargs: NumberedCanvas(
                *args, report_title=report.title, **kwargs
            )
        )
        
        logger.info(f"PDF report generated: {output_path}")
        return output_path
    
    def _build_title_page(self, report: ReportContent) -> List:
        """Build title page elements."""
        elements = []
        
        # Add some top spacing
        elements.append(Spacer(1, 40))
        
        # Title
        elements.append(Paragraph(self._escape_html(report.title), self.styles['ReportTitle']))
        
        # Subtitle (if present)
        if report.subtitle:
            elements.append(Paragraph(self._escape_html(report.subtitle), self.styles['ReportSubtitle']))
        
        # Author and date
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"<b>Prepared by:</b> {self._escape_html(report.author)}", self.styles['Metadata']))
        elements.append(Paragraph(f"<b>Date:</b> {report.date}", self.styles['Metadata']))
        
        # Topic info
        if report.topic:
            elements.append(Spacer(1, 20))
            elements.append(Paragraph(f"<b>Topic:</b> {self._escape_html(report.topic)}", self.styles['BodyJustify']))
        
        return elements
    
    def _build_executive_summary(self, summary: str) -> List:
        """Build executive summary section."""
        elements = []
        elements.append(Paragraph("Executive Summary", self.styles['SectionHeading1']))
        elements.append(Spacer(1, 12))
        
        # Split into paragraphs
        for para in summary.split('\n\n'):
            if para.strip():
                elements.append(Paragraph(self._escape_html(para.strip()), self.styles['BodyJustify']))
                elements.append(Spacer(1, 6))
        
        return elements
    
    def _build_section(self, section: ReportSection) -> List:
        """Build a report section."""
        elements = []
        
        # Section heading
        style_name = f'SectionHeading{min(section.level, 4)}'
        elements.append(Paragraph(self._escape_html(section.heading), self.styles[style_name]))
        elements.append(Spacer(1, 8))
        
        # Section content based on type
        if section.content_type == "paragraph":
            if isinstance(section.content, str):
                # Split into paragraphs
                for para in section.content.split('\n\n'):
                    if para.strip():
                        elements.append(Paragraph(self._escape_html(para.strip()), self.styles['BodyJustify']))
                        elements.append(Spacer(1, 6))
        
        elif section.content_type == "list" and isinstance(section.content, list):
            # Bullet list
            bullet_items = [
                ListItem(Paragraph(self._escape_html(item), self.styles['BodyText']), leftIndent=20)
                for item in section.content if item
            ]
            elements.append(ListFlowable(bullet_items, bulletType='bullet'))
            elements.append(Spacer(1, 10))
        
        elif section.content_type == "numbered_list" and isinstance(section.content, list):
            # Numbered list
            numbered_items = [
                ListItem(Paragraph(self._escape_html(item), self.styles['BodyText']), leftIndent=20)
                for item in section.content if item
            ]
            elements.append(ListFlowable(numbered_items, bulletType='1'))
            elements.append(Spacer(1, 10))
        
        elif section.content_type == "table" and isinstance(section.content, dict):
            # Table
            elements.extend(self._build_table(section.content))
        
        # Add citations if present
        if section.citations:
            citation_text = f"[{', '.join(str(c) for c in section.citations)}]"
            elements.append(Paragraph(citation_text, self.styles['Citation']))
        
        elements.append(Spacer(1, 10))
        return elements
    
    def _build_table(self, table_data: Dict) -> List:
        """Build a table from table data."""
        elements = []
        
        headers = table_data.get('headers', [])
        rows = table_data.get('rows', [])
        caption = table_data.get('caption')
        
        if not headers or not rows:
            return elements
        
        # Build table data
        table_list = [headers] + rows
        
        # Create table
        table = Table(table_list, hAlign='LEFT')
        table.setStyle(TableStyle([
            # Header row styling
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e5e7eb')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1f2937')),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            
            # Body rows
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            
            # Grid
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(table)
        
        if caption:
            elements.append(Spacer(1, 4))
            elements.append(Paragraph(f"<i>{self._escape_html(caption)}</i>", self.styles['Citation']))
        
        elements.append(Spacer(1, 12))
        return elements
    
    def _build_conclusion(self, conclusion: str) -> List:
        """Build conclusion section."""
        elements = []
        elements.append(Paragraph("Conclusion", self.styles['SectionHeading1']))
        elements.append(Spacer(1, 12))
        
        for para in conclusion.split('\n\n'):
            if para.strip():
                elements.append(Paragraph(self._escape_html(para.strip()), self.styles['BodyJustify']))
                elements.append(Spacer(1, 6))
        
        return elements
    
    def _build_references(self, references: List[ReportReference]) -> List:
        """Build references section."""
        elements = []
        elements.append(Paragraph("References", self.styles['SectionHeading1']))
        elements.append(Spacer(1, 12))
        
        for ref in sorted(references, key=lambda r: r.ref_id):
            # Format: [1] Title. Source. URL. (Date)
            ref_parts = [f"[{ref.ref_id}]", f"<b>{self._escape_html(ref.title)}</b>"]
            
            if ref.source:
                ref_parts.append(self._escape_html(ref.source))
            
            if ref.url:
                ref_parts.append(f'<link href="{ref.url}" color="blue">{ref.url}</link>')
            
            if ref.date:
                ref_parts.append(f"({ref.date})")
            
            ref_text = ". ".join(ref_parts) + "."
            elements.append(Paragraph(ref_text, self.styles['Citation']))
            elements.append(Spacer(1, 8))
        
        return elements
    
    def _build_appendix(self, appendix: List[ReportSection]) -> List:
        """Build appendix section."""
        elements = []
        elements.append(Paragraph("Appendix", self.styles['SectionHeading1']))
        elements.append(Spacer(1, 12))
        
        for section in appendix:
            elements.extend(self._build_section(section))
        
        return elements
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters for ReportLab."""
        if not text:
            return ""
        text = str(text)
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        return text


# Global instance
pdf_generator = PDFReportGenerator()
