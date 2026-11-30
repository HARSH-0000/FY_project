"""
Report Content Generator

Generates structured report content by leveraging existing IRIUM research capabilities.
Reuses Tavily search, document analysis, and LLM services without duplication.
"""

from typing import List, Dict, Optional
import asyncio
from datetime import datetime

from app.schemas.report import (
    ReportRequest, ReportContent, ReportSection, 
    ReportReference, ReportTable
)
from app.services.search import search_service
from app.services.llm import llm_service
from app.services.document_store import document_store
from app.agents.document_analysis import document_analysis_agent
from app.core import logger
from app.core.model_config import TaskType
import json


REPORT_OUTLINE_PROMPT = """You are a professional report writer for IRIUM financial research.

Generate a detailed outline for a report on the following topic:

**Topic:** {topic}

**Target Length:** {target_pages} pages (approximately {word_count} words)

**Required Sections:** {required_sections}

**Instructions:**
1. Create a structured outline with clear section headings
2. Each section should have 2-3 key points to cover
3. Ensure logical flow from introduction to conclusion
4. Include specific subsections for better organization
5. Format for a professional financial report

Return ONLY a JSON object with this structure:
{{
    "title": "Report title",
    "subtitle": "Optional subtitle",
    "sections": [
        {{
            "heading": "Section heading",
            "level": 2,
            "key_points": ["point1", "point2", "point3"],
            "subsections": ["subsection1", "subsection2"]
        }}
    ]
}}
"""

SECTION_CONTENT_PROMPT = """You are writing a section for a professional financial research report.

**Report Topic:** {topic}

**Section Heading:** {heading}

**Key Points to Cover:**
{key_points}

**Research Context:**
{research_context}

**Instructions:**
1. Write {word_count} words for this section
2. Use professional, clear language
3. Include specific examples and data where available
4. Cite sources using [1], [2], etc. format
5. Maintain objective, analytical tone
6. Structure with clear paragraphs

Write the section content as clean paragraphs. Do NOT include the heading.
"""


