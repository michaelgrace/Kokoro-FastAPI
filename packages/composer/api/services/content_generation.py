"""
Content generation service using RAGFlow + extracted frameworks.

Combines knowledge base queries with storytelling frameworks to generate
new video scripts using GPT-4.
"""

import logging
import json
from typing import List, Dict, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import select, desc
import uuid
from datetime import datetime

from ..models import (
    KnowledgeBase, Framework, GeneratedScript, 
    TranscriptChunk, Video, KBVideo
)
from ..config import settings
from ..utils.ragflow import get_ragflow_client

logger = logging.getLogger(__name__)


# Content generation prompts
SCRIPT_GENERATION_PROMPT = """You are an expert content creator specializing in educational and inspirational video scripts.

Your task: Create an engaging video script that synthesizes information from the provided knowledge base while applying specific storytelling frameworks.

**Knowledge Base Context:**
{ragflow_context}

**Available Frameworks to Apply:**
{frameworks_list}

**Generation Parameters:**
- Topic: {topic}
- Target Length: {target_length} words
- Tone: {tone}
- Framework Focus: {framework_names}

**Instructions:**
1. Synthesize information from the knowledge base context
2. Apply the specified storytelling frameworks naturally
3. Create an engaging narrative that flows smoothly
4. Include specific examples and insights from the source material
5. Maintain the specified tone and target length
6. Structure with clear sections (hook, body, conclusion)

Return a JSON object with:
{{{{
  "title": "Compelling video title",
  "hook": "Opening 30-60 seconds that grabs attention (apply hook framework if provided)",
  "main_content": "Main body of the script with key points and examples",
  "conclusion": "Closing that reinforces key messages",
  "frameworks_used": ["list", "of", "framework", "names"],
  "estimated_duration_seconds": 180,
  "key_points": ["bullet", "point", "summary"]
}}}}

Generate the script now:"""


