"""
Report Intent Detector

Detects when a user query is requesting a downloadable report (PDF/DOCX)
versus a normal chat response.

Uses deterministic patterns for speed, with LLM fallback for ambiguous cases.
"""

import re
from typing import Optional, List
from app.schemas.report import ReportRequest
from app.services.llm import llm_service
from app.core import logger
from app.core.model_config import TaskType
import json


REPORT_DETECTOR_SYSTEM_PROMPT = """You are a query classifier for IRIUM financial research assistant.

Your task: Determine if the user is requesting a DOWNLOADABLE REPORT (PDF/DOCX) or asking a NORMAL CHAT QUESTION.

**REPORT REQUEST indicators:**
- Explicit words: "generate", "create", "prepare", "make", "produce", "write" + "report", "document", "pdf", "docx", "word"
- Requests for multi-page documents
- Requests for structured reports with sections
- Example: "Generate a PDF report on AI in accounting"
- Example: "Create a 3-page Word document about inflation"
- Example: "Prepare a detailed report on blockchain in finance"

**NORMAL CHAT indicators:**
- Informational questions: "What is...", "How does...", "Explain..."
- Direct answers needed: "Tell me about...", "Describe..."
- No mention of document generation
- Example: "What is EBITDA?"
- Example: "Explain artificial intelligence in accounting"

**CRITICAL RULES:**
1. Only classify as report if explicit generation language is used
2. "Explain X" or "What is X" → NORMAL CHAT (not a report)
3. "Generate report on X" → REPORT REQUEST
4. Default to NORMAL CHAT when ambiguous

Return ONLY a JSON object:
{
    "is_report_request": boolean,
    "topic": "extracted topic",
    "format": "pdf" | "docx",
    "target_pages": number or null,
    "required_sections": ["section1", "section2"],
    "needs_external_research": boolean,
    "confidence": 0.0 to 1.0
}
"""