class ReportContentGenerator:
    """Generates report content using existing research services."""
    
    def __init__(self):
        self.words_per_page = 400  # Rough estimate
    
    async def generate(
        self,
        request: ReportRequest,
        session_id: Optional[str] = None,
        uploaded_document_ids: Optional[List[str]] = None
    ) -> ReportContent:
        """
        Generate complete report content.
        
        Args:
            request: Report generation request
            session_id: Session ID for document retrieval
            uploaded_document_ids: IDs of uploaded documents to analyze
            
        Returns:
            Complete ReportContent ready for rendering
        """
        logger.info(f"Generating report content: {request.topic}")
        
        # Step 1: Generate outline
        outline = await self._generate_outline(request)
        
        # Step 2: Gather research if needed
        research_context = {}
        references = []
        
        if request.needs_external_research:
            research_context, references = await self._gather_research(request.topic)
        
        if request.needs_document_analysis and session_id:
            doc_context = await self._analyze_documents(request.topic, session_id, uploaded_document_ids)
            research_context['documents'] = doc_context
        
        # Step 3: Generate content for each section
        sections = []
        for section_outline in outline['sections']:
            section = await self._generate_section(
                topic=request.topic,
                section_outline=section_outline,
                research_context=research_context,
                target_words=self._calculate_section_words(request, len(outline['sections']))
            )
            sections.append(section)
        
        # Step 4: Generate executive summary if report is long enough
        executive_summary = None
        if request.target_pages and request.target_pages >= 3:
            executive_summary = await self._generate_executive_summary(request.topic, sections)
        
        # Step 5: Generate conclusion
        conclusion = await self._generate_conclusion(request.topic, sections)
        
        # Step 6: Compile report
        report = ReportContent(
            title=outline.get('title', f"Report: {request.topic}"),
            subtitle=outline.get('subtitle'),
            topic=request.topic,
            format=request.format,
            executive_summary=executive_summary,
            sections=sections,
            references=references,
            conclusion=conclusion
        )
        
        logger.info(f"Report content generated: {len(sections)} sections, {len(references)} references")
        return report
    
    async def _generate_outline(self, request: ReportRequest) -> Dict:
        """Generate report outline using LLM."""
        target_words = (request.target_pages or 4) * self.words_per_page
        
        # Format required sections
        if request.required_sections:
            sections_text = ", ".join(request.required_sections)
        else:
            sections_text = "Introduction, Main Analysis, Conclusion"
        
        prompt = REPORT_OUTLINE_PROMPT.format(
            topic=request.topic,
            target_pages=request.target_pages or 4,
            word_count=target_words,
            required_sections=sections_text
        )
        
        response = await llm_service.invoke(
            system_prompt="You are a professional report writer specializing in financial research.",
            user_message=prompt,
            task_type=TaskType.DOCUMENT_REASONING
        )
        
        # Parse JSON response
        response_text = response.strip()
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        
        try:
            outline = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse outline JSON: {e}")
            # Fallback to basic outline
            outline = {
                "title": f"Report: {request.topic}",
                "sections": [
                    {"heading": "Introduction", "level": 2, "key_points": ["Overview", "Background"]},
                    {"heading": "Analysis", "level": 2, "key_points": ["Key findings", "Details"]},
                    {"heading": "Conclusion", "level": 2, "key_points": ["Summary", "Implications"]}
                ]
            }
        
        return outline
    
    async def _gather_research(self, topic: str) -> tuple:
        """Gather research using Tavily search."""
        logger.info(f"Gathering research for: {topic}")
        
        try:
            # Use existing search service
            search_results = await search_service.search(query=topic, max_results=5)
            
            # Build research context
            research_context = {
                'search_results': []
            }
            
            references = []
            ref_id = 1
            
            for result in search_results:
                research_context['search_results'].append({
                    'title': result.get('title', ''),
                    'content': result.get('content', '')[:500],  # Limit excerpt
                    'url': result.get('url', '')
                })
                
                # Create reference
                references.append(ReportReference(
                    ref_id=ref_id,
                    title=result.get('title', 'Untitled'),
                    url=result.get('url'),
                    source=result.get('domain', 'Web'),
                    date=result.get('published_date')
                ))
                ref_id += 1
            
            logger.info(f"Gathered {len(search_results)} research sources")
            return research_context, references
            
        except Exception as e:
            logger.error(f"Research gathering failed: {e}")
            return {}, []
    
    async def _analyze_documents(
        self, 
        topic: str, 
        session_id: str,
        document_ids: Optional[List[str]]
    ) -> Dict:
        """Analyze uploaded documents for the report."""
        logger.info(f"Analyzing documents for: {topic}")
        
        try:
            # Retrieve relevant chunks from document store
            chunks = document_store.search_chunks(
                query=topic,
                session_id=session_id,
                limit=10
            )
            
            if not chunks:
                return {}
            
            # Format document context
            doc_context = {
                'chunks': [
                    {
                        'page_number': chunk[2],  # page_number from search_chunks
                        'content': chunk[3][:300]  # content, limited
                    }
                    for chunk in chunks
                ]
            }
            
            logger.info(f"Analyzed {len(chunks)} document chunks")
            return doc_context
            
        except Exception as e:
            logger.error(f"Document analysis failed: {e}")
            return {}
    
    async def _generate_section(
        self,
        topic: str,
        section_outline: Dict,
        research_context: Dict,
        target_words: int
    ) -> ReportSection:
        """Generate content for a single section."""
        heading = section_outline.get('heading', 'Section')
        key_points = section_outline.get('key_points', [])
        level = section_outline.get('level', 2)
        
        # Format research context for prompt
        context_text = ""
        if research_context.get('search_results'):
            context_text += "\n\n**Research Sources:**\n"
            for i, result in enumerate(research_context['search_results'][:3], 1):
                context_text += f"\n[{i}] {result['title']}\n{result['content']}\n"
        
        if research_context.get('documents'):
            context_text += "\n\n**Document Analysis:**\n"
            for chunk in research_context['documents']['chunks'][:2]:
                context_text += f"Page {chunk['page_number']}: {chunk['content']}\n"
        
        if not context_text:
            context_text = "Use your knowledge to provide accurate information."
        
        prompt = SECTION_CONTENT_PROMPT.format(
            topic=topic,
            heading=heading,
            key_points="\n".join(f"- {point}" for point in key_points),
            research_context=context_text,
            word_count=target_words
        )
        
        content = await llm_service.invoke(
            system_prompt="You are a professional financial report writer.",
            user_message=prompt,
            task_type=TaskType.DOCUMENT_REASONING
        )
        
        return ReportSection(
            heading=heading,
            level=level,
            content_type="paragraph",
            content=content.strip()
        )
    
    async def _generate_executive_summary(self, topic: str, sections: List[ReportSection]) -> str:
        """Generate executive summary from sections."""
        # Extract key points from sections
        section_summaries = []
        for section in sections[:5]:  # First 5 sections
            content = section.content if isinstance(section.content, str) else ""
            # Get first paragraph
            first_para = content.split('\n\n')[0] if content else ""
            section_summaries.append(f"- {section.heading}: {first_para[:200]}")
        
        prompt = f"""Write a concise executive summary (150-200 words) for a report on:

**Topic:** {topic}

**Section Overview:**
{chr(10).join(section_summaries)}

The executive summary should highlight the key findings and conclusions."""
        
        summary = await llm_service.invoke(
            system_prompt="You are a professional report writer.",
            user_message=prompt,
            task_type=TaskType.QA_STANDARD
        )
        
        return summary.strip()
    
    async def _generate_conclusion(self, topic: str, sections: List[ReportSection]) -> str:
        """Generate conclusion from sections."""
        prompt = f"""Write a conclusion (100-150 words) for a report on:

**Topic:** {topic}

**Number of sections covered:** {len(sections)}

The conclusion should summarize key insights and provide final thoughts."""
        
        conclusion = await llm_service.invoke(
            system_prompt="You are a professional report writer.",
            user_message=prompt,
            task_type=TaskType.QA_STANDARD
        )
        
        return conclusion.strip()
    
    def _calculate_section_words(self, request: ReportRequest, num_sections: int) -> int:
        """Calculate target words per section."""
        total_words = (request.target_pages or 4) * self.words_per_page
        
        # Reserve words for intro/conclusion/summary
        reserved = 400 if request.target_pages and request.target_pages >= 3 else 200
        
        available = total_words - reserved
        words_per_section = max(100, available // num_sections)
        
        return words_per_section


# Global instance
report_content_generator = ReportContentGenerator()
