"""
Report Generation Schemas

Data models for report request detection, content structure, and generation.
"""

from pydantic import BaseModel, Field, validator
from typing import Literal, Optional, List, Dict, Union, Any
from datetime import datetime


class ReportRequest(BaseModel):
    """Detected report generation request."""
    
    is_report_request: bool
    topic: str = Field(..., min_length=1, max_length=500)
    format: Literal["pdf", "docx"] = "pdf"
    target_pages: Optional[int] = Field(None, ge=1, le=20)
    required_sections: List[str] = Field(default_factory=list)
    needs_external_research: bool = True
    needs_document_analysis: bool = False
    audience: Optional[str] = None
    citation_style: Literal["inline", "endnotes", "footnotes"] = "inline"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    
    @validator('target_pages')
    def validate_target_pages(cls, v):
        if v is not None and (v < 1 or v > 20):
            raise ValueError("Target pages must be between 1 and 20")
        return v


class ReportSection(BaseModel):
    """A section in the report."""
    
    heading: str
    level: int = Field(default=2, ge=1, le=4)  # H1, H2, H3, H4
    content_type: Literal["paragraph", "list", "numbered_list", "table"] = "paragraph"
    content: Union[str, List[str], Dict[str, Any]]
    citations: List[int] = Field(default_factory=list)  # Reference IDs
    
    @validator('level')
    def validate_level(cls, v):
        if v < 1 or v > 4:
            raise ValueError("Section level must be between 1 and 4")
        return v


class ReportTable(BaseModel):
    """Table structure for reports."""
    
    headers: List[str]
    rows: List[List[str]]
    caption: Optional[str] = None
    
    @validator('rows')
    def validate_rows(cls, v, values):
        if 'headers' in values and v:
            header_count = len(values['headers'])
            for i, row in enumerate(v):
                if len(row) != header_count:
                    raise ValueError(f"Row {i} has {len(row)} cells, expected {header_count}")
        return v


class ReportReference(BaseModel):
    """Citation/reference in the report."""
    
    ref_id: int
    title: str
    url: Optional[str] = None
    date: Optional[str] = None
    source: str  # Website name, document name, etc.
    access_date: Optional[str] = None


class ReportContent(BaseModel):
    """Complete report content structure."""
    
    title: str = Field(..., min_length=1, max_length=200)
    subtitle: Optional[str] = Field(None, max_length=300)
    author: str = "IRIUM AI Research Assistant"
    date: str = Field(default_factory=lambda: datetime.utcnow().strftime("%B %d, %Y"))
    
    executive_summary: Optional[str] = None
    sections: List[ReportSection] = Field(..., min_items=1)
    references: List[ReportReference] = Field(default_factory=list)
    conclusion: Optional[str] = None
    appendix: Optional[List[ReportSection]] = None
    
    # Metadata
    topic: str
    format: Literal["pdf", "docx"]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ReportMetadata(BaseModel):
    """Metadata for generated report storage."""
    
    report_id: str
    user_id: Optional[int] = None
    session_id: Optional[str] = None
    title: str
    topic: str
    format: Literal["pdf", "docx"]
    filename: str
    file_size_bytes: int
    actual_pages: Optional[int] = None
    target_pages: Optional[int] = None
    status: Literal["pending", "completed", "failed"] = "pending"
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    download_url: str


class ReportGenerationResponse(BaseModel):
    """API response for report generation."""
    
    type: Literal["report"] = "report"
    report_id: str
    title: str
    format: Literal["pdf", "docx", "text"] = "pdf"
    filename: str
    pages: Optional[int] = None
    status: Literal["pending", "completed", "completed_as_chat", "failed", "failed_timeout", "failed_generation"] = "pending"
    download_url: str
    message: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
