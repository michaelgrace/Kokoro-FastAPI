"""
Transcript chunking service with timestamp extraction for Composer.

Implements intelligent chunking with:
- Timestamp extraction from Whisper JSON
- Hash-based exact deduplication (Tier 1)
- Configurable chunk sizes
- Word-level timestamp support
"""

import hashlib
import json
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class TranscriptChunk:
    """A chunk of transcript with timestamp information"""
    text: str
    start_time: float  # seconds
    end_time: float    # seconds
    word_count: int
    chunk_hash: str
    confidence: Optional[float] = None
    
    @property
    def duration(self) -> float:
        """Chunk duration in seconds"""
        return self.end_time - self.start_time


class TranscriptChunker:
    """
    Intelligent transcript chunking with timestamp preservation.
    
    Features:
    - Extracts word-level timestamps from Whisper JSON
    - Creates semantic chunks (respects sentence boundaries)
    - Computes SHA256 hashes for deduplication
    - Preserves timestamp metadata for attribution
    """
    
    def __init__(
        self,
        target_chunk_size: int = 200,  # words per chunk
        min_chunk_size: int = 50,      # minimum words
        max_chunk_size: int = 400,     # maximum words
        overlap_size: int = 20         # overlap between chunks
    ):
        self.target_chunk_size = target_chunk_size
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        self.overlap_size = overlap_size
    
    def extract_words_from_whisper_json(self, json_path: str) -> List[Dict]:
        """
        Extract word-level timestamps from Whisper JSON output.
        
        Whisper JSON format:
        {
            "segments": [
                {
                    "start": 0.0,
                    "end": 5.2,
                    "text": "Hello world",
                    "words": [
                        {"word": "Hello", "start": 0.0, "end": 0.5},
                        {"word": "world", "start": 0.6, "end": 1.0}
                    ]
                }
            ]
        }
        
        Returns:
            List of word dicts with {word, start, end}
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            words = []
            segments = data.get('segments', [])
            
            for segment in segments:
                # Check if word-level timestamps exist
                if 'words' in segment and segment['words']:
                    words.extend(segment['words'])
                else:
                    # Fallback: split segment text and estimate timestamps
                    segment_words = segment['text'].strip().split()
                    segment_start = segment['start']
                    segment_end = segment['end']
                    segment_duration = segment_end - segment_start
                    
                    # Estimate word timestamps
                    word_duration = segment_duration / len(segment_words) if segment_words else 0
                    
                    for idx, word in enumerate(segment_words):
                        word_start = segment_start + (idx * word_duration)
                        word_end = word_start + word_duration
                        words.append({
                            'word': word,
                            'start': word_start,
                            'end': word_end
                        })
            
            logger.info(f"Extracted {len(words)} words from {json_path}")
            return words
            
        except FileNotFoundError:
            logger.error(f"Whisper JSON not found: {json_path}")
            return []
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {json_path}: {e}")
            return []
        except Exception as e:
            logger.error(f"Error extracting words from {json_path}: {e}")
            return []
    
    def extract_words_from_srt(self, srt_path: str) -> List[Dict]:
        """
        Extract words and timestamps from SRT file (fallback method).
        
        SRT format:
        1
        00:00:00,000 --> 00:00:05,200
        Hello world this is a test
        
        Returns:
            List of word dicts with estimated timestamps
        """
        try:
            with open(srt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            words = []
            blocks = content.strip().split('\n\n')
            
            for block in blocks:
                lines = block.split('\n')
                if len(lines) < 3:
                    continue
                
                # Parse timestamp line (e.g., "00:00:00,000 --> 00:00:05,200")
                timestamp_line = lines[1]
                try:
                    start_str, end_str = timestamp_line.split(' --> ')
                    start_time = self._srt_time_to_seconds(start_str)
                    end_time = self._srt_time_to_seconds(end_str)
                except:
                    continue
                
                # Get text from remaining lines
                text = ' '.join(lines[2:]).strip()
                subtitle_words = text.split()
                
                # Estimate word timestamps
                duration = end_time - start_time
                word_duration = duration / len(subtitle_words) if subtitle_words else 0
                
                for idx, word in enumerate(subtitle_words):
                    word_start = start_time + (idx * word_duration)
                    word_end = word_start + word_duration
                    words.append({
                        'word': word,
                        'start': word_start,
                        'end': word_end
                    })
            
            logger.info(f"Extracted {len(words)} words from SRT: {srt_path}")
            return words
            
        except Exception as e:
            logger.error(f"Error extracting words from SRT {srt_path}: {e}")
            return []
    
    def _srt_time_to_seconds(self, time_str: str) -> float:
        """Convert SRT timestamp (00:00:05,200) to seconds (5.2)"""
        try:
            hours, minutes, seconds_ms = time_str.split(':')
            seconds, milliseconds = seconds_ms.replace(',', '.').split('.')
            
            total_seconds = (
                int(hours) * 3600 +
                int(minutes) * 60 +
                int(seconds) +
                int(milliseconds) / 1000
            )
            return total_seconds
        except:
            return 0.0
    
    def create_chunks(self, words: List[Dict]) -> List[TranscriptChunk]:
        """
        Create chunks from word list with overlap.
        
        Algorithm:
        1. Group words into target_chunk_size chunks
        2. Respect sentence boundaries when possible
        3. Add overlap_size words at chunk boundaries
        4. Compute hash for each chunk (deduplication)
        """
        if not words:
            return []
        
        chunks = []
        current_chunk_words = []
        current_chunk_start = None
        
        for idx, word_data in enumerate(words):
            word_text = word_data['word']
            word_start = word_data['start']
            word_end = word_data['end']
            
            # Start new chunk
            if not current_chunk_words:
                current_chunk_start = word_start
            
            current_chunk_words.append((word_text, word_start, word_end))
            
            # Check if we should finalize this chunk
            should_finalize = False
            
            # Reached max size
            if len(current_chunk_words) >= self.max_chunk_size:
                should_finalize = True
            
            # Reached target size and at sentence boundary
            elif len(current_chunk_words) >= self.target_chunk_size:
                # Check if word ends with sentence punctuation
                if word_text.rstrip().endswith(('.', '!', '?', '。', '！', '？')):
                    should_finalize = True
            
            # Last word
            elif idx == len(words) - 1:
                should_finalize = True
            
            if should_finalize and len(current_chunk_words) >= self.min_chunk_size:
                # Create chunk
                chunk = self._finalize_chunk(current_chunk_words, current_chunk_start)
                chunks.append(chunk)
                
                # Start next chunk with overlap
                overlap_start_idx = max(0, len(current_chunk_words) - self.overlap_size)
                current_chunk_words = current_chunk_words[overlap_start_idx:]
                
                # Update start time for next chunk
                if current_chunk_words:
                    current_chunk_start = current_chunk_words[0][1]  # start time of first word
                else:
                    current_chunk_start = None
        
        # Handle remaining words
        if current_chunk_words and len(current_chunk_words) >= self.min_chunk_size:
            chunk = self._finalize_chunk(current_chunk_words, current_chunk_start)
            chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} chunks from {len(words)} words")
        return chunks
    
    def _finalize_chunk(
        self,
        word_tuples: List[Tuple[str, float, float]],
        chunk_start: float
    ) -> TranscriptChunk:
        """Convert list of (word, start, end) tuples into a TranscriptChunk"""
        text = ' '.join(word for word, _, _ in word_tuples)
        word_count = len(word_tuples)
        
        # Get timestamp range
        start_time = chunk_start
        end_time = word_tuples[-1][2]  # end time of last word
        
        # Compute hash for deduplication
        chunk_hash = self._compute_hash(text)
        
        return TranscriptChunk(
            text=text,
            start_time=start_time,
            end_time=end_time,
            word_count=word_count,
            chunk_hash=chunk_hash,
            confidence=None
        )
    
    def _compute_hash(self, text: str) -> str:
        """
        Compute SHA256 hash of normalized text for deduplication.
        
        Normalization:
        - Lowercase
        - Remove extra whitespace
        - Strip leading/trailing whitespace
        """
        normalized = ' '.join(text.lower().strip().split())
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    
    def extract_words_from_plain_text(self, file_path: str) -> List[Dict[str, any]]:
        """
        Extract words from plain text file without timestamps.
        
        Creates synthetic timestamps by estimating speaking rate (150 words/minute).
        
        Args:
            file_path: Path to plain text file
        
        Returns:
            List of dicts with 'word', 'start', 'end' keys (estimated timestamps)
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            # Split into words
            words_list = text.split()
            
            # Estimate timestamps (assume 150 words per minute = 2.5 words/second)
            words_per_second = 2.5
            seconds_per_word = 1.0 / words_per_second
            
            word_dicts = []
            for idx, word in enumerate(words_list):
                start_time = idx * seconds_per_word
                end_time = (idx + 1) * seconds_per_word
                word_dicts.append({
                    'word': word,
                    'start': start_time,
                    'end': end_time
                })
            
            logger.info(f"Extracted {len(word_dicts)} words from plain text (estimated timestamps)")
            return word_dicts
            
        except Exception as e:
            logger.error(f"Failed to extract words from plain text {file_path}: {e}")
            return []
    
    def chunk_from_file(self, file_path: str) -> List[TranscriptChunk]:
        """
        Main entry point: chunk transcript from file.
        
        Supports:
        - Whisper JSON (word-level timestamps)
        - SRT/VTT files (estimated timestamps)
        - Plain text files (synthetic timestamps based on word count)
        
        Args:
            file_path: Path to transcript file (.json, .srt, .vtt, or .txt)
        
        Returns:
            List of TranscriptChunk objects
        """
        file_path_obj = Path(file_path)
        
        if not file_path_obj.exists():
            logger.error(f"File not found: {file_path}")
            return []
        
        # Determine file type and extract words
        if file_path_obj.suffix.lower() == '.json':
            words = self.extract_words_from_whisper_json(file_path)
        elif file_path_obj.suffix.lower() in ['.srt', '.vtt']:
            words = self.extract_words_from_srt(file_path)
        elif file_path_obj.suffix.lower() == '.txt':
            words = self.extract_words_from_plain_text(file_path)
        else:
            logger.error(f"Unsupported file format: {file_path_obj.suffix}")
            return []
        
        if not words:
            logger.warning(f"No words extracted from {file_path}")
            return []
        
        # Create chunks
        chunks = self.create_chunks(words)
        
        return chunks


