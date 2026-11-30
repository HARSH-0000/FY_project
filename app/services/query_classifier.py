"""
Query Classification Service for Document Relevance Detection.

Determines whether a user query requires document evidence, general knowledge,
or external research based on query content and conversation context.
"""

from typing import List, Dict, Optional
from app.core import logger
import re


class QueryClassification:
    """Result of query classification."""
    
    def __init__(
        self,
        query_type: str,  # "GENERAL", "DOCUMENT_SPECIFIC", "MIXED"
        document_relevance: bool,
        requires_document_retrieval: bool,
        requires_external_research: bool,
        confidence: float,
        reasoning: str
    ):
        self.query_type = query_type
        self.document_relevance = document_relevance
        self.requires_document_retrieval = requires_document_retrieval
        self.requires_external_research = requires_external_research
        self.confidence = confidence
        self.reasoning = reasoning
    
    def to_dict(self) -> Dict:
        return {
            "query_type": self.query_type,
            "document_relevance": self.document_relevance,
            "requires_document_retrieval": self.requires_document_retrieval,
            "requires_external_research": self.requires_external_research,
            "confidence": self.confidence,
            "reasoning": self.reasoning
        }


class QueryClassifierService:
    """
    Service for classifying queries by their information requirements.
    
    Fast pattern-based classification to avoid unnecessary LLM calls.
    """
    
    def __init__(self):
        # Explicit document reference patterns
        self.document_patterns = [
            r'\b(in\s+the\s+(?:document|pdf|file|report|upload))\b',
            r'\b(according\s+to\s+the\s+(?:document|pdf|file|report))\b',
            r'\b(this\s+(?:document|pdf|file|report))\b',
            r'\b(uploaded\s+(?:document|pdf|file))\b',
            r'\b(page\s+\d+)\b',
            r'\b(the\s+(?:chart|table|figure|graph|image)\b',
            r'\b(summarize\s+(?:this|the)\s+(?:document|pdf|file|report))\b',
            r'\b(what\s+(?:does|is)\s+(?:this|the)\s+(?:document|pdf|report))\b',
        ]
        
        # Follow-up reference patterns (requires conversation context)
        self.followup_patterns = [
            r'\b(that|this|it|these|those)\b',
            r'\b(explain\s+(?:that|this|it))\b',
            r'\b(tell\s+me\s+more)\b',
            r'\b(what\s+about)\b',
            r'\b(and\s+(?:what|how|why))\b',
        ]
        
        # General/definitional question patterns
        self.general_patterns = [
            r'^what\s+is\s+(a|an|the)\s+\w+\??$',
            r'^define\s+\w+',
            r'^explain\s+(the\s+concept\s+of|what\s+is)',
            r'^how\s+(?:does|do|can|to)\s+\w+',
            r'^(?:difference|compare)\s+between\s+\w+\s+and\s+\w+',
        ]
        
        # Compile patterns
        self.document_regex = [re.compile(p, re.IGNORECASE) for p in self.document_patterns]
        self.followup_regex = [re.compile(p, re.IGNORECASE) for p in self.followup_patterns]
        self.general_regex = [re.compile(p, re.IGNORECASE) for p in self.general_patterns]
    
    def classify(
        self,
        query: str,
        has_active_document: bool = False,
        conversation_history: Optional[List[Dict]] = None
    ) -> QueryClassification:
        """
        Classify a query to determine if it requires document evidence.
        
        Args:
            query: User's question
            has_active_document: Whether a document is uploaded in this session
            conversation_history: Recent conversation turns for context
        
        Returns:
            QueryClassification with routing decision
        """
        query_clean = query.strip().lower()
        
        # Pattern 1: Explicit document reference
        for pattern in self.document_regex:
            if pattern.search(query_clean):
                logger.info(f"Query classified as DOCUMENT_SPECIFIC: explicit document reference detected")
                return QueryClassification(
                    query_type="DOCUMENT_SPECIFIC",
                    document_relevance=True,
                    requires_document_retrieval=True,
                    requires_external_research=False,
                    confidence=0.95,
                    reasoning="Explicit document reference (e.g., 'in the PDF', 'according to document')"
                )
        
        # Pattern 2: General definitional question (even with active document)
        for pattern in self.general_regex:
            if pattern.search(query_clean):
                logger.info(f"Query classified as GENERAL: definitional pattern detected")
                return QueryClassification(
                    query_type="GENERAL",
                    document_relevance=False,
                    requires_document_retrieval=False,
                    requires_external_research=False,
                    confidence=0.90,
                    reasoning="General definitional question (e.g., 'What is X?', 'Explain Y')"
                )
        
        # Pattern 3: Follow-up reference (needs context resolution)
        has_followup_reference = any(pattern.search(query_clean) for pattern in self.followup_regex)
        
        if has_followup_reference:
            # Check if previous turn was document-related
            if conversation_history and len(conversation_history) > 0:
                last_turn = conversation_history[-1]
                last_content = last_turn.get('content', '').lower()
                
                # If last assistant response mentioned document/pages, likely a document follow-up
                if any(keyword in last_content for keyword in ['document', 'page', 'pdf', 'report', 'chart', 'table']):
                    logger.info(f"Query classified as DOCUMENT_SPECIFIC: follow-up to document discussion")
                    return QueryClassification(
                        query_type="DOCUMENT_SPECIFIC",
                        document_relevance=True,
                        requires_document_retrieval=True,
                        requires_external_research=False,
                        confidence=0.80,
                        reasoning="Follow-up reference to previous document discussion"
                    )
        
        # Pattern 4: Has active document but query doesn't reference it
        # This is the KEY FIX: Don't assume query is about document just because doc exists
        if has_active_document:
            # Check for specific keywords that suggest document intent
            document_intent_keywords = [
                'revenue', 'profit', 'loss', 'balance sheet', 'income statement',
                'cash flow', 'assets', 'liabilities', 'equity', 'debt',
                'ratio', 'margin', 'ebitda', 'earnings', 'expenses',
                'fiscal', 'quarter', 'annual', 'financial year', 'fy',
                'risk', 'audit', 'compliance', 'regulation'
            ]
            
            has_finance_keywords = any(kw in query_clean for kw in document_intent_keywords)
            
            if has_finance_keywords:
                logger.info(f"Query classified as MIXED: financial terms + active document")
                return QueryClassification(
                    query_type="MIXED",
                    document_relevance=True,
                    requires_document_retrieval=True,
                    requires_external_research=True,
                    confidence=0.70,
                    reasoning="Financial query with active document - may need both document and external data"
                )
            else:
                # General question despite active document
                logger.info(f"Query classified as GENERAL: no document indicators despite active doc")
                return QueryClassification(
                    query_type="GENERAL",
                    document_relevance=False,
                    requires_document_retrieval=False,
                    requires_external_research=False,
                    confidence=0.85,
                    reasoning="General question - no explicit document reference"
                )
        
        # Default: No document, general query or financial research
        logger.info(f"Query classified as GENERAL: default classification")
        return QueryClassification(
            query_type="GENERAL",
            document_relevance=False,
            requires_document_retrieval=False,
            requires_external_research=True,
            confidence=0.75,
            reasoning="General or financial research query"
        )
    
    def should_retrieve_document(
        self,
        query: str,
        has_active_document: bool = False,
        conversation_history: Optional[List[Dict]] = None
    ) -> bool:
        """
        Quick decision: should we retrieve document chunks for this query?
        
        Returns:
            bool: True if document retrieval is required
        """
        classification = self.classify(query, has_active_document, conversation_history)
        return classification.requires_document_retrieval


# Global query classifier service instance
query_classifier_service = QueryClassifierService()