class ContentGenerator:
    """
    Generates new content by combining RAGFlow knowledge retrieval
    with extracted storytelling frameworks.
    
    Features:
    - RAGFlow semantic search for relevant content
    - Framework-guided script generation
    - Cost tracking and token usage
    - Quality scoring and metadata
    """
    
    def __init__(self, db: Session, openai_api_key: Optional[str] = None):
        self.db = db
        self.api_key = openai_api_key or settings.openai_api_key
        
        if not self.api_key:
            logger.warning("OpenAI API key not configured - content generation disabled")
            self.enabled = False
        else:
            self.enabled = True
            # Initialize OpenAI client
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
                logger.info("OpenAI client initialized for content generation")
            except ImportError:
                logger.error("openai package not installed - run: pip install openai")
                self.enabled = False
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                self.enabled = False
    
    def generate_script(
        self,
        kb_id: str,
        topic: str,
        target_length: int = 500,
        tone: str = "inspirational",
        framework_ids: Optional[List[str]] = None,
        model: str = "gpt-4o-mini"
    ) -> Dict[str, Any]:
        """
        Generate a new video script using knowledge base + frameworks.
        
        Args:
            kb_id: Knowledge Base ID
            topic: Topic/theme for the script
            target_length: Target word count
            tone: Desired tone (inspirational, educational, conversational, etc.)
            framework_ids: Optional specific framework IDs to apply
            model: OpenAI model to use (default: gpt-4o-mini)
        
        Returns:
            Dict with generation results, script content, and metadata
        """
        if not self.enabled:
            raise Exception("Content generation not available - OpenAI API key not configured")
        
        try:
            # Verify KB exists
            kb = self.db.get(KnowledgeBase, kb_id)
            if not kb:
                raise ValueError(f"Knowledge Base '{kb_id}' not found")
            
            logger.info(f"Generating script for KB {kb_id}, topic: {topic}")
            
            # Step 1: Query RAGFlow for relevant context
            ragflow_context = self._query_ragflow(kb_id, topic)
            
            # Step 2: Load frameworks
            frameworks = self._load_frameworks(kb_id, framework_ids)
            
            # Step 3: Build generation prompt
            prompt = self._build_generation_prompt(
                ragflow_context=ragflow_context,
                frameworks=frameworks,
                topic=topic,
                target_length=target_length,
                tone=tone
            )
            
            # Step 4: Call GPT-4 to generate script
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert video script writer specializing in educational and inspirational content."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.8,  # Higher creativity for content generation
                max_tokens=2000,
                response_format={"type": "json_object"}
            )
            
            # Parse response
            content = response.choices[0].message.content
            logger.debug(f"GPT response content (first 300 chars): {content[:300]}")
            script_data = json.loads(content)
            
            # Step 5: Store generated script in database
            script_id = str(uuid.uuid4())
            
            # Calculate word count
            full_script = f"{script_data.get('hook', '')} {script_data.get('main_content', '')} {script_data.get('conclusion', '')}"
            word_count = len(full_script.split())
            
            generated_script = GeneratedScript(
                id=script_id,
                kb_id=kb_id,
                title=script_data.get('title', 'Untitled Script'),
                content=json.dumps(script_data),  # Store full structured content
                topic=topic,
                frameworks_used=json.dumps(framework_ids or []),
                word_count=word_count,
                estimated_duration_sec=script_data.get('estimated_duration_seconds', None),
                tokens_used=response.usage.total_tokens,
                actual_cost_usd=self._calculate_cost(response.usage, model),
                created_at=datetime.utcnow()
            )
            
            self.db.add(generated_script)
            self.db.commit()
            
            # Track token usage and cost
            tokens_used = response.usage.total_tokens
            cost_usd = self._calculate_cost(response.usage, model)
            
            logger.info(f"Script generated successfully: {script_id}")
            
            return {
                'script_id': script_id,
                'status': 'success',
                'script_data': script_data,
                'metadata': {
                    'model': model,
                    'tokens_used': tokens_used,
                    'cost_usd': round(cost_usd, 6),
                    'frameworks_applied': len(frameworks),
                    'ragflow_chunks_used': len(ragflow_context) if isinstance(ragflow_context, list) else 1
                }
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse GPT response as JSON: {e}")
            logger.error(f"Raw GPT response content: {content[:1000]}")
            return {
                'status': 'error',
                'error': f'Invalid JSON response: {str(e)}'
            }
        except Exception as e:
            import traceback
            logger.error(f"Content generation failed: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _query_ragflow(self, kb_id: str, topic: str) -> str:
        """
        Query RAGFlow for relevant content from the knowledge base.
        
        Returns concatenated context string from top chunks.
        """
        # Get KB's RAGFlow dataset ID
        kb = self.db.get(KnowledgeBase, kb_id)
        if not kb or not kb.ragflow_dataset_id:
            logger.warning(f"KB {kb_id} has no RAGFlow dataset, using direct DB query")
            return self._fallback_query_db(kb_id, topic)
        
        try:
            # Query RAGFlow using the utils module
            ragflow_client = get_ragflow_client()
            if not ragflow_client:
                logger.warning("RAGFlow client not available, using fallback")
                return self._fallback_query_db(kb_id, topic)
            
            # Query RAGFlow for relevant chunks
            logger.info(f"Querying RAGFlow dataset {kb.ragflow_dataset_id} for topic: {topic}")
            
            result = ragflow_client.retrieve_chunks(
                dataset_ids=[kb.ragflow_dataset_id],
                question=topic,
                top_k=10  # Get top 10 most relevant chunks
            )
            
            if not result or result.get("total", 0) == 0:
                logger.warning(
                    f"No chunks retrieved from RAGFlow for topic '{topic}', using fallback"
                )
                return self._fallback_query_db(kb_id, topic)
            
            # Format chunks for context
            chunks = result.get("chunks", [])
            context_parts = []
            
            for i, chunk in enumerate(chunks, 1):
                doc_name = chunk.get("document_keyword", "unknown")
                content = chunk.get("content", "")
                similarity = chunk.get("similarity", 0)
                
                context_parts.append(f"[Source {i}: {doc_name} (relevance: {similarity:.2f})]")
                context_parts.append(content)
                context_parts.append("")  # Blank line between chunks
            
            context_text = "\n".join(context_parts)
            logger.info(f"✅ Built context from {len(chunks)} RAGFlow chunks")
            
            return context_text
            
        except Exception as e:
            logger.error(f"RAGFlow query failed: {e}, falling back to DB")
            return self._fallback_query_db(kb_id, topic)
    
    def _fallback_query_db(self, kb_id: str, topic: str) -> str:
        """
        Fallback: Query chunks directly from database.
        
        Simple keyword matching in chunk text.
        """
        # Get all videos in KB
        kb_videos = self.db.execute(
            select(KBVideo).where(KBVideo.kb_id == kb_id)
        ).scalars().all()
        
        video_ids = [kbv.video_id for kbv in kb_videos]
        
        # Get chunks from those videos (limit to recent/relevant ones)
        chunks = self.db.execute(
            select(TranscriptChunk)
            .where(TranscriptChunk.video_id.in_(video_ids))
            .order_by(desc(TranscriptChunk.created_at))
            .limit(10)
        ).scalars().all()
        
        # Concatenate chunk texts
        context_parts = []
        for chunk in chunks:
            context_parts.append(f"[Chunk from video {chunk.video_id}]")
            context_parts.append(chunk.text)
            context_parts.append("")
        
        return "\n".join(context_parts)
    
    def _load_frameworks(
        self, 
        kb_id: str, 
        framework_ids: Optional[List[str]] = None
    ) -> List[Framework]:
        """
        Load frameworks to apply to generation.
        
        If specific IDs provided, load those. Otherwise load all from KB.
        """
        if framework_ids:
            frameworks = self.db.execute(
                select(Framework).where(
                    Framework.kb_id == kb_id,
                    Framework.id.in_(framework_ids)
                )
            ).scalars().all()
        else:
            # Load all frameworks from KB (limit to top 3 by usage)
            frameworks = self.db.execute(
                select(Framework)
                .where(Framework.kb_id == kb_id)
                .order_by(desc(Framework.usage_count))
                .limit(3)
            ).scalars().all()
        
        return frameworks
    
    def _build_generation_prompt(
        self,
        ragflow_context: str,
        frameworks: List[Framework],
        topic: str,
        target_length: int,
        tone: str
    ) -> str:
        """Build the full prompt for GPT-4."""
        # Format frameworks list
        frameworks_list = []
        framework_names = []
        
        for fw in frameworks:
            framework_names.append(fw.name)
            fw_desc = f"**{fw.name}** ({fw.category})\n"
            fw_desc += f"Description: {fw.description}\n"
            if fw.pattern:
                pattern_data = json.loads(fw.pattern) if isinstance(fw.pattern, str) else fw.pattern
                fw_desc += f"Pattern: {pattern_data.get('formula', 'N/A')}\n"
            frameworks_list.append(fw_desc)
        
        frameworks_text = "\n\n".join(frameworks_list) if frameworks_list else "No specific frameworks - use best practices"
        framework_names_text = ", ".join(framework_names) if framework_names else "General storytelling"
        
        return SCRIPT_GENERATION_PROMPT.format(
            ragflow_context=ragflow_context[:3000],  # Limit context length
            frameworks_list=frameworks_text,
            topic=topic,
            target_length=target_length,
            tone=tone,
            framework_names=framework_names_text
        )
    
    def _calculate_cost(self, usage, model: str) -> float:
        """Calculate generation cost based on token usage and model."""
        # GPT-4o-mini pricing: $0.150 / 1M input tokens, $0.600 / 1M output tokens
        if "gpt-4o-mini" in model:
            input_cost = usage.prompt_tokens * 0.150 / 1_000_000
            output_cost = usage.completion_tokens * 0.600 / 1_000_000
        elif "gpt-4" in model:
            # GPT-4 pricing: $2.50 / 1M input, $10.00 / 1M output
            input_cost = usage.prompt_tokens * 2.50 / 1_000_000
            output_cost = usage.completion_tokens * 10.00 / 1_000_000
        else:
            # Default to GPT-3.5-turbo pricing
            input_cost = usage.prompt_tokens * 0.50 / 1_000_000
            output_cost = usage.completion_tokens * 1.50 / 1_000_000
        
        return input_cost + output_cost
    
    def get_script(self, script_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a generated script by ID."""
        script = self.db.get(GeneratedScript, script_id)
        if not script:
            return None
        
        # Parse content JSON
        content_data = json.loads(script.content) if isinstance(script.content, str) else script.content
        
        return {
            'id': script.id,
            'kb_id': script.kb_id,
            'title': script.title,
            'content': content_data,
            'topic': script.topic,
            'word_count': script.word_count,
            'estimated_duration_sec': script.estimated_duration_sec,
            'frameworks_used': json.loads(script.frameworks_used) if script.frameworks_used else [],
            'tokens_used': script.tokens_used,
            'cost_usd': script.actual_cost_usd,
            'created_at': script.created_at.isoformat() if script.created_at else None
        }
