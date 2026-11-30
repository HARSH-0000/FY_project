"""
Fact Memory Service for Multi-Turn Conversations

This service extracts, stores, and retrieves user-provided facts from conversation history.
It also performs deterministic calculations when all required inputs are available.
"""

from typing import Dict, List, Optional, Any
from app.services.llm import llm_service
from app.core import logger
from app.core.model_config import TaskType
import re
import json


class FactMemoryService:
    """Service for managing conversation facts and performing calculations."""
    
    def __init__(self):
        self.facts_store: Dict[str, Dict] = {}  # conversation_id -> facts
    
    def extract_facts_from_history(
        self, 
        conversation_history: List[Dict],
        current_query: str
    ) -> Dict[str, Any]:
        """
        Extract user-provided facts from conversation history.
        
        Args:
            conversation_history: List of {role, content} dicts
            current_query: Current user query
        
        Returns:
            Dictionary of extracted facts
        """
        if not conversation_history:
            return {}
        
        try:
            # Build context from history
            history_text = "\n".join([
                f"{turn['role'].upper()}: {turn['content'][:300]}"
                for turn in conversation_history[-6:]  # Last 6 turns
            ])
            
            # Extract facts using simple pattern matching first (fast path)
            facts = self._extract_facts_fast_path(history_text)
            
            if facts:
                logger.info(f"Fast-path extracted {len(facts)} facts from conversation")
                return facts
            
            # Fallback: Use LLM for complex extraction (slower but more accurate)
            logger.info("Using LLM for fact extraction (no fast-path matches)")
            return self._extract_facts_llm(history_text)
            
        except Exception as e:
            logger.error(f"Fact extraction failed: {e}")
            return {}
    
    def _extract_facts_fast_path(self, history_text: str) -> Dict[str, Any]:
        """
        Fast pattern-based fact extraction for common patterns.
        
        Examples:
        - "Company A profit margin is 10%" → {"company_a": {"profit_margin": 10, "unit": "percent"}}
        - "Tesla revenue was $100B" → {"tesla": {"revenue": 100, "unit": "billion_usd"}}
        """
        facts = {}
        
        # Pattern 1: "[Entity] [metric] is/was [value]%"
        # Example: "Company A profit margin is 10%"
        pattern1 = r'(\w+(?:\s+\w+)?)\s+(?:profit\s+)?margin\s+(?:is|was|=)\s+(\d+(?:\.\d+)?)\s*%'
        for match in re.finditer(pattern1, history_text, re.IGNORECASE):
            entity = match.group(1).strip().lower().replace(' ', '_')
            value = float(match.group(2))
            facts[entity] = {
                "profit_margin": {"value": value, "unit": "percent", "source": "user_provided"}
            }
            logger.info(f"Fast-path: Extracted margin for {entity}: {value}%")
        
        # Pattern 2: "[Entity] revenue [is/was] [$]X[B/M/K]"
        # Example: "Tesla revenue was $100B"
        pattern2 = r'(\w+(?:\s+\w+)?)\s+revenue\s+(?:is|was)\s+\$?(\d+(?:\.\d+)?)\s*(billion|million|b|m|bn|k)?'
        for match in re.finditer(pattern2, history_text, re.IGNORECASE):
            entity = match.group(1).strip().lower().replace(' ', '_')
            value = float(match.group(2))
            unit_str = match.group(3).lower() if match.group(3) else "unknown"
            
            # Normalize units
            if unit_str in ['b', 'bn', 'billion']:
                unit = 'billion_usd'
                value = value * 1_000_000_000
            elif unit_str in ['m', 'million']:
                unit = 'million_usd'
                value = value * 1_000_000
            elif unit_str in ['k', 'thousand']:
                unit = 'thousand_usd'
                value = value * 1_000
            else:
                unit = 'usd'
            
            if entity not in facts:
                facts[entity] = {}
            facts[entity]["revenue"] = {"value": value, "unit": unit, "source": "user_provided"}
            logger.info(f"Fast-path: Extracted revenue for {entity}: ${value:,.0f}")
        
        # Pattern 3: "[Entity] [metric] = [value]"
        # Example: "HDFC Bank ROE = 18.5"
        pattern3 = r'(\w+(?:\s+\w+)?)\s+(\w+)\s*=\s*(\d+(?:\.\d+)?)'
        for match in re.finditer(pattern3, history_text, re.IGNORECASE):
            entity = match.group(1).strip().lower().replace(' ', '_')
            metric = match.group(2).strip().lower().replace(' ', '_')
            value = float(match.group(3))
            
            if entity not in facts:
                facts[entity] = {}
            facts[entity][metric] = {"value": value, "unit": "number", "source": "user_provided"}
            logger.info(f"Fast-path: Extracted {metric} for {entity}: {value}")
        
        return facts
    
    def _extract_facts_llm(self, history_text: str) -> Dict[str, Any]:
        """
        LLM-based fact extraction for complex patterns.
        Fallback when fast-path fails.
        """
        # For now, return empty to avoid LLM overhead on every query
        # We can enable this later if fast-path is insufficient
        return {}
    
    def resolve_query_with_facts(
        self, 
        query: str, 
        facts: Dict[str, Any]
    ) -> str:
        """
        Resolve references in query using extracted facts.
        
        Args:
            query: Current user query (may have implicit references)
            facts: Extracted facts from conversation
        
        Returns:
            Resolved query with explicit references
        
        Examples:
            query="What is the difference?" 
            facts={"company_a": {"profit_margin": 10}, "company_b": {"profit_margin": 30}}
            returns="What is the difference between Company A's profit margin (10%) and Company B's profit margin (30%)?"
        """
        if not facts:
            return query
        
        q_lower = query.lower().strip()
        
        # Pattern: "what is the difference?"
        if re.search(r'what\s+(?:is|are)\s+the\s+difference', q_lower):
            entities = list(facts.keys())
            if len(entities) >= 2:
                # Find common metric
                entity1, entity2 = entities[0], entities[1]
                metrics1 = set(facts[entity1].keys())
                metrics2 = set(facts[entity2].keys())
                common_metrics = metrics1.intersection(metrics2)
                
                if common_metrics:
                    metric = list(common_metrics)[0]
                    val1 = facts[entity1][metric]["value"]
                    val2 = facts[entity2][metric]["value"]
                    unit = facts[entity1][metric].get("unit", "")
                    
                    resolved = (
                        f"What is the difference between {entity1.replace('_', ' ').title()}'s "
                        f"{metric.replace('_', ' ')} ({val1}{unit}) and "
                        f"{entity2.replace('_', ' ').title()}'s {metric.replace('_', ' ')} "
                        f"({val2}{unit})?"
                    )
                    logger.info(f"Resolved query: '{query}' -> '{resolved}'")
                    return resolved
        
        # Pattern: "which is higher?" or "which is better?"
        if re.search(r'which\s+(?:is|has)\s+(?:higher|better|greater|more|larger)', q_lower):
            entities = list(facts.keys())
            if len(entities) >= 2:
                entity1, entity2 = entities[0], entities[1]
                metrics1 = set(facts[entity1].keys())
                metrics2 = set(facts[entity2].keys())
                common_metrics = metrics1.intersection(metrics2)
                
                if common_metrics:
                    metric = list(common_metrics)[0]
                    val1 = facts[entity1][metric]["value"]
                    val2 = facts[entity2][metric]["value"]
                    
                    resolved = (
                        f"Which {metric.replace('_', ' ')} is higher: "
                        f"{entity1.replace('_', ' ').title()} ({val1}) or "
                        f"{entity2.replace('_', ' ').title()} ({val2})?"
                    )
                    logger.info(f"Resolved query: '{query}' -> '{resolved}'")
                    return resolved
        
        # Pattern: "calculate [metric]" when facts are available
        if "calculate" in q_lower or "compute" in q_lower:
            # Add context from available facts
            entities_str = ", ".join([
                f"{ent.replace('_', ' ').title()}: {json.dumps(data)}"
                for ent, data in facts.items()
            ])
            resolved = f"{query}\n\nAvailable data: {entities_str}"
            logger.info(f"Enhanced calculation query with facts")
            return resolved
        
        return query
    
    def calculate_if_possible(
        self, 
        query: str, 
        facts: Dict[str, Any]
    ) -> Optional[str]:
        """
        Perform deterministic calculations if query is computational and all inputs are available.
        
        Args:
            query: User query
            facts: Extracted facts
        
        Returns:
            Calculated answer string or None if calculation not possible
        """
        if not facts:
            return None
        
        q_lower = query.lower().strip()
        
        try:
            # Calculation: "What is the difference?" with 2 entities
            if re.search(r'what\s+(?:is|are)\s+the\s+difference', q_lower):
                entities = list(facts.keys())
                if len(entities) >= 2:
                    entity1, entity2 = entities[0], entities[1]
                    metrics1 = set(facts[entity1].keys())
                    metrics2 = set(facts[entity2].keys())
                    common_metrics = metrics1.intersection(metrics2)
                    
                    if common_metrics:
                        metric = list(common_metrics)[0]
                        val1 = facts[entity1][metric]["value"]
                        val2 = facts[entity2][metric]["value"]
                        unit = facts[entity1][metric].get("unit", "")
                        
                        difference = abs(val2 - val1)
                        
                        result = (
                            f"The difference between {entity2.replace('_', ' ').title()}'s "
                            f"{metric.replace('_', ' ')} ({val2}{unit}) and "
                            f"{entity1.replace('_', ' ').title()}'s {metric.replace('_', ' ')} "
                            f"({val1}{unit}) is **{difference} {unit if unit != 'percent' else 'percentage points'}**."
                        )
                        
                        logger.info(f"Calculated difference: {difference} {unit}")
                        return result
            
            # Comparison: "which is higher?"
            if re.search(r'which\s+(?:is|has)\s+(?:higher|better|greater|more|larger)', q_lower):
                entities = list(facts.keys())
                if len(entities) >= 2:
                    entity1, entity2 = entities[0], entities[1]
                    metrics1 = set(facts[entity1].keys())
                    metrics2 = set(facts[entity2].keys())
                    common_metrics = metrics1.intersection(metrics2)
                    
                    if common_metrics:
                        metric = list(common_metrics)[0]
                        val1 = facts[entity1][metric]["value"]
                        val2 = facts[entity2][metric]["value"]
                        unit = facts[entity1][metric].get("unit", "")
                        
                        if val1 > val2:
                            higher_entity = entity1
                            higher_val = val1
                        else:
                            higher_entity = entity2
                            higher_val = val2
                        
                        result = (
                            f"**{higher_entity.replace('_', ' ').title()}** has a higher "
                            f"{metric.replace('_', ' ')} of **{higher_val}{unit}**."
                        )
                        
                        logger.info(f"Comparison: {higher_entity} is higher ({higher_val})")
                        return result
            
            # Percentage increase calculation
            if re.search(r'(?:percentage|percent)\s+(?:increase|growth|change)', q_lower):
                entities = list(facts.keys())
                if len(entities) >= 2:
                    entity1, entity2 = entities[0], entities[1]
                    metrics1 = set(facts[entity1].keys())
                    metrics2 = set(facts[entity2].keys())
                    common_metrics = metrics1.intersection(metrics2)
                    
                    if common_metrics:
                        metric = list(common_metrics)[0]
                        val1 = facts[entity1][metric]["value"]
                        val2 = facts[entity2][metric]["value"]
                        
                        if val1 != 0:
                            pct_change = ((val2 - val1) / val1) * 100
                            result = (
                                f"The percentage increase from {entity1.replace('_', ' ').title()} "
                                f"({val1}) to {entity2.replace('_', ' ').title()} ({val2}) is "
                                f"**{pct_change:.2f}%**."
                            )
                            logger.info(f"Calculated percentage change: {pct_change:.2f}%")
                            return result
        
        except Exception as e:
            logger.error(f"Calculation failed: {e}")
            return None
        
        return None
    
    def store_facts(self, conversation_id: str, facts: Dict[str, Any]):
        """Store facts for a conversation."""
        self.facts_store[conversation_id] = facts
        logger.info(f"Stored {len(facts)} fact entities for conversation {conversation_id}")
    
    def get_facts(self, conversation_id: str) -> Dict[str, Any]:
        """Retrieve facts for a conversation."""
        return self.facts_store.get(conversation_id, {})
    
    def clear_facts(self, conversation_id: str):
        """Clear facts for a conversation."""
        if conversation_id in self.facts_store:
            del self.facts_store[conversation_id]
            logger.info(f"Cleared facts for conversation {conversation_id}")


# Global fact memory service instance
fact_memory_service = FactMemoryService()