class DeduplicationCache:
    """
    In-memory cache for Tier 1 exact deduplication.
    
    Tracks seen chunk hashes to prevent duplicate storage.
    """
    
    def __init__(self):
        self.seen_hashes: set = set()
        self.hash_to_metadata: dict = {}
    
    def is_duplicate(self, chunk_hash: str) -> bool:
        """Check if chunk hash has been seen before"""
        return chunk_hash in self.seen_hashes
    
    def add(self, chunk_hash: str, metadata: Dict):
        """Add chunk hash to cache"""
        self.seen_hashes.add(chunk_hash)
        self.hash_to_metadata[chunk_hash] = metadata
    
    def load_from_database(self, db_session):
        """
        Load existing chunk hashes from database.
        
        Args:
            db_session: SQLAlchemy session
        """
        from ..models import TranscriptChunk as DBChunk
        from sqlalchemy import select
        
        # Get all existing chunk hashes
        result = db_session.execute(
            select(DBChunk.chunk_hash, DBChunk.video_id)
        ).all()
        
        for chunk_hash, video_id in result:
            self.add(chunk_hash, {'video_id': video_id})
        
        logger.info(f"✅ Loaded {len(self.seen_hashes)} existing chunk hashes from database")
    
    def get_stats(self) -> Dict:
        """Get deduplication statistics"""
        return {
            'total_unique_chunks': len(self.seen_hashes),
            'cache_size_mb': len(str(self.seen_hashes)) / (1024 * 1024)
        }


# Singleton deduplication cache
_dedup_cache = None


def get_dedup_cache() -> DeduplicationCache:
    """Get or create global deduplication cache"""
    global _dedup_cache
    if _dedup_cache is None:
        _dedup_cache = DeduplicationCache()
    return _dedup_cache
