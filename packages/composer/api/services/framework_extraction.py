"""
Framework extraction service using GPT-4 for storytelling pattern analysis.

Analyzes video transcripts to extract reusable storytelling frameworks:
- Hooks: Attention-grabbing opening techniques
- Structures: Narrative flow patterns
- Techniques: Specific methods (callbacks, contrast, metaphors)
- Styles: Tonal and presentational approaches
"""

import logging
import json
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid

from ..models import Framework, Video, TranscriptChunk, KBVideo
from ..config import settings

logger = logging.getLogger(__name__)


# Framework extraction prompts
FRAMEWORK_EXTRACTION_PROMPT = """You are an expert content strategist analyzing YouTube video transcripts to extract reusable storytelling frameworks.

Analyze this transcript and identify concrete, actionable storytelling patterns that could be reused in other content.

Focus on these categories:
1. **Hooks** - Opening techniques that grab attention
2. **Structures** - Narrative flow and organization patterns
3. **Techniques** - Specific methods like callbacks, contrast, metaphors, questions
4. **Styles** - Tonal approaches, pacing, presentation methods

For each framework you identify:
- Give it a clear, descriptive name (e.g., "Mystery Gap Hook", "Before/After Structure")
- Classify into one category: hook, structure, technique, or style
- Provide a brief description (1-2 sentences)
- Extract the specific pattern/formula as JSON (what makes it reusable)
- Include 1-2 examples from the transcript showing the pattern in action

Return ONLY a valid JSON array of frameworks. Each framework should have:
{{
  "name": "Framework Name",
  "category": "hook|structure|technique|style",
  "description": "Brief description of what this framework does",
  "pattern": {{
    "formula": "The reusable pattern/formula",
    "key_elements": ["element1", "element2"],
    "when_to_use": "Context for using this framework"
  }},
  "examples": [
    "Direct quote or paraphrase from transcript showing pattern"
  ]
}}

Transcript to analyze:
\"\"\"
{transcript}
\"\"\"

Return a JSON array of frameworks (minimum 2, maximum 8):"""


