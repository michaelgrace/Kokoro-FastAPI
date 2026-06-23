"""
Chunk deduplication service implementing 3-tier strategy.

Tier 1: Hash-based exact match (fast, 100% accuracy)
Tier 2: Semantic similarity using embeddings (90%+ similarity threshold)
Tier 3: Quality-based selection (keep best version per duplicate group)
"""

import logging
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, func

from ..models import TranscriptChunk, Video

logger = logging.getLogger(__name__)


class DeduplicationService:
    """
    Handles chunk deduplication with 3-tier strategy.
    
    Usage:
        dedup = DeduplicationService(db)
        stats = dedup.deduplicate_chunks(kb_id='some-kb-id', tier=1)
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def deduplicate_tier1_hash(
        self,
        kb_id: Optional[str] = None,
        video_id: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Tier 1: Hash-based exact deduplication.
        
        Algorithm:
        1. Group chunks by chunk_hash
        2. For each group with > 1 chunk:
           - Select the earliest chunk as canonical
           - Mark others as duplicates (duplicate_of = canonical_id)
        3. Return stats
        
        Args:
            kb_id: Optional KB filter (deduplicate within KB only)
            video_id: Optional video filter (deduplicate within video only)
        
        Returns:
            Dict with deduplication statistics
        """
        logger.info(f"Starting Tier 1 deduplication (kb_id={kb_id}, video_id={video_id})")
        
        # Build query based on filters
        query = select(TranscriptChunk).where(TranscriptChunk.duplicate_of == None)
        
        if kb_id:
            # Join through kb_videos to filter by KB
            from ..models import KBVideo
            query = (
                query
                .join(KBVideo, TranscriptChunk.video_id == KBVideo.video_id)
                .where(KBVideo.kb_id == kb_id)
            )
        elif video_id:
            query = query.where(TranscriptChunk.video_id == video_id)
        
        # Get all non-duplicate chunks
        chunks = self.db.execute(query).scalars().all()
        
        if not chunks:
            logger.warning("No chunks found for deduplication")
            return {
                'total_chunks': 0,
                'duplicate_groups': 0,
                'duplicates_found': 0,
                'deduplication_rate': 0.0
            }
        
        # Group by hash
        hash_groups: Dict[str, List[TranscriptChunk]] = defaultdict(list)
        for chunk in chunks:
            hash_groups[chunk.chunk_hash].append(chunk)
        
        # Find duplicate groups (more than 1 chunk per hash)
        duplicate_groups = {
            hash_val: chunk_list 
            for hash_val, chunk_list in hash_groups.items() 
            if len(chunk_list) > 1
        }
        
        duplicates_marked = 0
        
        # Process each duplicate group
        for hash_val, chunk_list in duplicate_groups.items():
            # Sort by created_at (earliest first)
            sorted_chunks = sorted(chunk_list, key=lambda c: c.created_at)
            
            # First chunk is canonical
            canonical = sorted_chunks[0]
            
            # Mark rest as duplicates
            for duplicate in sorted_chunks[1:]:
                duplicate.duplicate_of = canonical.id
                duplicates_marked += 1
                logger.debug(
                    f"Marked chunk {duplicate.id} as duplicate of {canonical.id} "
                    f"(hash: {hash_val[:12]}...)"
                )
        
        # Commit changes
        self.db.commit()
        
        total_chunks = len(chunks)
        dedup_rate = (duplicates_marked / total_chunks * 100) if total_chunks > 0 else 0.0
        
        stats = {
            'total_chunks': total_chunks,
            'duplicate_groups': len(duplicate_groups),
            'duplicates_found': duplicates_marked,
            'deduplication_rate': round(dedup_rate, 2)
        }
        
        logger.info(
            f"Tier 1 complete: {duplicates_marked} duplicates found in "
            f"{len(duplicate_groups)} groups ({dedup_rate:.1f}% dedup rate)"
        )
        
        return stats
    
    def deduplicate_tier2_semantic(
        self,
        kb_id: Optional[str] = None,
        similarity_threshold: float = 0.90
    ) -> Dict[str, int]:
        """
        Tier 2: Semantic similarity deduplication using embeddings.
        
        Algorithm:
        1. Generate embeddings for all chunks (if not exists)
        2. Compute pairwise cosine similarity
        3. Find pairs with similarity >= threshold
        4. Mark duplicates (keeping earlier chunk as canonical)
        
        Note: Requires sentence-transformers library and embedding model.
        This is computationally expensive - should be run async/background.
        
        Args:
            kb_id: Optional KB filter
            similarity_threshold: Cosine similarity threshold (0.0-1.0)
        
        Returns:
            Dict with deduplication statistics
        """
        logger.info(f"Starting Tier 2 semantic deduplication (threshold={similarity_threshold})")
        
        # TODO: Implement embedding-based similarity
        # This requires:
        # 1. Adding embedding field to TranscriptChunk model
        # 2. Installing sentence-transformers
        # 3. Generating embeddings for all chunks
        # 4. Computing pairwise similarities
        # 5. Clustering similar chunks
        
        logger.warning("Tier 2 semantic deduplication not yet implemented")
        
        return {
            'total_chunks': 0,
            'similar_pairs': 0,
            'duplicates_found': 0,
            'deduplication_rate': 0.0,
            'status': 'not_implemented'
        }
    
    def deduplicate_tier3_quality(
        self,
        kb_id: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Tier 3: Quality-based selection for duplicate groups.
        
        Algorithm:
        1. For each duplicate group (chunks with same duplicate_of):
           - Compute quality score for each chunk
           - Select highest quality chunk as new canonical
           - Update duplicate_of pointers if canonical changed
        
        Quality factors:
        - Confidence score (from Whisper)
        - Source quality (had_punctuation, format_priority)
        - Word count (prefer longer chunks)
        
        Args:
            kb_id: Optional KB filter
        
        Returns:
            Dict with quality selection statistics
        """
        logger.info("Starting Tier 3 quality-based selection")
        
        # Get all canonical chunks (chunks that other chunks point to)
        canonical_ids_query = (
            select(TranscriptChunk.duplicate_of)
            .where(TranscriptChunk.duplicate_of != None)
            .distinct()
        )
        canonical_ids = self.db.execute(canonical_ids_query).scalars().all()
        
        if not canonical_ids:
            logger.info("No duplicate groups found for quality selection")
            return {
                'duplicate_groups': 0,
                'canonical_changed': 0,
                'status': 'no_duplicates'
            }
        
        canonical_changed = 0
        
        for canonical_id in canonical_ids:
            # Get canonical chunk
            canonical = self.db.get(TranscriptChunk, canonical_id)
            if not canonical:
                continue
            
            # Get all duplicates in this group
            duplicates_query = select(TranscriptChunk).where(
                TranscriptChunk.duplicate_of == canonical_id
            )
            duplicates = self.db.execute(duplicates_query).scalars().all()
            
            # Include canonical in comparison
            all_chunks = [canonical] + list(duplicates)
            
            # Compute quality scores
            scored_chunks = [
                (chunk, self._compute_quality_score(chunk))
                for chunk in all_chunks
            ]
            
            # Find highest quality chunk
            best_chunk, best_score = max(scored_chunks, key=lambda x: x[1])
            
            # If canonical changed, update pointers
            if best_chunk.id != canonical_id:
                logger.info(
                    f"Canonical changed for group {canonical_id[:8]}... "
                    f"(new: {best_chunk.id[:8]}..., score: {best_score:.2f})"
                )
                
                # Update all duplicates to point to new canonical
                for dup in duplicates:
                    dup.duplicate_of = best_chunk.id
                
                # Old canonical now points to new canonical
                canonical.duplicate_of = best_chunk.id
                
                # New canonical should not point to anything
                best_chunk.duplicate_of = None
                
                canonical_changed += 1
        
        self.db.commit()
        
        stats = {
            'duplicate_groups': len(canonical_ids),
            'canonical_changed': canonical_changed,
            'status': 'complete'
        }
        
        logger.info(
            f"Tier 3 complete: {canonical_changed} canonical chunks changed "
            f"out of {len(canonical_ids)} groups"
        )
        
        return stats
    
    def _compute_quality_score(self, chunk: TranscriptChunk) -> float:
        """
        Compute quality score for a chunk.
        
        Factors (weighted):
        - Confidence: 0-1 (weight: 0.4)
        - Word count: normalized (weight: 0.3)
        - Source video quality: 0-1 (weight: 0.3)
        
        Returns:
            Quality score 0.0-1.0
        """
        score = 0.0
        
        # Factor 1: Confidence (if available)
        if chunk.confidence is not None:
            score += chunk.confidence * 0.4
        else:
            score += 0.5 * 0.4  # Neutral if missing
        
        # Factor 2: Word count (normalize to 0-1, assume 200 is ideal)
        word_count_score = min(chunk.word_count / 200.0, 1.0)
        score += word_count_score * 0.3
        
        # Factor 3: Source video quality
        video = self.db.get(Video, chunk.video_id)
        if video:
            video_quality = 0.0
            
            # Had punctuation = higher quality
            if video.had_punctuation:
                video_quality += 0.5
            
            # Higher format priority = higher quality
            if video.format_priority:
                video_quality += min(video.format_priority / 20.0, 0.5)
            
            score += video_quality * 0.3
        else:
            score += 0.5 * 0.3  # Neutral if video not found
        
        return min(score, 1.0)  # Cap at 1.0
    
    def get_deduplication_stats(
        self,
        kb_id: Optional[str] = None,
        video_id: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Get current deduplication statistics.
        
        Args:
            kb_id: Optional KB filter
            video_id: Optional video filter
        
        Returns:
            Dict with current deduplication stats
        """
        # Build base query
        query = select(TranscriptChunk)
        
        if kb_id:
            from ..models import KBVideo
            query = (
                query
                .join(KBVideo, TranscriptChunk.video_id == KBVideo.video_id)
                .where(KBVideo.kb_id == kb_id)
            )
        elif video_id:
            query = query.where(TranscriptChunk.video_id == video_id)
        
        # Get total chunks
        total_chunks = self.db.scalar(
            select(func.count()).select_from(query.subquery())
        ) or 0
        
        # Get duplicate count
        duplicates_query = query.where(TranscriptChunk.duplicate_of != None)
        total_duplicates = self.db.scalar(
            select(func.count()).select_from(duplicates_query.subquery())
        ) or 0
        
        # Get unique chunks (no duplicate_of set)
        unique_chunks = total_chunks - total_duplicates
        
        # Get duplicate groups (count of distinct duplicate_of values)
        groups_query = (
            select(func.count(func.distinct(TranscriptChunk.duplicate_of)))
            .select_from(query.subquery())
            .where(TranscriptChunk.duplicate_of != None)
        )
        duplicate_groups = self.db.scalar(groups_query) or 0
        
        dedup_rate = (total_duplicates / total_chunks * 100) if total_chunks > 0 else 0.0
        
        return {
            'total_chunks': total_chunks,
            'unique_chunks': unique_chunks,
            'duplicate_chunks': total_duplicates,
            'duplicate_groups': duplicate_groups,
            'deduplication_rate': round(dedup_rate, 2),
            'kb_id': kb_id,
            'video_id': video_id
        }
