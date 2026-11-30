"""
Report Generation API Routes

Endpoints for generating and downloading PDF/DOCX reports.
"""

from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
from typing import Optional
import uuid
import asyncio
from datetime import datetime, timedelta

from app.schemas.report import ReportGenerationResponse, ReportRequest as ReportRequestSchema
from app.services.report_detector import report_detector
from app.services.report_content_generator import report_content_generator
from app.services.pdf_generator import pdf_generator
from app.services.docx_generator import docx_generator
from app.services.pdf_page_counter import count_pdf_pages
from app.services.auth import decode_access_token, get_user_by_id
from app.database import get_db
from app.core import logger, settings
from pydantic import BaseModel


router = APIRouter()

# Report storage directory
REPORTS_DIR = Path("data/reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Maximum generation timeout (60 seconds)
GENERATION_TIMEOUT = 60

# File retention period (7 days)
RETENTION_DAYS = 7


class ReportGenerateRequest(BaseModel):
    """API request for report generation."""
    query: str
    session_id: Optional[str] = None
    uploaded_document_ids: Optional[list] = None


@router.post("/api/reports/generate")
async def generate_report(
    request: ReportGenerateRequest,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> ReportGenerationResponse:
    """
    Generate a PDF or DOCX report based on natural language request.
    
    Example queries:
    - "Generate a PDF report on AI in accounting"
    - "Create a 3-page Word document about inflation"
    - "Prepare a detailed report on blockchain in finance"
    """
    try:
        logger.info(f"Report generation request: {request.query[:100]}")
        
        # Check authentication
        user = None
        user_id = None
        if authorization and authorization.startswith('Bearer '):
            token = authorization.split(' ')[1]
            payload = decode_access_token(token)
            if payload:
                user_id_val = payload.get('sub')
                if user_id_val:
                    user = get_user_by_id(db, int(user_id_val))
                    user_id = int(user_id_val)
        
        # Step 1: Detect if this is actually a report request
        detection = await report_detector.detect(request.query)
        
        if not detection.is_report_request:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "NOT_A_REPORT_REQUEST",
                    "message": "This query does not appear to be a report generation request. "
                               "Use phrases like 'generate a PDF report on...' or 'create a Word document about...'",
                    "suggestion": "Try: 'Generate a PDF report on " + detection.topic + "'"
                }
            )
        
        logger.info(f"Report request detected: topic='{detection.topic}', format={detection.format}, pages={detection.target_pages}")
        
        # Generate unique report ID
        report_id = uuid.uuid4().hex
        output_filename = f"report_{report_id}.{detection.format}"
        output_path = REPORTS_DIR / output_filename
        
        # Step 2: Generate report content (with timeout)
        try:
            content = await asyncio.wait_for(
                report_content_generator.generate(
                    detection,
                    session_id=request.session_id,
                    uploaded_document_ids=request.uploaded_document_ids
                ),
                timeout=GENERATION_TIMEOUT
            )
        except asyncio.TimeoutError:
            logger.warning(f"Report generation timed out, falling back to chat response")
            # Fallback: Return error message but don't fail
            return ReportGenerationResponse(
                report_id=report_id,
                title=detection.topic,
                format=detection.format,
                filename="",
                pages=None,
                status="failed_timeout",
                download_url="",
                message="Report generation timed out. Please try a simpler query or fewer pages.",
                error="Generation timeout"
            )
        except Exception as content_error:
            logger.warning(f"Report content generation failed: {content_error}, falling back to chat response")
            # Fallback: Return with error but still respond
            return ReportGenerationResponse(
                report_id=report_id,
                title=detection.topic,
                format=detection.format,
                filename="",
                pages=None,
                status="failed_generation",
                download_url="",
                message=f"Could not generate {detection.format.upper()} document. Please try again or rephrase your request.",
                error=str(content_error)
            )
        
        # Step 3: Try to render to PDF or DOCX, with fallback
        try:
            if detection.format == "pdf":
                pdf_generator.generate(content, output_path)
                actual_pages = count_pdf_pages(output_path)
            else:  # docx
                docx_generator.generate(content, output_path)
                actual_pages = None  # Page count varies by Word renderer
            
            # Step 4: Get file size
            file_size = output_path.stat().st_size
            
            # Step 5: Return response
            response = ReportGenerationResponse(
                report_id=report_id,
                title=content.title,
                format=detection.format,
                filename=output_filename,
                pages=actual_pages,
                status="completed",
                download_url=f"/api/reports/{report_id}/download",
                message=f"Report generated successfully! {actual_pages or '?'} pages." if actual_pages else "Report generated successfully!"
            )
            
            logger.info(f"Report generated: {report_id} ({detection.format}, {actual_pages} pages, {file_size} bytes)")
            
            return response
            
        except Exception as render_error:
            logger.warning(f"PDF/DOCX rendering failed: {render_error}, returning content as text response")
            
            # Fallback: Return content as text in chat format
            content_preview = "\n".join([
                f"**{section.heading}**\n{section.content[:300]}...\n"
                for section in content.sections[:3]
            ])
            
            return ReportGenerationResponse(
                report_id=report_id,
                title=content.title,
                format=detection.format,
                filename="",
                pages=None,
                status="completed_as_chat",
                download_url="",
                message=f"Could not generate {detection.format.upper()} file. Here's your report content:\n\n**{content.title}**\n\n{content_preview}",
                error="Rendering failed - content provided as text"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Report generation failed: {e}", exc_info=True)
        # Final fallback: Return error response
        return ReportGenerationResponse(
            report_id="",
            title="Report Generation Failed",
            format="text",
            filename="",
            pages=None,
            status="failed",
            download_url="",
            message="Unable to generate report. Please try with a simpler query.",
            error=str(e)
        )


@router.get("/api/reports/{report_id}/download")
async def download_report(
    report_id: str,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Download a generated report.
    
    Returns PDF or DOCX file with appropriate MIME type.
    """
    try:
        # Validate report_id format (UUID hex)
        if not report_id or len(report_id) != 32 or not all(c in '0123456789abcdef' for c in report_id):
            raise HTTPException(status_code=400, detail="Invalid report ID format")
        
        # Find report file (check both PDF and DOCX)
        pdf_path = REPORTS_DIR / f"report_{report_id}.pdf"
        docx_path = REPORTS_DIR / f"report_{report_id}.docx"
        
        if pdf_path.exists():
            file_path = pdf_path
            media_type = "application/pdf"
            filename = f"report_{report_id}.pdf"
        elif docx_path.exists():
            file_path = docx_path
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            filename = f"report_{report_id}.docx"
        else:
            raise HTTPException(status_code=404, detail="Report not found")
        
        logger.info(f"Downloading report: {report_id}")
        
        # Return file
        return FileResponse(
            path=str(file_path),
            media_type=media_type,
            filename=filename,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Report download failed: {e}")
        raise HTTPException(status_code=500, detail="Download failed")


@router.get("/api/reports/{report_id}/status")
async def get_report_status(report_id: str):
    """
    Check report generation status.
    
    Currently all reports are generated synchronously, so this always
    returns 'completed' if the report exists or 'not_found' otherwise.
    
    This endpoint is provided for future async generation support.
    """
    try:
        # Validate report_id
        if not report_id or len(report_id) != 32 or not all(c in '0123456789abcdef' for c in report_id):
            raise HTTPException(status_code=400, detail="Invalid report ID format")
        
        # Check if report exists
        pdf_path = REPORTS_DIR / f"report_{report_id}.pdf"
        docx_path = REPORTS_DIR / f"report_{report_id}.docx"
        
        if pdf_path.exists() or docx_path.exists():
            return {
                "report_id": report_id,
                "status": "completed",
                "download_url": f"/api/reports/{report_id}/download"
            }
        else:
            return {
                "report_id": report_id,
                "status": "not_found"
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail="Status check failed")


@router.delete("/api/reports/{report_id}")
async def delete_report(
    report_id: str,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Delete a generated report.
    
    Note: Currently no ownership check. In production, should verify
    that the authenticated user owns this report.
    """
    try:
        # Validate report_id
        if not report_id or len(report_id) != 32 or not all(c in '0123456789abcdef' for c in report_id):
            raise HTTPException(status_code=400, detail="Invalid report ID format")
        
        # Delete report files
        deleted = False
        for ext in ['pdf', 'docx']:
            file_path = REPORTS_DIR / f"report_{report_id}.{ext}"
            if file_path.exists():
                file_path.unlink()
                deleted = True
                logger.info(f"Deleted report: {report_id}.{ext}")
        
        if not deleted:
            raise HTTPException(status_code=404, detail="Report not found")
        
        return {"success": True, "message": "Report deleted"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Report deletion failed: {e}")
        raise HTTPException(status_code=500, detail="Deletion failed")


def cleanup_old_reports():
    """
    Clean up reports older than RETENTION_DAYS.
    
    This should be called periodically (e.g., daily cron job or startup task).
    """
    try:
        cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
        deleted_count = 0
        
        for file_path in REPORTS_DIR.glob("report_*.pdf"):
            if datetime.fromtimestamp(file_path.stat().st_mtime) < cutoff:
                file_path.unlink()
                deleted_count += 1
        
        for file_path in REPORTS_DIR.glob("report_*.docx"):
            if datetime.fromtimestamp(file_path.stat().st_mtime) < cutoff:
                file_path.unlink()
                deleted_count += 1
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old reports")
            
    except Exception as e:
        logger.error(f"Report cleanup failed: {e}")


# Run cleanup on module import (startup)
cleanup_old_reports()