class ReportDetector:
    """Detects report generation requests from user queries."""
    
    def __init__(self):
        # Report generation keywords
        self.generation_verbs = {
            'generate', 'create', 'make', 'produce', 'prepare', 'write', 
            'build', 'compile', 'develop', 'draft'
        }
        
        self.document_types = {
            'report', 'document', 'pdf', 'docx', 'word document', 'paper',
            'analysis', 'summary report', 'research paper'
        }
        
        # Section keywords
        self.common_sections = {
            'introduction', 'intro', 'background', 'overview',
            'analysis', 'methodology', 'methods', 'approach',
            'results', 'findings', 'discussion',
            'conclusion', 'summary', 'recommendations',
            'references', 'bibliography', 'citations',
            'executive summary', 'abstract',
            'use cases', 'applications', 'examples',
            'benefits', 'advantages', 'pros',
            'limitations', 'challenges', 'cons', 'disadvantages',
            'future work', 'outlook', 'trends'
        }
    
    async def detect(self, query: str) -> ReportRequest:
        """
        Detect if query is a report generation request.
        
        Args:
            query: User's query string
            
        Returns:
            ReportRequest with detection results
        """
        # Try fast-path deterministic detection first
        fast_result = self._fast_path_detect(query)
        if fast_result and fast_result.confidence >= 0.9:
            logger.info(f"Report detection (fast-path): {fast_result.is_report_request}")
            return fast_result
        
        # Fallback to LLM classification for ambiguous cases
        logger.info(f"Report detection: Using LLM for ambiguous query")
        return await self._llm_detect(query)
    
    def _fast_path_detect(self, query: str) -> Optional[ReportRequest]:
        """
        Fast deterministic detection using pattern matching.
        
        Returns ReportRequest if confident, None if ambiguous.
        """
        q_lower = query.lower()
        
        # Check for generation verbs + document types
        has_generation_verb = any(verb in q_lower for verb in self.generation_verbs)
        has_document_type = any(doc_type in q_lower for doc_type in self.document_types)
        
        # Strong positive: generation verb + document type
        if has_generation_verb and has_document_type:
            return self._extract_report_details(query, is_report=True, confidence=0.95)
        
        # Strong negative: pure informational questions
        if self._is_pure_informational_query(q_lower):
            return ReportRequest(
                is_report_request=False,
                topic=query,
                format="pdf",
                confidence=0.95
            )
        
        # Check for explicit format mentions without generation verb
        # "PDF on AI" is ambiguous - could mean "give me info" or "generate report"
        if ('pdf' in q_lower or 'docx' in q_lower or 'word document' in q_lower):
            # Only if combined with length indicators
            if re.search(r'\d+[\s-]*(page|pg)', q_lower):
                return self._extract_report_details(query, is_report=True, confidence=0.85)
        
        # Ambiguous - defer to LLM
        return None
    
    def _is_pure_informational_query(self, q_lower: str) -> bool:
        """Check if query is clearly an informational question."""
        informational_patterns = [
            r'^what is\b',
            r'^what are\b',
            r'^how does\b',
            r'^how do\b',
            r'^explain\b',
            r'^describe\b',
            r'^tell me about\b',
            r'^can you (explain|describe|tell)\b',
            r'^define\b',
            r'^meaning of\b'
        ]
        
        for pattern in informational_patterns:
            if re.search(pattern, q_lower):
                # But not if it also has generation language
                if not any(verb in q_lower for verb in self.generation_verbs):
                    return True
        
        return False
    
    def _extract_report_details(
        self, 
        query: str, 
        is_report: bool,
        confidence: float = 1.0
    ) -> ReportRequest:
        """Extract report details from query using pattern matching."""
        q_lower = query.lower()
        
        # Extract format
        format_type = "pdf"  # default
        if 'docx' in q_lower or 'word' in q_lower:
            format_type = "docx"
        
        # Extract target pages
        target_pages = None
        page_patterns = [
            r'(\d+)[\s-]*(page|pg)',
            r'(one|two|three|four|five|six|seven|eight|nine|ten)[\s-]*(page|pg)',
        ]
        
        for pattern in page_patterns:
            match = re.search(pattern, q_lower)
            if match:
                page_str = match.group(1)
                # Convert word numbers to digits
                word_to_num = {
                    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
                    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10
                }
                target_pages = word_to_num.get(page_str, None)
                if target_pages is None:
                    try:
                        target_pages = int(page_str)
                    except ValueError:
                        pass
                break
        
        # Extract topic (remove generation verbs and document types)
        topic = query
        for verb in self.generation_verbs:
            topic = re.sub(rf'\b{verb}\b', '', topic, flags=re.IGNORECASE)
        for doc_type in self.document_types:
            topic = re.sub(rf'\b{doc_type}\b', '', topic, flags=re.IGNORECASE)
        topic = re.sub(r'\s+', ' ', topic).strip()
        topic = re.sub(r'^(a|an|the)\s+', '', topic, flags=re.IGNORECASE)
        topic = re.sub(r'\s+on$', '', topic)
        
        if not topic or len(topic) < 3:
            topic = query  # fallback to original
        
        # Extract required sections
        required_sections = []
        for section in self.common_sections:
            if section in q_lower:
                required_sections.append(section)
        
        # Check if external research needed
        needs_research = not bool(re.search(r'\b(uploaded|attached|provided|this|these)\s+(document|file|pdf)', q_lower))
        
        # Check if document analysis needed
        needs_document_analysis = bool(re.search(r'\b(uploaded|attached|provided|analyze|analyse|this|these)\s+(document|file|pdf)', q_lower))
        
        return ReportRequest(
            is_report_request=is_report,
            topic=topic.strip(),
            format=format_type,
            target_pages=target_pages,
            required_sections=required_sections,
            needs_external_research=needs_research,
            needs_document_analysis=needs_document_analysis,
            confidence=confidence
        )
    
    async def _llm_detect(self, query: str) -> ReportRequest:
        """Use LLM to classify ambiguous queries."""
        try:
            response = await llm_service.invoke(
                system_prompt=REPORT_DETECTOR_SYSTEM_PROMPT,
                user_message=f"Classify this query:\n\n{query}",
                task_type=TaskType.ROUTING
            )
            
            # Parse JSON response
            response_text = response.strip()
            
            # Handle markdown code blocks
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            
            # Parse JSON
            parsed = json.loads(response_text)
            
            # Create ReportRequest from LLM response
            return ReportRequest(
                is_report_request=parsed.get("is_report_request", False),
                topic=parsed.get("topic", query),
                format=parsed.get("format") or "pdf",
                target_pages=parsed.get("target_pages"),
                required_sections=parsed.get("required_sections", []),
                needs_external_research=parsed.get("needs_external_research", True),
                needs_document_analysis=False,  # LLM doesn't know about uploaded docs
                confidence=parsed.get("confidence", 0.7)
            )
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM report detection response: {e}")
            # Default to not a report request
            return ReportRequest(
                is_report_request=False,
                topic=query,
                format="pdf",
                confidence=0.5
            )
        except Exception as e:
            logger.error(f"Report detection failed: {e}")
            # Default to not a report request
            return ReportRequest(
                is_report_request=False,
                topic=query,
                format="pdf",
                confidence=0.5
            )


# Global instance
report_detector = ReportDetector()