class FrameworkExtractor:
    """
    Extracts storytelling frameworks from video transcripts using GPT-4.
    
    Features:
    - Pattern recognition across multiple categories
    - JSON-structured framework data
    - Example extraction from source content
    - Deduplication with existing frameworks
    """
    
    def __init__(self, db: Session, openai_api_key: Optional[str] = None):
        self.db = db
        self.api_key = openai_api_key or settings.openai_api_key
        
        if not self.api_key:
            logger.warning("OpenAI API key not configured - framework extraction disabled")
            self.enabled = False
        else:
            self.enabled = True
            # Initialize OpenAI client
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
                logger.info("OpenAI client initialized for framework extraction")
            except ImportError:
                logger.error("openai package not installed - run: pip install openai")
                self.enabled = False
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                self.enabled = False
    
    def extract_frameworks_from_video(
        self,
        video_id: str,
        kb_id: str,
        model: str = "gpt-4o-mini"  # Cheaper model for extraction
    ) -> Dict[str, any]:
        """
        Extract frameworks from a single video's transcript.
        
        Args:
            video_id: Video ID to analyze
            kb_id: Knowledge Base ID to associate frameworks with
            model: OpenAI model to use (default: gpt-4o-mini for cost efficiency)
        
        Returns:
            Dict with extraction statistics
        """
        if not self.enabled:
            return {
                'video_id': video_id,
                'status': 'disabled',
                'frameworks_extracted': 0,
                'error': 'OpenAI API not configured'
            }
        
        # Get video
        video = self.db.get(Video, video_id)
        if not video:
            return {
                'video_id': video_id,
                'status': 'error',
                'error': 'Video not found'
            }
        
        # Get transcript text
        transcript = self._get_full_transcript(video_id)
        if not transcript:
            return {
                'video_id': video_id,
                'status': 'error',
                'error': 'No transcript available'
            }
        
        # Truncate if too long (GPT-4o-mini context limit ~128k tokens, use ~16k tokens for safety)
        max_chars = 60000  # ~15k tokens
        if len(transcript) > max_chars:
            logger.warning(f"Transcript too long ({len(transcript)} chars), truncating to {max_chars}")
            transcript = transcript[:max_chars] + "\n\n[... transcript truncated for analysis ...]"
        
        try:
            # Call GPT-4 for framework extraction
            logger.info(f"Extracting frameworks from {video_id} using {model}")
            
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert content strategist specializing in storytelling framework extraction."
                    },
                    {
                        "role": "user",
                        "content": FRAMEWORK_EXTRACTION_PROMPT.format(transcript=transcript)
                    }
                ],
                temperature=0.7,
                max_tokens=2000,
                response_format={"type": "json_object"}  # Force JSON output
            )
            
            # Parse response
            content = response.choices[0].message.content
            logger.debug(f"GPT response content (first 500 chars): {content[:500]}")
            frameworks_data = json.loads(content)
            
            # Handle both array and object with "frameworks" key
            if isinstance(frameworks_data, dict) and "frameworks" in frameworks_data:
                frameworks_list = frameworks_data["frameworks"]
            elif isinstance(frameworks_data, list):
                frameworks_list = frameworks_data
            else:
                logger.error(f"Unexpected response format: {type(frameworks_data)}")
                frameworks_list = []
            
            # Store frameworks in database
            stored_count = 0
            skipped_count = 0
            
            for fw_data in frameworks_list:
                # Check if similar framework exists (by name + KB)
                existing = self.db.execute(
                    select(Framework).where(
                        Framework.kb_id == kb_id,
                        Framework.name == fw_data.get('name')
                    )
                ).scalar_one_or_none()
                
                if existing:
                    # Update usage count
                    existing.usage_count += 1
                    existing.example_video_ids = self._add_video_to_examples(
                        existing.example_video_ids,
                        video_id
                    )
                    skipped_count += 1
                    logger.debug(f"Framework '{fw_data['name']}' already exists, incremented usage")
                else:
                    # Create new framework
                    framework = Framework(
                        id=str(uuid.uuid4()),
                        kb_id=kb_id,
                        name=fw_data.get('name', 'Unnamed Framework'),
                        category=fw_data.get('category', 'technique'),
                        description=fw_data.get('description'),
                        pattern=json.dumps(fw_data.get('pattern', {})),
                        examples=json.dumps(fw_data.get('examples', [])),
                        example_video_ids=json.dumps([video_id]),
                        usage_count=1
                    )
                    self.db.add(framework)
                    stored_count += 1
                    logger.info(f"Stored new framework: {framework.name} ({framework.category})")
            
            self.db.commit()
            
            # Track tokens and cost
            tokens_used = response.usage.total_tokens
            # GPT-4o-mini pricing: $0.150 / 1M input tokens, $0.600 / 1M output tokens
            input_cost = response.usage.prompt_tokens * 0.150 / 1_000_000
            output_cost = response.usage.completion_tokens * 0.600 / 1_000_000
            total_cost = input_cost + output_cost
            
            return {
                'video_id': video_id,
                'status': 'success',
                'frameworks_extracted': len(frameworks_list),
                'frameworks_stored': stored_count,
                'frameworks_skipped': skipped_count,
                'model': model,
                'tokens_used': tokens_used,
                'cost_usd': round(total_cost, 6)
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse GPT response as JSON: {e}")
            logger.error(f"Raw GPT response content: {content[:1000]}")
            return {
                'video_id': video_id,
                'status': 'error',
                'error': f'Invalid JSON response: {str(e)}'
            }
        except Exception as e:
            import traceback
            logger.error(f"Framework extraction failed for {video_id}: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {
                'video_id': video_id,
                'status': 'error',
                'error': str(e)
            }
    
    def extract_frameworks_from_kb(
        self,
        kb_id: str,
        max_videos: Optional[int] = None
    ) -> Dict[str, any]:
        """
        Extract frameworks from all videos in a Knowledge Base.
        
        Args:
            kb_id: Knowledge Base ID
            max_videos: Optional limit on videos to process (for testing)
        
        Returns:
            Dict with batch extraction statistics
        """
        # Get all videos in KB
        query = (
            select(KBVideo)
            .where(KBVideo.kb_id == kb_id)
            .where(KBVideo.frameworks_extracted == False)
        )
        
        if max_videos:
            query = query.limit(max_videos)
        
        kb_videos = self.db.execute(query).scalars().all()
        
        if not kb_videos:
            return {
                'kb_id': kb_id,
                'status': 'complete',
                'message': 'All videos already processed',
                'videos_processed': 0
            }
        
        stats = {
            'kb_id': kb_id,
            'videos_processed': 0,
            'videos_failed': 0,
            'total_frameworks': 0,
            'total_cost_usd': 0.0,
            'total_tokens': 0,
            'results': []
        }
        
        for kb_video in kb_videos:
            result = self.extract_frameworks_from_video(
                video_id=kb_video.video_id,
                kb_id=kb_id
            )
            
            if result['status'] == 'success':
                stats['videos_processed'] += 1
                stats['total_frameworks'] += result['frameworks_stored']
                stats['total_cost_usd'] += result.get('cost_usd', 0)
                stats['total_tokens'] += result.get('tokens_used', 0)
                
                # Mark as processed
                kb_video.frameworks_extracted = True
            else:
                stats['videos_failed'] += 1
            
            stats['results'].append(result)
        
        self.db.commit()
        
        stats['total_cost_usd'] = round(stats['total_cost_usd'], 6)
        
        return stats
    
    def _get_full_transcript(self, video_id: str) -> Optional[str]:
        """
        Get full transcript for a video (prefers chunks if available, falls back to raw transcript).
        
        Args:
            video_id: Video ID
        
        Returns:
            Full transcript text or None
        """
        # Try to get from chunks first (better structured)
        chunks = self.db.execute(
            select(TranscriptChunk)
            .where(TranscriptChunk.video_id == video_id)
            .where(TranscriptChunk.duplicate_of == None)  # Only unique chunks
            .order_by(TranscriptChunk.start_time)
        ).scalars().all()
        
        if chunks:
            return "\n\n".join(chunk.text for chunk in chunks)
        
        # Fallback to raw transcript
        video = self.db.get(Video, video_id)
        if video and video.transcript_text_clean:
            return video.transcript_text_clean
        elif video and video.transcript_text_enriched:
            return video.transcript_text_enriched
        
        return None
    
    def _add_video_to_examples(self, example_video_ids_json: Optional[str], video_id: str) -> str:
        """
        Add a video ID to the examples list (JSON array).
        
        Args:
            example_video_ids_json: Existing JSON array string
            video_id: Video ID to add
        
        Returns:
            Updated JSON array string
        """
        try:
            if example_video_ids_json:
                video_ids = json.loads(example_video_ids_json)
            else:
                video_ids = []
            
            if video_id not in video_ids:
                video_ids.append(video_id)
            
            return json.dumps(video_ids)
        except:
            return json.dumps([video_id])
