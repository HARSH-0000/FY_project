"""
Service for exporting chat history to JSON files.
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from app.core import logger


class ChatExportService:
    """Service for exporting and managing chat history in JSON files."""
    
    def __init__(self, export_dir: str = "data/chat_exports"):
        """
        Initialize the chat export service.
        
        Args:
            export_dir: Directory to store exported chat files
        """
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"ChatExportService initialized with export directory: {self.export_dir}")
    
    def save_chat(self, chat_id: str, query: str, response: Dict, route: str = "SIMPLE") -> str:
        """
        Save a single chat interaction to a JSON file.
        
        Args:
            chat_id: Unique chat ID
            query: User query
            response: Research response with answer, evidence, sources
            route: Route used (SIMPLE, VERIFICATION, COMPLEX)
            
        Returns:
            Path to the saved file
        """
        try:
            timestamp = datetime.now()
            
            # Create chat record
            chat_record = {
                "chat_id": chat_id,
                "timestamp": timestamp.isoformat(),
                "query": query,
                "route": route,
                "response": {
                    "answer": response.get("answer"),
                    "evidence": response.get("evidence", []),
                    "sources": response.get("sources", []),
                    "trace_id": response.get("trace_id"),
                    "duration_ms": response.get("duration_ms")
                }
            }
            
            # Save to file: YYYYMMDD_HHMMSS_{chat_id}.json
            filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}_{chat_id}.json"
            filepath = self.export_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(chat_record, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Chat saved to file: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Failed to save chat to file: {e}")
            raise
    
    def append_to_history(self, chat_id: str, query: str, response: Dict, route: str = "SIMPLE"):
        """
        Append chat to the master history file (all chats in one file).
        
        Args:
            chat_id: Unique chat ID
            query: User query
            response: Research response
            route: Route used
        """
        try:
            history_file = self.export_dir / "chat_history_master.json"
            
            # Create new chat entry
            chat_entry = {
                "chat_id": chat_id,
                "timestamp": datetime.now().isoformat(),
                "query": query,
                "route": route,
                "answer_preview": self._get_answer_preview(response.get("answer")),
                "evidence_count": len(response.get("evidence", [])),
                "sources_count": len(response.get("sources", [])),
                "trace_id": response.get("trace_id"),
                "duration_ms": response.get("duration_ms")
            }
            
            # Load existing history
            if history_file.exists():
                with open(history_file, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            else:
                history = {
                    "project": "Irium MVP",
                    "created_at": datetime.now().isoformat(),
                    "total_chats": 0,
                    "chats": []
                }
            
            # Append new chat
            history["chats"].insert(0, chat_entry)  # Add to beginning
            history["total_chats"] = len(history["chats"])
            history["last_updated"] = datetime.now().isoformat()
            
            # Save updated history
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Chat appended to master history (total: {history['total_chats']})")
            
        except Exception as e:
            logger.error(f"Failed to append to history file: {e}")
    
    def get_all_chat_ids(self) -> List[str]:
        """
        Get all chat IDs from exported files.
        
        Returns:
            List of chat IDs
        """
        chat_ids = []
        for file in self.export_dir.glob("*.json"):
            if file.name != "chat_history_master.json":
                # Extract chat_id from filename: YYYYMMDD_HHMMSS_{chat_id}.json
                parts = file.stem.split('_', 2)
                if len(parts) == 3:
                    chat_ids.append(parts[2])
        return chat_ids
    
    def load_chat(self, chat_id: str) -> Optional[Dict]:
        """
        Load a specific chat by ID from files.
        
        Args:
            chat_id: Chat ID to load
            
        Returns:
            Chat record or None if not found
        """
        # Find file matching this chat_id
        for file in self.export_dir.glob(f"*_{chat_id}.json"):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load chat {chat_id}: {e}")
        return None
    
    def get_history_summary(self) -> Dict:
        """
        Get summary of chat history from master file.
        
        Returns:
            History summary with chat count, date range, routes
        """
        history_file = self.export_dir / "chat_history_master.json"
        
        if not history_file.exists():
            logger.warning(f"History file not found at {history_file}")
            return {
                "total_chats": 0,
                "chats": [],
                "message": "No chat history available yet"
            }
        
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"Loaded history summary with {data.get('total_chats', 0)} chats")
                return data
        except Exception as e:
            logger.error(f"Failed to load history summary from {history_file}: {e}")
            return {"total_chats": 0, "chats": [], "error": str(e)}
    
    def export_all_to_single_file(self, output_file: str = "chat_history_complete.json"):
        """
        Export all individual chat files into a single comprehensive file.
        
        Args:
            output_file: Output filename
            
        Returns:
            Path to the exported file
        """
        try:
            all_chats = []
            
            # Load all individual chat files
            for file in sorted(self.export_dir.glob("*.json")):
                if file.name in ["chat_history_master.json", output_file]:
                    continue
                
                try:
                    with open(file, 'r', encoding='utf-8') as f:
                        chat_data = json.load(f)
                        all_chats.append(chat_data)
                except Exception as e:
                    logger.warning(f"Skipping malformed file {file}: {e}")
            
            # Create comprehensive export
            export_data = {
                "project": "Irium MVP - Complete Chat History",
                "exported_at": datetime.now().isoformat(),
                "total_chats": len(all_chats),
                "chats": all_chats
            }
            
            # Save to file
            output_path = self.export_dir / output_file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Exported {len(all_chats)} chats to {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Failed to export all chats: {e}")
            raise
    
    def _get_answer_preview(self, answer: any, max_length: int = 200) -> str:
        """
        Get a preview of the answer for history display.
        
        Args:
            answer: Answer object or string
            max_length: Maximum preview length
            
        Returns:
            Preview string
        """
        try:
            if isinstance(answer, dict) and "sections" in answer:
                # Extract text from first section
                sections = answer.get("sections", [])
                if sections and len(sections) > 0:
                    first_section = sections[0]
                    content = first_section.get("content", "")
                    if content:
                        preview = content[:max_length]
                        return preview + "..." if len(content) > max_length else preview
            elif isinstance(answer, str):
                return answer[:max_length] + "..." if len(answer) > max_length else answer
            
            return "No preview available"
            
        except Exception:
            return "Preview error"


# Global chat export service instance
chat_export_service = ChatExportService()
