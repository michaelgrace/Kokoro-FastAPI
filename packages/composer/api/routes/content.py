"""Content generation API routes."""
from __future__ import annotations
import json
import uuid
import logging
import re
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import ContentItem, ContentIdeas, KnowledgeBase
from pydantic import BaseModel, Field
from typing import Optional
from ..auth.supabase import AuthenticatedUser, get_composer_auth_mode, get_optional_current_user
from ..services.llm_service import get_llm_service
from ..services.llm_client import get_llm_client
from ..services.prompt_builder import get_prompt_builder
from ..utils.ragflow import get_ragflow_client
from ..utils.admin_config import resolve_admin_config_path

logger = logging.getLogger(__name__)



# Note: get_optional_current_user enforces auth only when COMPOSER_AUTH_MODE != off.
router = APIRouter(prefix="/api", tags=["content"], dependencies=[Depends(get_optional_current_user)])


def _should_scope_to_user(user: Optional[AuthenticatedUser]) -> bool:
    return bool(user) and not user.is_admin


# ============================================================================
# VOICE STYLE (TTS-Ready Output) HELPERS
# ============================================================================

from pathlib import Path

def get_voice_style_config() -> dict:
    """Load voice style configuration for TTS-ready output.
    
    Returns config with contractions, phrase preferences, formatting rules.
    """
    config_path = resolve_admin_config_path("voice_style.json")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Could not load voice_style.json: {e}")
        return {}


def get_voice_style_system_prompt() -> str:
    """Get the system prompt injection for TTS-ready output."""
    config = get_voice_style_config()
    if not config:
        # Fallback if config not loaded
        return """VOICE STYLE GUIDE:
Write like you're talking to a smart friend. Clear, direct, no fluff.
Use natural contractions where they fit. Simple vocabulary. Short sentences.
No markdown (this will be spoken). Test: Would I actually say this out loud?"""
    
    # New simple format: system_prompt is a direct string
    return config.get("system_prompt", "")


def apply_voice_style_post_processing(content: str) -> str:
    """Post-process LLM output to ensure TTS-readiness.
    
    IMPORTANT: This is a LIGHT touch post-processor. The heavy lifting is done
    by the system prompt guidance. We only:
    1. Strip markdown formatting (**, ##, bullets, etc.)
    2. Clean up whitespace
    
    We do NOT mechanically replace contractions - that creates awkward phrases
    like "you've to" or "where you're". The LLM should handle natural contractions
    based on the system prompt guidance.
    
    Args:
        content: Raw LLM output 
        
    Returns:
        TTS-ready content with markdown stripped
    """
    config = get_voice_style_config()
    if not config:
        return content
    
    result = content
    
    # NOTE: We intentionally do NOT do mechanical contraction replacement.
    # The system prompt guides the LLM to use natural contractions.
    # Mechanical replacement creates awkward phrases.
    
    # Strip markdown formatting only
    if config.get("strip_markdown", True):
        # Remove bold/italic markers
        result = result.replace("**", "")
        result = result.replace("__", "")
        result = result.replace("~~", "")
        result = result.replace("`", "")
        
        # Remove code blocks
        result = re.sub(r'```[\s\S]*?```', '', result)
        
        # Convert headers to plain text (just remove the # marks)
        result = re.sub(r'^#{1,6}\s*', '', result, flags=re.MULTILINE)
        
        # Convert bullet points to plain sentences
        result = re.sub(r'^[-*]\s+', '', result, flags=re.MULTILINE)
        result = re.sub(r'^\d+\.\s+', '', result, flags=re.MULTILINE)
        
        # Remove blockquotes
        result = re.sub(r'^>\s+', '', result, flags=re.MULTILINE)
        
        # Remove horizontal rules
        result = re.sub(r'^[-_]{3,}$', '', result, flags=re.MULTILINE)
        
        # Clean up extra whitespace from removals
        result = re.sub(r'\n{3,}', '\n\n', result)
    
    return result.strip()


# ============================================================================
# SHARED HELPER FUNCTIONS (DRY - Don't Repeat Yourself)
# ============================================================================

def get_ragflow_dataset_id(
    kb_id: str,
    db: Session,
    user: Optional[AuthenticatedUser] = None,
) -> tuple[str | None, str | None]:
    """Look up RAGFlow dataset ID from database KB ID.
    
    This is the SINGLE SOURCE OF TRUTH for KB ID → RAGFlow dataset ID conversion.
    Used by: Refiner KB context, KB Chat, Content Generation.
    
    Args:
        kb_id: Database KB ID (from frontend dropdown)
        db: Database session
        
    Returns:
        tuple[ragflow_dataset_id, kb_name] or (None, None) if not found
        
    Example:
        ragflow_id, kb_name = get_ragflow_dataset_id("abc-123", db)
        if ragflow_id:
            result = ragflow.retrieve_chunks(dataset_ids=[ragflow_id], ...)
    """
    if get_composer_auth_mode() != 'off' and user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    kb_query = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id)
    if _should_scope_to_user(user):
        kb_query = kb_query.filter(KnowledgeBase.created_by == user.user_id)
    kb = kb_query.first()
    if not kb:
        logger.warning(f"Knowledge base {kb_id} not found in database")
        return None, None
    
    if not kb.ragflow_dataset_id:
        logger.warning(f"Knowledge base '{kb.name}' has no RAGFlow dataset ID")
        return None, None
    
    return kb.ragflow_dataset_id, kb.name


def _try_repair_kb_ragflow_dataset(
    *,
    kb_id: str,
    db: Session,
    ragflow,
    user: Optional[AuthenticatedUser] = None,
) -> tuple[str | None, str | None]:
    """Best-effort repair for stale KB→dataset mapping.

    Scenario: KB row points to a dataset ID created under a different RAGFlow user/key.
    We attempt to relink by finding an owned dataset with the same name.

    Returns:
        (new_dataset_id, message)
    """
    kb_query = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id)
    if _should_scope_to_user(user):
        kb_query = kb_query.filter(KnowledgeBase.created_by == user.user_id)
    kb = kb_query.first()
    if not kb:
        return None, "Knowledge base not found"

    candidate_names = [kb.name, kb.display_name]
    for candidate in candidate_names:
        if not candidate:
            continue
        ds, err = ragflow.find_dataset_by_name(candidate)
        if err or not ds:
            continue

        new_id = ds.get("id")
        if not new_id:
            continue

        if new_id == kb.ragflow_dataset_id:
            return new_id, "Dataset already linked"

        old_id = kb.ragflow_dataset_id
        kb.ragflow_dataset_id = new_id
        kb.updated_at = datetime.utcnow()
        db.add(kb)
        db.commit()

        logger.warning(
            "Repaired KB→RAGFlow mapping: kb_id=%s name=%s old_dataset=%s new_dataset=%s",
            kb.id,
            kb.name,
            old_id,
            new_id,
        )
        return new_id, f"Relinked dataset {old_id} -> {new_id}"

    return None, "No owned dataset found by KB name"


# ============================================================================
# KB CONTEXT HELPER FUNCTIONS (Quality-First: Pre-Query for Specificity)
# ============================================================================

def needs_kb_context(user_request: str) -> dict | None:
    """Detect if request mentions specific content that needs KB lookup.
    
    Quality-first principle: Don't let refiner make requests generic.
    Pre-query KB to get actual topics before refinement.
    
    Args:
        user_request: User's original request text
        
    Returns:
        Dict with type, number, full_match if detected, None otherwise
        
    Examples:
        "Create script about Week 8" → {'type': 'week', 'number': '8', 'full_match': 'Week 8'}
        "Tell me about Module 3" → {'type': 'module', 'number': '3', 'full_match': 'Module 3'}
    """
    # Match: "Week 8", "Module 3", "Chapter 5", "Lesson 2", "Session 4"
    patterns = [
        (r'week\s+(\d+)', 'week'),
        (r'module\s+(\d+)', 'module'),
        (r'chapter\s+(\d+)', 'chapter'),
        (r'lesson\s+(\d+)', 'lesson'),
        (r'session\s+(\d+)', 'session')
    ]
    
    for pattern, ref_type in patterns:
        match = re.search(pattern, user_request, re.IGNORECASE)
        if match:
            return {
                'type': ref_type,
                'number': match.group(1),
                'full_match': match.group(0)  # e.g., "Week 8"
            }
    
    return None


def rerank_chunks_by_exact_phrase(chunks: list, phrase: str) -> list:
    """Rerank chunks to prioritize those containing the EXACT phrase.
    
    RAGFlow's hybrid search tokenizes "Week 4" into separate terms,
    so "Week 3" with "Audios 4" can outscore actual "Week 4" content.
    
    This function re-sorts chunks so exact phrase matches come first.
    
    Args:
        chunks: List of RAGFlow chunks with 'content' and 'similarity'
        phrase: Exact phrase to look for (e.g., "Week 4")
        
    Returns:
        Reranked list with exact matches first, preserving original similarity order within groups
    """
    phrase_lower = phrase.lower()
    
    # Separate into exact matches and others
    exact_matches = []
    partial_matches = []
    
    for chunk in chunks:
        content = chunk.get('content', '').lower()
        # Check for exact phrase (e.g., "week 4:" or "week 4 " or "week 4\n")
        if phrase_lower in content:
            exact_matches.append(chunk)
        else:
            partial_matches.append(chunk)
    
    # Log the reranking
    if exact_matches:
        logger.info(f"[RERANK] {len(exact_matches)} exact matches for '{phrase}' moved to top")
    else:
        logger.warning(f"[RERANK] No exact matches for '{phrase}' in {len(chunks)} chunks")
    
    # Return exact matches first, then others (both sorted by similarity)
    return exact_matches + partial_matches


def rerank_chunks_by_query_terms(chunks: list, query: str) -> list:
    """Rerank chunks to prioritize those containing key query terms.

    RAGFlow's hybrid ranking can return relevant chunks outside the top-N.
    For short, specific queries we want explicit term matches to surface before slicing.

    Strategy:
    - Extract a small set of meaningful terms from the query
    - Group chunks by how many terms they contain (hits)
    - Return higher-hit groups first, preserving original order within each group
    """
    if not chunks or not query:
        return chunks

    import re

    query_lower = query.lower()
    words = re.findall(r"[a-zA-Z0-9']+", query_lower)
    stopwords = {
        "the",
        "a",
        "an",
        "and",
        "or",
        "but",
        "to",
        "of",
        "in",
        "on",
        "for",
        "with",
        "about",
        "what",
        "is",
        "are",
        "was",
        "were",
        "tell",
        "me",
        "please",
        "summarize",
        "explain",
    }

    terms = []
    seen = set()
    for w in words:
        if w in stopwords:
            continue
        if len(w) < 4 and not w.isdigit():
            continue
        if w in seen:
            continue
        terms.append(w)
        seen.add(w)
        if len(terms) >= 8:
            break

    if not terms:
        return chunks

    buckets: dict[int, list] = {}
    for chunk in chunks:
        content = (chunk.get("content") or "").lower()
        hits = sum(1 for t in terms if t in content)
        buckets.setdefault(hits, []).append(chunk)

    # Emit higher hit counts first
    ranked = []
    for hit_count in sorted(buckets.keys(), reverse=True):
        ranked.extend(buckets[hit_count])

    top_hits = max(buckets.keys())
    if top_hits > 0:
        logger.info(f"[RERANK] Query-term matches (top_hits={top_hits}) for '{query[:40]}...'")
    else:
        logger.info(f"[RERANK] No query-term hits for '{query[:40]}...'")

    return ranked


def merge_and_dedupe_chunks(primary: list, secondary: list) -> list:
    """Merge two chunk lists and dedupe by chunk id (or fallback key).

    Keeps the higher similarity score when duplicates appear.
    Preserves first-seen order as much as possible.
    """
    def chunk_key(chunk: dict) -> str:
        if not isinstance(chunk, dict):
            return ""
        if chunk.get("id"):
            return f"id:{chunk.get('id')}"
        doc_id = chunk.get("document_id") or ""
        pos = chunk.get("positions") or ""
        content = (chunk.get("content") or "")[:80]
        return f"doc:{doc_id}|pos:{pos}|c:{content}"

    merged: list[dict] = []
    by_key: dict[str, dict] = {}

    for source in (primary or []):
        if not isinstance(source, dict):
            continue
        key = chunk_key(source)
        if not key:
            continue
        if key not in by_key:
            by_key[key] = source
            merged.append(source)
        else:
            # Keep best similarity
            existing = by_key[key]
            if (source.get("similarity") or 0.0) > (existing.get("similarity") or 0.0):
                by_key[key] = source
                # Replace in-place
                for i in range(len(merged)):
                    if chunk_key(merged[i]) == key:
                        merged[i] = source
                        break

    for source in (secondary or []):
        if not isinstance(source, dict):
            continue
        key = chunk_key(source)
        if not key:
            continue
        if key not in by_key:
            by_key[key] = source
            merged.append(source)
        else:
            existing = by_key[key]
            if (source.get("similarity") or 0.0) > (existing.get("similarity") or 0.0):
                by_key[key] = source
                for i in range(len(merged)):
                    if chunk_key(merged[i]) == key:
                        merged[i] = source
                        break

    return merged


def get_optimal_chunk_count(query: str = "", duration_minutes: int = 0, mode: str = "chat") -> int:
    """Calculate optimal number of chunks based on query complexity and context needs.
    
    Cost optimization: Scale chunks dynamically instead of fixed 12.
    - Simple queries: 4-6 chunks (saves ~60% tokens)
    - Complex queries: 10-16 chunks (thorough analysis)
    - Content generation: Scale with target duration
    
    Args:
        query: User's query text (for complexity detection)
        duration_minutes: Target script duration (for generate mode)
        mode: 'chat' (Explore Ideas) or 'generate' (Compose Content)
        
    Returns:
        Optimal chunk count (4-20 range)
        
    Examples:
        get_optimal_chunk_count("What is Week 7 about?") → 5
        get_optimal_chunk_count("Compare themes across all weeks") → 14
        get_optimal_chunk_count("", duration_minutes=10, mode="generate") → 15
    """
    query_lower = query.lower()
    
    # Detect complex queries requiring more context
    complex_indicators = [
        'compare', 'contrast', 'analyze', 'explain', 'summarize all',
        'throughout', 'across', 'every', 'all weeks', 'all modules',
        'comprehensive', 'complete', 'entire', 'full', 'whole',
        'themes', 'patterns', 'trends', 'overview', 'structure'
    ]
    
    # Simple query indicators (specific, targeted)
    simple_indicators = [
        'what is', 'what does', 'define', 'tell me about',
        'week 1', 'week 2', 'week 3', 'week 4', 'week 5', 
        'week 6', 'week 7', 'week 8', 'week 9', 'week 10',
        'module', 'lesson', 'chapter', 'session', 'topic'
    ]
    
    is_complex = any(ind in query_lower for ind in complex_indicators)
    is_simple = any(ind in query_lower for ind in simple_indicators) and not is_complex
    
    if mode == "generate" and duration_minutes > 0:
        # Content generation: Scale with duration
        # 3-5 min script = 5-8 chunks, 10 min = 15 chunks, 20 min = 20 (max)
        base = max(4, min(20, int(duration_minutes * 1.5)))
        logger.info(f"[CHUNKS] Dynamic chunks: {base} (generate mode, {duration_minutes}min duration)")
        return base
    
    # Chat/explore mode: Scale with query complexity
    if is_complex:
        chunk_count = 14  # More context for analysis
    elif is_simple:
        chunk_count = 5   # Targeted retrieval
    else:
        chunk_count = 8   # Default middle ground
    
    logger.info(f"[CHUNKS] Dynamic chunks: {chunk_count} ({'complex' if is_complex else 'simple' if is_simple else 'moderate'} query)")
    return chunk_count


def get_kb_context_summary(
    kb_id: str,
    content_ref: dict,
    db: Session,
    user: Optional[AuthenticatedUser] = None,
) -> str:
    """Quick KB query to get title and topics for specific content.
    
    Quality-first principle: 1 extra API call is worth it for accurate context.
    
    Args:
        kb_id: Database KB ID (from frontend dropdown)
        content_ref: Dict from needs_kb_context() with type, number, full_match
        db: Database session
        
    Returns:
        Formatted summary string for refiner, or empty if query fails
        
    Example output:
        "KB CONTEXT for Week 8:
        Week 8 focuses on 'Listening to the Still, Small Voice' - developing intuition,
        trusting inner guidance, distinguishing intuition from fear..."
    """
    ragflow = get_ragflow_client()
    if not ragflow or not ragflow.enabled:
        logger.warning("RAGFlow not available for KB context query")
        return ""
    
    try:
        # DRY: Use shared helper to get RAGFlow dataset ID
        ragflow_dataset_id, kb_name = get_ragflow_dataset_id(kb_id, db, user)
        if not ragflow_dataset_id:
            return ""  # Already logged by helper
        
        # Query KB for this specific content
        # Use the reference directly - RAGFlow semantic search will find related chunks
        query = f"{content_ref['full_match']}"
        
        logger.info(f"📚 Querying KB '{kb_name}' (dataset {ragflow_dataset_id}) for context: {query}")
        
        # QUALITY-FIRST: Use optimized parameters for KB context retrieval
        # - similarity_threshold 0.2: Get more candidates (we filter in code for quality)
        # - vector_similarity_weight 0.6: Balance semantic + keyword (helps find "Week 4" literally)
        # - top_k 15: Get more candidates so we can filter to best ones
        result = ragflow.retrieve_chunks(
            dataset_ids=[ragflow_dataset_id],
            question=query,
            top_k=15,
            similarity_threshold=0.2,
            vector_similarity_weight=0.6
        )
        
        if not result or result.get('total', 0) == 0:
            logger.warning(f"No KB context found for {content_ref['full_match']}")
            return ""
        
        # QUALITY FILTER: Only use chunks with decent similarity scores
        # Sort by similarity and take top 5 with score > 0.3
        all_chunks = result.get('chunks', [])
        quality_chunks = [c for c in all_chunks if c.get('similarity', 0) > 0.3]
        quality_chunks = sorted(quality_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:5]
        
        if not quality_chunks:
            logger.warning(f"No quality chunks (score > 0.3) found for {content_ref['full_match']}")
            # Fall back to top 3 of whatever we got
            quality_chunks = sorted(all_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:3]
        
        if not quality_chunks:
            return ""
        
        logger.info(f"[CHUNKS] Using {len(quality_chunks)} quality chunks (scores: {[round(c.get('similarity', 0), 2) for c in quality_chunks]})")
        
        # Build context exactly like KB Chat does (full chunks, not 300 char truncation)
        context_parts = []
        for i, chunk in enumerate(quality_chunks, 1):
            content = chunk.get("content", "").strip()
            if content:
                context_parts.append(f"[Chunk {i}] (score: {chunk.get('similarity', 0):.2f})")
                context_parts.append(content)
                context_parts.append("")  # Blank line between chunks
        
        if not context_parts:
            return ""
        
        # Format as context block for refiner
        kb_context = "\n".join(context_parts)
        
        return f"""
KB CONTEXT for {content_ref['full_match']}:
{kb_context}

Use this context to make your refined prompt SPECIFIC to {content_ref['full_match']}'s actual topics, not generic concepts."""
        
    except Exception as e:
        logger.error(f"Error getting KB context: {e}")
        return ""


# Filler phrases that indicate we need to generate a proper title
FILLER_TITLE_PHRASES = [
    "here's the formatted",
    "here is the formatted", 
    "here's your",
    "here is your",
    "here's the revised",
    "here is the revised",
    "here's the rewritten",
    "here is the rewritten",
    "here's the text",
    "here is the text",
    "i've formatted",
    "i have formatted",
    "i've rewritten",
    "i have rewritten",
    "below is",
    "the following is",
    "certainly!",
    "sure!",
    "absolutely!",
]


def needs_title_generation(extracted_title: str) -> bool:
    """Check if extracted title is a filler phrase that needs replacement.
    
    Args:
        extracted_title: Title extracted from LLM response
        
    Returns:
        True if title appears to be filler text, False if it's a real title
    """
    title_lower = extracted_title.lower().strip()
    
    # Check against known filler phrases
    for phrase in FILLER_TITLE_PHRASES:
        if title_lower.startswith(phrase):
            return True
    
    # Also check if it's too generic (starts with common filler words)
    generic_starts = ["here", "this is", "the text", "your text"]
    for start in generic_starts:
        if title_lower.startswith(start):
            return True
    
    return False


def generate_title_from_content(
    content: str,
    prefix: str = ""
) -> tuple[str, float]:
    """Generate a descriptive title by extracting from content (no LLM call).
    
    Strips filler phrases and extracts the actual topic from the content.
    Much more reliable than asking an LLM to generate a title.
    
    Args:
        content: The content to generate a title for
        prefix: Optional prefix to add (e.g., "Formatted: ")
        
    Returns:
        Tuple of (generated_title, cost_usd=0.0)
    """
    # Calculate max title length (leave room for prefix)
    max_title_len = 50 - len(prefix)
    
    # Start with the content
    text = content.strip()
    
    # STEP 1: Strip ALL known filler prefixes (case-insensitive)
    filler_prefixes = [
        "here's the formatted text:",
        "here is the formatted text:",
        "here's your formatted text:",
        "here is your formatted text:",
        "here's the revised text:",
        "here is the revised text:",
        "here's the rewritten text:",
        "here is the rewritten text:", 
        "here's your text:",
        "here is your text:",
        "here's the text:",
        "here is the text:",
        "here's your revised text:",
        "here is your revised text:",
        "certainly! here's",
        "certainly, here's",
        "sure! here's",
        "sure, here's",
        "absolutely! here's",
    ]
    
    text_lower = text.lower()
    for filler in filler_prefixes:
        if text_lower.startswith(filler):
            text = text[len(filler):].strip()
            text_lower = text.lower()
            # Keep checking in case there are multiple
    
    # STEP 2: If still starts with filler words, skip to first newline
    skip_starts = ["here's", "here is", "certainly", "sure", "absolutely"]
    for skip in skip_starts:
        if text_lower.startswith(skip):
            # Find first newline and start there
            newline_pos = text.find('\n')
            if newline_pos > 0 and newline_pos < 200:
                text = text[newline_pos:].strip()
                text_lower = text.lower()
            break
    
    # STEP 3: Get first meaningful line/sentence
    # Split by newlines and find first substantial line
    lines = text.split('\n')
    title = ""
    for line in lines:
        cleaned = line.strip()
        # Skip empty lines and very short lines
        if len(cleaned) < 10:
            continue
        # Skip lines that are just formatting markers
        if cleaned.startswith('---') or cleaned.startswith('==='):
            continue
        # Skip lines that still contain filler
        cleaned_lower = cleaned.lower()
        if any(f in cleaned_lower for f in ["here's", "here is", "formatted text"]):
            continue
        # Found a good line
        title = cleaned
        break
    
    # STEP 4: If no good line found, just use first 50 chars
    if not title:
        title = text[:max_title_len].replace('\n', ' ').strip()
    
    # STEP 5: Truncate to max length
    if len(title) > max_title_len:
        # Try to break at word boundary
        truncated = title[:max_title_len]
        last_space = truncated.rfind(' ')
        if last_space > max_title_len - 15:
            title = truncated[:last_space] + "..."
        else:
            title = truncated[:max_title_len - 3] + "..."
    
    # STEP 6: Add prefix
    final_title = f"{prefix}{title}" if prefix else title
    
    logger.info(f"Generated title from content: '{final_title}'")
    return final_title, 0.0  # No cost - no LLM call


# Keep old function name as alias for compatibility
def generate_title_with_haiku(
    content: str,
    llm_client,
    haiku_model,
    prefix: str = ""
) -> tuple[str, float]:
    """Wrapper for backward compatibility - now just extracts from content."""
    return generate_title_from_content(content, prefix)


def haiku_optimize_search_query(
    user_query: str,
    llm_client,
    llm_model,
    kb_name: str = "",
    kb_sample_chunks: list = None,
    duration_minutes: int = 5
) -> str:
    """Use Haiku to convert user intent into optimized RAGFlow/OpenSearch query.
    
    Haiku acts as the "RAG Whisperer" - it understands what the user wants
    and converts it into search terms that will find relevant KB chunks.
    
    Args:
        user_query: User's natural language request
        llm_client: LLM client instance
        llm_model: Haiku model config
        kb_name: Name of the knowledge base being searched
        kb_sample_chunks: Sample chunks from initial KB query (helps Haiku understand KB content)
        duration_minutes: Script duration (affects how much content to find)
        
    Returns:
        Optimized search query string for RAGFlow
        
    Example:
        Input: "I want content about week 4 that spells out conflicts and solutions"
        KB Sample: "Week 4: Befriending Your Fear..."
        Output: "Week 4 Befriending Your Fear course material"
    """
    # Build KB context from sample chunks if available
    kb_context = ""
    if kb_sample_chunks:
        chunk_summaries = []
        for i, chunk in enumerate(kb_sample_chunks[:3], 1):
            content = chunk.get("content", "")[:500]  # More content to find titles
            chunk_summaries.append(f"[Sample {i}]: {content}...")
        kb_context = f"""
KNOWLEDGE BASE SAMPLES (from '{kb_name}'):
{chr(10).join(chunk_summaries)}

SCAN THESE SAMPLES CAREFULLY for curriculum structure patterns like:
- "Week X: [Topic Title]" 
- "Lesson X: [Title]"
- "Module X: [Title]"
If user mentions "Week 4" and you see ANY mention of Week 4's title in the samples, use that EXACT title."""

    system_prompt = f"""You are a search query optimizer for a RAG (Retrieval-Augmented Generation) system.

Your task: Convert the user's natural language request into an optimized search query for a vector database.
{kb_context}

CRITICAL RULES:
1. SCAN the KB samples for the EXACT topic title that matches the user's reference
   - If user says "week 4" → look for "Week 4: [Title]" pattern in samples
   - Even if it appears in the middle of a chunk, find it
2. Include BOTH the reference (Week 4) AND the topic title (e.g., "Befriending Your Fear")
3. Remove conversational filler ("I want", "please", "that clearly spells out")  
4. Keep the query 5-20 words - focused but complete
5. Include key teaching concepts if visible (e.g., "fear as feedback", "paradigm shift")

EXAMPLES:
- User: "I want content about week 4" + KB mentions "Week 4: Befriending Your Fear"
  → "Week 4 Befriending Your Fear fear feedback paradigm"
  
- User: "Create a script about forgiveness" + KB shows "Week 7: Setting Yourself Free Through Forgiveness"
  → "Week 7 forgiveness setting yourself free letting go"

IMPORTANT: The samples may contain MIXED content (e.g., end of Week 3 + start of Week 4).
Look for the SPECIFIC topic title mentioned by the user, not just the first thing you see.

Output ONLY the optimized search query, nothing else."""

    try:
        result = llm_client.generate_content(
            provider=llm_model.provider,
            model_name=llm_model.model_name,
            system_prompt=system_prompt,
            user_prompt=f"User request: {user_query}",
            max_tokens=100,  # Short output
            temperature=0.3  # Low creativity, focused
        )
        
        optimized_query = result.get("content", "").strip()
        
        # Sanity check - if Haiku returns something weird, fall back to extraction
        if not optimized_query or len(optimized_query) > 200:
            logger.warning(f"Haiku returned invalid query, falling back to extraction")
            content_ref = needs_kb_context(user_query)
            return content_ref['full_match'] if content_ref else user_query[:100]
        
        logger.info(f"[HAIKU] Optimized search query: '{optimized_query}' (from: '{user_query[:50]}...')")
        return optimized_query
        
    except Exception as e:
        logger.error(f"Error in Haiku search optimization: {e}")
        # Fallback: use content reference extraction
        content_ref = needs_kb_context(user_query)
        return content_ref['full_match'] if content_ref else user_query[:100]


def haiku_build_refined_prompt(
    user_query: str,
    kb_chunks: list,
    settings: dict,
    blacklist: list,
    llm_client,
    llm_model
) -> str:
    """Phase 3: Haiku reviews KB chunks and builds the final refined prompt.
    
    This is where Haiku acts as the "KB Expert" - it reads the actual KB content
    and constructs a prompt that will generate content GROUNDED in that material.
    
    Args:
        user_query: Original user request
        kb_chunks: Retrieved KB chunks with actual content
        settings: User settings (duration, style, format)
        blacklist: Terms to avoid
        llm_client: LLM client
        llm_model: Haiku model config
        
    Returns:
        Refined prompt that references specific KB content
    """
    # Build KB content summary from chunks
    kb_content_parts = []
    for i, chunk in enumerate(kb_chunks[:5], 1):
        content = chunk.get("content", "")
        score = chunk.get("similarity", 0)
        kb_content_parts.append(f"[Source {i}] (relevance: {score:.2f})\n{content}\n")
    
    kb_content = "\n".join(kb_content_parts)
    
    # Extract settings
    duration = settings.get("duration", 5)
    audience_level = settings.get("audience_level", "")
    tone = settings.get("tone", "")
    frameworks = settings.get("frameworks", [])
    
    # Build settings block
    settings_lines = [f"- Duration: {duration} minutes"]
    if audience_level:
        settings_lines.append(f"- Language Level: {audience_level}")
    if tone:
        settings_lines.append(f"- Tone: {tone}")
    if frameworks:
        settings_lines.append(f"- Framework: {', '.join(frameworks)}")
    
    settings_block = "\n".join(settings_lines)
    
    # Blacklist note
    blacklist_note = ""
    if blacklist:
        blacklist_note = f"\n\nAVOID these terms: {', '.join(blacklist[:10])}"
    
    system_prompt = f"""You are an expert prompt engineer specializing in educational content creation.

Your task: Review the KB content below and create a detailed, SPECIFIC prompt for content generation.

=== KNOWLEDGE BASE CONTENT ===
{kb_content}
=== END KB CONTENT ===

USER'S REQUEST: {user_query}

SETTINGS:
{settings_block}
{blacklist_note}

CRITICAL RULES FOR YOUR REFINED PROMPT:
1. Your prompt MUST reference SPECIFIC topics, concepts, and terminology from the KB content above
2. If the KB shows "Week 4: Befriending Your Fear" - use that EXACT title
3. List the actual teaching points from the KB (e.g., "embrace fear", "fear is feedback")
4. DO NOT make up generic content - only reference what's in the KB
5. Structure your prompt to guide the content LLM to use the KB material
6. Include the user's desired angle (e.g., "conflicts and solutions") but applied to KB topics
7. Maximum 200 words - be specific and focused

Example of BAD prompt (generic, ignores KB):
"Create a script about overcoming fear and building confidence."

Example of GOOD prompt (specific, uses KB):
"Create a 3-minute script about Week 4: Befriending Your Fear. Cover the four ways to reframe fear from the BTI curriculum: 1) Embrace the fear, 2) Fear is feedback, 3) Outside the comfort zone, 4) Greatness includes fear. Also address the paradigm concept and feeding faith vs starving fear. Present as conflicts (the fears we face) and solutions (the reframing techniques)."

Output ONLY the refined prompt, nothing else."""

    try:
        result = llm_client.generate_content(
            provider=llm_model.provider,
            model_name=llm_model.model_name,
            system_prompt=system_prompt,
            user_prompt="Build the refined prompt now.",
            max_tokens=500,
            temperature=0.4
        )
        
        refined_prompt = result.get("content", "").strip()
        logger.info(f"📝 Haiku built refined prompt ({len(refined_prompt)} chars) from {len(kb_chunks)} KB chunks")
        return refined_prompt
        
    except Exception as e:
        logger.error(f"Error in Haiku prompt building: {e}")
        # Fallback: return user query with duration
        return f"Create a {duration}-minute script about: {user_query}"


async def three_phase_rag_pipeline(
    user_query: str,
    kb_id: str,
    settings: dict,
    db: Session,
    user: Optional[AuthenticatedUser] = None,
    llm_service=None,
    llm_client=None,
    prompt_builder=None,
    debug: bool = False
) -> dict:
    """Complete 3-phase RAG pipeline using Haiku as the RAG Whisperer.
    
    Phase 1: Initial KB search with content reference extraction
    Phase 2: Haiku optimizes search query using KB samples  
    Phase 3: Haiku builds refined prompt from quality chunks
    
    Returns:
        Dict with:
        - refined_prompt: The final prompt for content generation
        - kb_chunks: Quality chunks for content LLM context
        - search_query: The optimized search query used
        - total_cost: Cost of Haiku calls
        - debug_trace: (if debug=True) Full pipeline trace
    """
    if llm_service is None:
        llm_service = get_llm_service()
    if llm_client is None:
        llm_client = get_llm_client()
    if prompt_builder is None:
        prompt_builder = get_prompt_builder()

    ragflow = get_ragflow_client()
    haiku_model = llm_service.get_prompt_refinement_model()
    
    # Debug trace collector
    debug_trace = [] if debug else None
    
    def trace(phase: str, data: dict):
        if debug:
            debug_trace.append({"phase": phase, **data})
            logger.info(f"🔬 DEBUG [{phase}]: {list(data.keys())}")
    
    # Get RAGFlow dataset ID
    ragflow_dataset_id, kb_name = get_ragflow_dataset_id(kb_id, db, user)
    if not ragflow_dataset_id:
        raise HTTPException(status_code=400, detail="KB not found or has no RAGFlow dataset")
    
    total_cost = 0.0
    duration = settings.get("duration", 5)
    
    trace("INPUT", {
        "user_query": user_query,
        "kb_name": kb_name,
        "kb_id": kb_id,
        "ragflow_dataset_id": ragflow_dataset_id,
        "duration": duration,
        "settings": settings
    })
    
    # === PHASE 1: Smart KB search based on query type ===
    content_ref = needs_kb_context(user_query)
    
    # SMART QUERY BUILDING:
    # If user mentions curriculum structure (Week 4, Module 3), search for EXACT phrase
    # This prevents "Week 4" matching "Week 3" due to shared terms like "4"
    if content_ref:
        # Extract just the reference (e.g., "Week 4") and search for it precisely
        ref_type = content_ref.get('type', '')  # week, module, lesson, etc.
        ref_num = content_ref.get('number', '')
        exact_phrase = f"{ref_type.title()} {ref_num}"  # "Week 4"
        
        # Build query - use both the phrase and user's full intent
        initial_query = f'{exact_phrase} {user_query[:50]}'
        similarity_threshold = 0.2  # Lower threshold, we'll rerank by exact phrase
        
        logger.info(f"[PHASE 1] Curriculum query - searching for '{exact_phrase}' in context of user query")
    else:
        # Generic query - use more of user's intent
        initial_query = user_query[:80]
        exact_phrase = None
        similarity_threshold = 0.2
        
        logger.info(f"[PHASE 1] Open query - searching with: '{initial_query}'")
    
    initial_result = ragflow.retrieve_chunks(
        dataset_ids=[ragflow_dataset_id],
        question=initial_query,
        top_k=20,  # Get many results, filter by quality
        similarity_threshold=similarity_threshold,
        vector_similarity_weight=0.3  # Favor keyword matching
    )
    
    initial_chunks = initial_result.get("chunks", []) if initial_result else []
    logger.info(f"📚 Phase 1 retrieved {len(initial_chunks)} chunks")
    
    # CRITICAL: Rerank by exact phrase to fix RAGFlow's tokenization issue
    # "Week 4" should beat "Week 3 with Audios 4 &5"
    if exact_phrase and initial_chunks:
        initial_chunks = rerank_chunks_by_exact_phrase(initial_chunks, exact_phrase)
    
    trace("PHASE_1_RESULTS", {
        "query_sent": initial_query,
        "exact_phrase": exact_phrase,
        "chunks_returned": len(initial_chunks),
        "chunk_previews": [
            {
                "score": round(c.get("similarity", 0), 3),
                "has_exact_phrase": exact_phrase.lower() in c.get("content", "").lower() if exact_phrase else None,
                "content_preview": c.get("content", "")[:200]
            }
            for c in initial_chunks[:5]
        ]
    })
    
    # === PHASE 2: Haiku optimizes search query using KB samples ===
    logger.info(f"[PHASE 2] Haiku optimizing search query with KB context")
    
    # Give Haiku the TOP chunks (now reranked with exact matches first)
    haiku_input_chunks = initial_chunks[:5]
    trace("PHASE_2_HAIKU_INPUT", {
        "user_query": user_query,
        "kb_name": kb_name,
        "num_sample_chunks": len(haiku_input_chunks),
        "sample_chunk_contents": [
            c.get("content", "")[:500] for c in haiku_input_chunks
        ]
    })
    
    optimized_query = haiku_optimize_search_query(
        user_query=user_query,
        llm_client=llm_client,
        llm_model=haiku_model,
        kb_name=kb_name,
        kb_sample_chunks=haiku_input_chunks,
        duration_minutes=duration
    )
    
    trace("PHASE_2_HAIKU_OUTPUT", {
        "optimized_query": optimized_query
    })
    
    # Estimate cost for Phase 2 (rough: ~500 input + 50 output tokens)
    phase2_cost = llm_client.calculate_cost(500, 50, haiku_model.cost_per_1k_input, haiku_model.cost_per_1k_output)
    total_cost += phase2_cost
    
    # === PHASE 2b: Final KB search with optimized query ===
    top_k = min(5 + (duration * 2), 30)  # Scale with duration
    
    logger.info(f"[PHASE 2B] Final KB search with '{optimized_query}' (top_k={top_k})")
    
    final_result = ragflow.retrieve_chunks(
        dataset_ids=[ragflow_dataset_id],
        question=optimized_query,
        top_k=top_k,
        similarity_threshold=0.2,
        vector_similarity_weight=0.6
    )
    
    all_chunks = final_result.get("chunks", []) if final_result else []
    
    # Quality filter: keep chunks with score > 0.3
    quality_chunks = [c for c in all_chunks if c.get("similarity", 0) > 0.3]
    quality_chunks = sorted(quality_chunks, key=lambda x: x.get("similarity", 0), reverse=True)
    
    if not quality_chunks:
        # Fallback to top chunks from initial search
        quality_chunks = sorted(initial_chunks, key=lambda x: x.get("similarity", 0), reverse=True)[:5]
    
    logger.info(f"[PHASE 2B] {len(all_chunks)} total, {len(quality_chunks)} quality chunks")
    
    trace("PHASE_2B_RESULTS", {
        "query_sent": optimized_query,
        "top_k": top_k,
        "total_chunks": len(all_chunks),
        "quality_chunks": len(quality_chunks),
        "quality_chunk_previews": [
            {
                "score": round(c.get("similarity", 0), 3),
                "content_preview": c.get("content", "")[:200]
            }
            for c in quality_chunks[:5]
        ]
    })
    
    # === PHASE 3: Haiku builds refined prompt from chunks ===
    logger.info(f"📝 Phase 3: Haiku building refined prompt from {len(quality_chunks)} chunks")
    
    blacklist = prompt_builder.get_merged_blacklist(db)
    
    trace("PHASE_3_HAIKU_INPUT", {
        "user_query": user_query,
        "num_chunks": len(quality_chunks),
        "chunk_contents": [c.get("content", "")[:400] for c in quality_chunks[:5]],
        "settings": settings,
        "blacklist_count": len(blacklist)
    })
    
    refined_prompt = haiku_build_refined_prompt(
        user_query=user_query,
        kb_chunks=quality_chunks,
        settings=settings,
        blacklist=blacklist,
        llm_client=llm_client,
        llm_model=haiku_model
    )
    
    trace("PHASE_3_HAIKU_OUTPUT", {
        "refined_prompt": refined_prompt
    })
    
    # Estimate cost for Phase 3 (rough: ~2000 input + 200 output tokens)
    phase3_cost = llm_client.calculate_cost(2000, 200, haiku_model.cost_per_1k_input, haiku_model.cost_per_1k_output)
    total_cost += phase3_cost
    
    logger.info(f"[OK] 3-phase pipeline complete. Total Haiku cost: ${total_cost:.4f}")
    
    result = {
        "refined_prompt": refined_prompt,
        "kb_chunks": quality_chunks,
        "search_query": optimized_query,
        "total_cost": total_cost,
        "kb_name": kb_name
    }
    
    if debug:
        result["debug_trace"] = debug_trace
    
    return result


# ============================================================================
# LIST / READ ENDPOINTS
# ============================================================================

@router.get("/content")
async def list_content(
    skip: int = 0,
    limit: int = 50,
    llm_filter: Optional[str] = None,
    type_filter: Optional[str] = None,
    in_kb_only: bool = False,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """List all content items with optional filters."""
    query = db.query(ContentItem)

    if _should_scope_to_user(user):
        query = query.filter(ContentItem.created_by == user.user_id)
    
    if llm_filter:
        query = query.filter(ContentItem.llm_used == llm_filter)
    if type_filter:
        query = query.filter(ContentItem.type == type_filter)
    if in_kb_only:
        query = query.filter(ContentItem.in_kb == True)
    
    total = query.count()
    items = query.order_by(ContentItem.created_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "items": [
            {
                "id": item.id,
                "type": item.type,
                "title": item.title,
                "content": item.content,
                "word_count": item.word_count,
                "cost_usd": float(item.cost_usd) if item.cost_usd else 0,
                "llm_used": item.llm_used,
                "in_kb": item.in_kb,
                "kb_id": item.kb_id,
                "kb_added_at": item.kb_added_at.isoformat() if item.kb_added_at else None,
                "ragflow_document_id": item.ragflow_document_id,
                "created_at": item.created_at.isoformat(),
                "updated_at": item.updated_at.isoformat() if item.updated_at else None
            }
            for item in items
        ],
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/content/{content_item_id}")
async def get_content(
    content_item_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    """Get a single content item by ID."""
    query = db.query(ContentItem).filter(ContentItem.id == content_item_id)
    if _should_scope_to_user(user):
        query = query.filter(ContentItem.created_by == user.user_id)
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    
    return {
        "id": item.id,
        "type": item.type,
        "title": item.title,
        "content": item.content,
        "word_count": item.word_count,
        "cost_usd": float(item.cost_usd) if item.cost_usd else 0,
        "llm_used": item.llm_used,
        "in_kb": item.in_kb,
        "kb_added_at": item.kb_added_at.isoformat() if item.kb_added_at else None,
        "ragflow_document_id": item.ragflow_document_id,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat() if item.updated_at else None
    }


class ContentUpdateRequest(BaseModel):
    """Request to update content."""
    content: str = Field(..., description="Updated content text")


class TitleUpdateRequest(BaseModel):
    """Request to update just the title."""
    title: str = Field(..., description="Updated title", min_length=1, max_length=200)


@router.patch("/content/{content_item_id}")
async def update_content(
    content_item_id: str,
    request: ContentUpdateRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Update content item (with KB cascade if in RAGFlow).
    
    If content is in a KB (in_kb=True), performs cascade update:
    1. Delete old document from RAGFlow
    2. Upload new content to RAGFlow
    3. Update database with new ragflow_document_id
    """
    # Get content item
    query = db.query(ContentItem).filter(ContentItem.id == content_item_id)
    if _should_scope_to_user(user):
        query = query.filter(ContentItem.created_by == user.user_id)
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    
    # Update content and metadata
    old_content = item.content
    item.content = request.content
    item.word_count = len(request.content.split())
    item.updated_at = datetime.utcnow()
    
    # KB Cascade Update Logic
    if item.in_kb and item.ragflow_document_id:
        try:
            # TODO: Implement RAGFlow cascade update
            # 1. Delete old document: DELETE /api/v1/dataset/{kb.ragflow_dataset_id}/document/{item.ragflow_document_id}
            # 2. Upload new content: POST /api/v1/dataset/{kb.ragflow_dataset_id}/document
            # 3. Update item.ragflow_document_id with new doc ID
            
            # For now, generate new document ID (placeholder)
            new_doc_id = f"doc_{uuid.uuid4().hex[:8]}"
            item.ragflow_document_id = new_doc_id
            
            print(f"[WARN] KB Cascade Update (placeholder): {content_item_id}")
            print(f"   Old content length: {len(old_content)} chars")
            print(f"   New content length: {len(request.content)} chars")
            print(f"   New doc ID: {new_doc_id}")
        except Exception as e:
            # If KB update fails, still save to database but log error
            print(f"[FAIL] KB cascade update failed: {e}")
            # Optionally raise error here if you want to prevent DB update on KB failure
    
    db.commit()
    db.refresh(item)
    
    return {
        "id": item.id,
        "type": item.type,
        "title": item.title,
        "content": item.content,
        "word_count": item.word_count,
        "cost_usd": float(item.cost_usd) if item.cost_usd else 0,
        "llm_used": item.llm_used,
        "in_kb": item.in_kb,
        "kb_added_at": item.kb_added_at.isoformat() if item.kb_added_at else None,
        "ragflow_document_id": item.ragflow_document_id,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat()
    }


@router.patch("/content/{content_item_id}/title")
async def update_content_title(
    content_item_id: str,
    request: TitleUpdateRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Update just the title of a content item (lightweight, no KB cascade)."""
    # Get content item
    query = db.query(ContentItem).filter(ContentItem.id == content_item_id)
    if _should_scope_to_user(user):
        query = query.filter(ContentItem.created_by == user.user_id)
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    
    # Update title
    item.title = request.title
    item.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(item)
    
    return {
        "id": item.id,
        "title": item.title,
        "updated_at": item.updated_at.isoformat()
    }


@router.delete("/content/{content_item_id}")
async def delete_content(
    content_item_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Delete content item (with KB cascade if in RAGFlow).
    
    CASCADE DELETE:
    1. Delete document from RAGFlow (if in KB with ragflow_document_id)
    2. Delete from database
    """
    from ..utils.ragflow import get_ragflow_client
    from ..models import KnowledgeBase
    
    # Get content item
    query = db.query(ContentItem).filter(ContentItem.id == content_item_id)
    if _should_scope_to_user(user):
        query = query.filter(ContentItem.created_by == user.user_id)
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    
    # STEP 1: Delete from RAGFlow if in KB
    if item.in_kb and item.ragflow_document_id and item.kb_id:
        try:
            # Get KB to find ragflow_dataset_id
            kb = db.get(KnowledgeBase, item.kb_id)
            if kb and kb.ragflow_dataset_id:
                ragflow_client = get_ragflow_client()
                success = ragflow_client.delete_document(
                    dataset_id=kb.ragflow_dataset_id,
                    document_id=item.ragflow_document_id
                )
                if success:
                    print(f"[OK] Deleted RAGFlow doc {item.ragflow_document_id} from dataset {kb.ragflow_dataset_id}")
                else:
                    print(f"[WARN] Failed to delete RAGFlow doc {item.ragflow_document_id}")
        except Exception as e:
            # Log error but continue with DB delete
            print(f"[FAIL] KB cascade delete failed: {e}")
    
    # STEP 2: Delete from database
    db.delete(item)
    db.commit()
    
    return {
        "success": True,
        "message": f"Content item '{item.title}' deleted successfully"
    }


# ============================================================================
# GENERATION ENDPOINTS
# ============================================================================

# Schemas
# Character limits
MAX_QUERY_LENGTH = 500  # RAGFlow optimal (avoids truncation/semantic-only fallback)
MAX_REFINED_PROMPT_LENGTH = 1500  # ~250 words - reasonable for refined prompt with settings

class PromptRefineRequest(BaseModel):
    """Request to refine a base prompt."""
    base_prompt: str = Field(..., description="The base prompt to refine", max_length=MAX_QUERY_LENGTH)
    settings: dict = Field(..., description="Content settings (style, audience, etc.)")
    mode: str = Field('generate', description="Mode: 'generate', 'rewrite', or 'explore'")
    kb_id: Optional[str] = Field(None, description="Knowledge base ID for context pre-query (quality-first)")


class PromptRefineResponse(BaseModel):
    """Response from prompt refinement."""
    model_config = {"protected_namespaces": ()}  # Allow model_ fields
    
    refined_prompt: str
    model_used: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    duration_seconds: float


class ContentGenerateRequest(BaseModel):
    """Request to generate content from KB or standalone."""
    kb_id: Optional[str] = Field(None, description="Knowledge base ID (required for KB generation)")
    topic: Optional[str] = Field(None, description="Topic/prompt for generation (can be refined or original)", max_length=MAX_REFINED_PROMPT_LENGTH)
    search_query: Optional[str] = Field(None, description="Pure semantic query for OpenSearch (if different from topic)", max_length=MAX_QUERY_LENGTH)
    original_text: Optional[str] = Field(None, description="Text to rewrite (for standalone rewrite)")
    settings: dict = Field(..., description="Content settings")
    llm_model_id: Optional[str] = Field(None, description="Override LLM model")
    refine_prompt: bool = Field(True, description="Whether to refine prompt with Claude Haiku")
    tts_ready: bool = Field(False, description="Apply voice style rules for TTS-ready output (contractions, no markdown)")


class ContentGenerateResponse(BaseModel):
    """Response from content generation."""
    content_item: dict
    refined_prompt: Optional[str] = None
    prompt_refinement_cost: Optional[float] = None


class ContentIdeasRequest(BaseModel):
    """Request to generate content ideas."""
    content_item_id: str


class ContentIdeasResponse(BaseModel):
    """Response from content ideas generation."""
    ideas: dict
    cost_usd: float


class AddToKBRequest(BaseModel):
    """Request to add content to knowledge base."""
    kb_id: str


@router.post("/prompts/refine", response_model=PromptRefineResponse)
async def refine_prompt(
    request: PromptRefineRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Refine a base prompt using Claude 3.5 Haiku with KB context pre-query.
    
    Quality-first approach: Uses Haiku as RAG Whisperer to:
    1. Optimize user query for KB search
    2. Fetch relevant KB chunks
    3. Construct refined prompt with KB-specific context
    
    Takes user settings and a base prompt, queries KB for context,
    sends to Claude Haiku to make it precise, specific, and LLM-focused.
    """
    llm_service = get_llm_service()
    llm_client = get_llm_client()
    prompt_builder = get_prompt_builder()
    
    # Get prompt refinement model (Claude 3.5 Haiku)
    refiner_model = llm_service.get_prompt_refinement_model()
    if not refiner_model:
        raise HTTPException(status_code=500, detail="No prompt refinement model configured")
    
    duration = request.settings.get('duration', 7)
    
    # ============================================================
    # TWO-PHASE HAIKU RAG WHISPERER FOR PROMPT REFINEMENT
    # ============================================================
    kb_context_summary = ""
    if request.kb_id:
        ragflow_dataset_id, kb_name = get_ragflow_dataset_id(request.kb_id, db, user)
        if ragflow_dataset_id:
            ragflow = get_ragflow_client()
            
            # PHASE 1: Smart initial search based on query type
            content_ref = needs_kb_context(request.base_prompt)
            
            if content_ref:
                # Curriculum query - use exact phrase in search
                ref_type = content_ref.get('type', '')
                ref_num = content_ref.get('number', '')
                exact_phrase = f"{ref_type.title()} {ref_num}"
                initial_query = f'{exact_phrase} {request.base_prompt[:50]}'
                logger.info(f"[REFINER PHASE 1] Curriculum query - searching for '{exact_phrase}'")
            else:
                initial_query = request.base_prompt[:80]
                exact_phrase = None
                logger.info(f"[REFINER PHASE 1] Open query - searching with: '{initial_query}'")
            
            initial_result = ragflow.retrieve_chunks(
                dataset_ids=[ragflow_dataset_id],
                question=initial_query,
                top_k=15,
                similarity_threshold=0.2,
                vector_similarity_weight=0.3
            )
            initial_chunks = initial_result.get("chunks", []) if initial_result else []
            
            # CRITICAL: Rerank by exact phrase to fix RAGFlow tokenization issue
            if exact_phrase and initial_chunks:
                initial_chunks = rerank_chunks_by_exact_phrase(initial_chunks, exact_phrase)
            
            # PHASE 2: Haiku optimization WITH KB context
            if initial_chunks:
                logger.info(f"[REFINER PHASE 2] Haiku optimizing with {len(initial_chunks)} KB sample chunks")
                optimized_query = haiku_optimize_search_query(
                    user_query=request.base_prompt,
                    llm_client=llm_client,
                    llm_model=refiner_model,
                    kb_name=kb_name,
                    kb_sample_chunks=initial_chunks[:5],  # Top 5 (now reranked)
                    duration_minutes=duration
                )
            else:
                logger.warning(f"[WARN] No initial chunks, using basic optimization")
                optimized_query = haiku_optimize_search_query(
                    user_query=request.base_prompt,
                    llm_client=llm_client,
                    llm_model=refiner_model,
                    kb_name=kb_name,
                    duration_minutes=duration
                )
            
            # PHASE 3: Final search with optimized query (higher threshold for quality)
            logger.info(f"📚 Refiner Phase 3: Final search with '{optimized_query}'")
            result = ragflow.retrieve_chunks(
                dataset_ids=[ragflow_dataset_id],
                question=optimized_query,
                top_k=10,
                similarity_threshold=0.35,  # Higher threshold for quality chunks
                vector_similarity_weight=0.5
            )
            
            if result and result.get('total', 0) > 0:
                # Filter to quality chunks
                all_chunks = result.get('chunks', [])
                quality_chunks = [c for c in all_chunks if c.get('similarity', 0) > 0.3]
                quality_chunks = sorted(quality_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:5]
                
                if not quality_chunks:
                    quality_chunks = sorted(all_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:3]
                
                if quality_chunks:
                    # Build context from chunks
                    context_parts = []
                    for i, chunk in enumerate(quality_chunks, 1):
                        content = chunk.get("content", "").strip()
                        score = chunk.get("similarity", 0)
                        if content:
                            context_parts.append(f"[Chunk {i}] (score: {score:.2f})")
                            context_parts.append(content)
                            context_parts.append("")
                    
                    kb_context = "\n".join(context_parts)
                    kb_context_summary = f"""
KB CONTEXT from '{kb_name}' (query: '{optimized_query}'):
{kb_context}

IMPORTANT: Use the KB context above to make your refined prompt SPECIFIC to the actual topics covered, NOT generic concepts."""
                    
                    logger.info(f"[OK] Retrieved {len(quality_chunks)} quality KB chunks for refined prompt")
                else:
                    logger.warning(f"[WARN] No quality KB chunks found for query: {optimized_query}")
            else:
                logger.warning(f"[WARN] No KB results for optimized query: {optimized_query}")
    
    # Get blacklist for system prompt
    blacklist = prompt_builder.get_merged_blacklist(db)
    blacklist_text = ", ".join(f"'{term}'" for term in blacklist[:10])
    if len(blacklist) > 10:
        blacklist_text += f" and {len(blacklist) - 10} more"
    
    # Extract all settings - NO DEFAULTS (user selections only)
    audience_level = request.settings.get('audience_level', '')
    output_format = request.settings.get('format', '')
    frameworks = request.settings.get('frameworks', [])
    tone = request.settings.get('tone', '')
    
    # Get blacklist for backend use (will be applied to LLM, but hidden from user in refined prompt)
    blacklist = prompt_builder.get_merged_blacklist(db)
    
    # Build frameworks string - ONLY if user selected frameworks
    frameworks_text = ", ".join(frameworks) if frameworks else ""
    
    # Interpret audience level as language simplicity directive - ONLY if user selected something
    language_instruction = ""
    if audience_level:
        if "8th grade" in audience_level.lower() or "plain" in audience_level.lower() or "simple" in audience_level.lower() or "clear" in audience_level.lower():
            language_instruction = """
Language Style: Use clear, simple, everyday language. NO jargon, NO fancy vocabulary, NO complex terms.
Think: How would I explain this to a friend who's smart but not an expert?
Write like you're texting a friend, not writing an academic paper."""
        elif "college" in audience_level.lower() or "advanced" in audience_level.lower():
            language_instruction = "Language Style: More sophisticated vocabulary and concepts are acceptable for this educated audience."
        else:
            language_instruction = f"Language Style: Adjust complexity to match {audience_level}."
    
    # Build system prompt for prompt refiner with STRICT constraints
    # Note: Blacklist is NOT shown to user in refined prompt (applied later in content generation)
    
    # Build settings list - ONLY include what user actually selected
    settings_lines = []
    settings_lines.append(f"- Duration: {duration} minutes (use EXACTLY {duration} minutes)")
    
    if output_format:
        settings_lines.append(f"- Output Format: {output_format}")
    
    if language_instruction:
        settings_lines.append(language_instruction)
    
    if tone:
        settings_lines.append(f"- Tone: {tone}")
    
    if frameworks_text:
        settings_lines.append(f"- Content Framework: {frameworks_text}")
    
    settings_block = "\n".join(settings_lines)
    
    # Build KB context section if available
    kb_context_section = ""
    if kb_context_summary:
        kb_context_section = f"""
{kb_context_summary}

IMPORTANT: Use the KB context above to make your refined prompt SPECIFIC to the actual topics covered, NOT generic concepts."""
    
    system_prompt = f"""You are an expert prompt engineer specializing in LLM instruction design.

Your task: Transform the provided base prompt into a clear, detailed, and effective instruction for a Large Language Model.
{kb_context_section}

CRITICAL USER SETTINGS (MUST PRESERVE EXACTLY):
{settings_block}

STRICT RULES:
1. Write for an LLM, not for a human - be direct and precise
2. NO conversational filler ("Hey there", "I need", etc.) - get straight to the task
3. Expand the topic with specific context, key points, and scope
4. Include ONLY the settings listed above - do NOT add tone, frameworks, or language style if not specified
5. DO NOT add "Professional", "Conversational", or any tone descriptor unless explicitly listed above
6. DO NOT add storytelling frameworks, problem-solution, or any structure unless explicitly listed above
7. DO NOT change duration or any other settings - these are fixed requirements
8. Be succinct but thorough - every sentence should add value
9. When mentioning language level, say "clear, simple language" or "everyday language" NOT "8th grade reading comprehension"
10. DO NOT use markdown formatting like **bold** or *italics* - plain text only
11. MAXIMUM 150 WORDS - be concise and focused
12. PRESERVE SPECIFIC REFERENCES: If base prompt mentions "Week 8", "Module 3", etc., KEEP those exact references. Use KB context to expand with actual topics, NOT generic concepts.

Example of BAD refinement (generic, no KB context used):
"Create a script about personal barriers and self-sabotage. Cover common obstacles, psychological strategies, reframing techniques..."

Example of GOOD refinement (specific, uses KB context):
"Create a 3-minute script about Week 8: Listening to the Still, Small Voice. Cover recognizing intuition vs fear, trusting inner guidance, and practical steps to develop intuitive decision-making. Use clear, simple language."

Transform the base prompt below into an effective LLM instruction while STRICTLY maintaining ONLY the settings above:"""

    # Generate refined prompt
    result = llm_client.generate_content(
        provider=refiner_model.provider,
        model_name=refiner_model.model_name,
        system_prompt=system_prompt,
        user_prompt=request.base_prompt,
        max_tokens=refiner_model.max_output_tokens,
        temperature=0.7
    )
    
    # Calculate cost
    cost_usd = llm_client.calculate_cost(
        result["input_tokens"],
        result["output_tokens"],
        refiner_model.cost_per_1k_input,
        refiner_model.cost_per_1k_output
    )
    
    # Format refined prompt based on mode (Option B pattern)
    # - For 'rewrite' mode: Add [ORIGINAL TEXT] marker to separate instructions from user content
    # - For 'generate'/'explore' modes: Just return the refined instructions
    if request.mode == 'rewrite':
        # Writing Assist: LLM needs to distinguish instructions from original text
        formatted_prompt = f"{result['content']}\n\n[ORIGINAL TEXT]\n{request.base_prompt}"
    else:
        # KB Generation/Explorer: Just the refined query/topic
        formatted_prompt = result['content']
    
    # Enforce refined prompt length limit (safety net - LLM should respect 150 word limit)
    if len(formatted_prompt) > MAX_REFINED_PROMPT_LENGTH:
        logger.warning(f"Refined prompt exceeded {MAX_REFINED_PROMPT_LENGTH} chars ({len(formatted_prompt)}), truncating")
        formatted_prompt = formatted_prompt[:MAX_REFINED_PROMPT_LENGTH]
    
    return PromptRefineResponse(
        refined_prompt=formatted_prompt,
        model_used=refiner_model.id,
        input_tokens=result["input_tokens"],
        output_tokens=result["output_tokens"],
        cost_usd=cost_usd,
        duration_seconds=result["duration_seconds"]
    )


@router.post("/prompts/refine/debug")
async def refine_prompt_debug(
    request: PromptRefineRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """DEBUG VERSION: Same as /prompts/refine but returns full pipeline trace.
    
    Use this to see exactly what happens at each phase:
    - What query goes to RAGFlow
    - What chunks come back
    - What we send to Haiku
    - What Haiku returns
    """
    from ..utils.ragflow import get_ragflow_client
    
    llm_service = get_llm_service()
    llm_client = get_llm_client()
    prompt_builder = get_prompt_builder()
    
    refiner_model = llm_service.get_prompt_refinement_model()
    if not refiner_model:
        return {"error": "No prompt refinement model configured"}
    
    duration = request.settings.get('duration', 7)
    debug_trace = []
    
    # Log input
    debug_trace.append({
        "phase": "INPUT",
        "base_prompt": request.base_prompt,
        "kb_id": request.kb_id,
        "settings": request.settings,
        "mode": request.mode
    })
    
    kb_context_summary = ""
    if request.kb_id:
        ragflow_dataset_id, kb_name = get_ragflow_dataset_id(request.kb_id, db, user)
        debug_trace.append({
            "phase": "KB_LOOKUP",
            "kb_id": request.kb_id,
            "kb_name": kb_name,
            "ragflow_dataset_id": ragflow_dataset_id
        })
        
        if ragflow_dataset_id:
            ragflow = get_ragflow_client()
            
            # PHASE 1: Smart search based on query type
            content_ref = needs_kb_context(request.base_prompt)
            
            if content_ref:
                # Curriculum query - use exact phrase
                ref_type = content_ref.get('type', '')
                ref_num = content_ref.get('number', '')
                exact_phrase = f"{ref_type.title()} {ref_num}"
                initial_query = f'{exact_phrase} {request.base_prompt[:50]}'
            else:
                initial_query = request.base_prompt[:80]
                exact_phrase = None
            
            initial_result = ragflow.retrieve_chunks(
                dataset_ids=[ragflow_dataset_id],
                question=initial_query,
                top_k=15,
                similarity_threshold=0.2,
                vector_similarity_weight=0.3
            )
            initial_chunks = initial_result.get("chunks", []) if initial_result else []
            
            # CRITICAL: Rerank by exact phrase
            if exact_phrase and initial_chunks:
                initial_chunks = rerank_chunks_by_exact_phrase(initial_chunks, exact_phrase)
            
            debug_trace.append({
                "phase": "PHASE_1_RAGFLOW",
                "query_sent": initial_query,
                "exact_phrase": exact_phrase,
                "chunks_returned": len(initial_chunks),
                "reranked": exact_phrase is not None,
                "chunk_details": [
                    {
                        "score": round(c.get("similarity", 0), 3),
                        "content": c.get("content", "")[:500]
                    }
                    for c in initial_chunks
                ]
            })
            
            # PHASE 2: Haiku optimization
            if initial_chunks:
                # Build the prompt we send to Haiku
                sample_context = "\n---\n".join([
                    f"[Sample {i+1}] {c.get('content', '')[:300]}"
                    for i, c in enumerate(initial_chunks[:3])
                ])
                
                haiku_system_prompt = f"""You are a KB search query optimizer for '{kb_name}'.

SAMPLE KB CONTENT:
{sample_context}

Based on this KB sample, convert the user's request into an optimal search query.
Extract key topics, terms, and concepts that would find the most relevant KB chunks.
Return ONLY the optimized search query (max 50 words)."""

                debug_trace.append({
                    "phase": "PHASE_2_HAIKU_INPUT",
                    "system_prompt": haiku_system_prompt,
                    "user_prompt": request.base_prompt,
                    "num_sample_chunks": len(initial_chunks[:3])
                })
                
                optimized_query = haiku_optimize_search_query(
                    user_query=request.base_prompt,
                    llm_client=llm_client,
                    llm_model=refiner_model,
                    kb_name=kb_name,
                    kb_sample_chunks=initial_chunks,
                    duration_minutes=duration
                )
                
                debug_trace.append({
                    "phase": "PHASE_2_HAIKU_OUTPUT",
                    "optimized_query": optimized_query
                })
            else:
                optimized_query = initial_query
                debug_trace.append({
                    "phase": "PHASE_2_SKIPPED",
                    "reason": "No initial chunks found",
                    "fallback_query": optimized_query
                })
            
            # PHASE 3: Final search
            final_result = ragflow.retrieve_chunks(
                dataset_ids=[ragflow_dataset_id],
                question=optimized_query,
                top_k=10,
                similarity_threshold=0.2,
                vector_similarity_weight=0.6
            )
            
            all_chunks = final_result.get('chunks', []) if final_result else []
            quality_chunks = [c for c in all_chunks if c.get('similarity', 0) > 0.3]
            quality_chunks = sorted(quality_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:5]
            
            if not quality_chunks:
                quality_chunks = sorted(all_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:3]
            
            debug_trace.append({
                "phase": "PHASE_3_FINAL_RAGFLOW",
                "query_sent": optimized_query,
                "total_chunks": len(all_chunks),
                "quality_chunks": len(quality_chunks),
                "chunk_details": [
                    {
                        "score": round(c.get("similarity", 0), 3),
                        "content": c.get("content", "")[:500]
                    }
                    for c in quality_chunks
                ]
            })
            
            # Build context for Haiku prompt refinement
            if quality_chunks:
                context_parts = []
                for i, chunk in enumerate(quality_chunks, 1):
                    content = chunk.get("content", "").strip()
                    score = chunk.get("similarity", 0)
                    if content:
                        context_parts.append(f"[Chunk {i}] (score: {score:.2f})")
                        context_parts.append(content)
                        context_parts.append("")
                
                kb_context = "\n".join(context_parts)
                kb_context_summary = f"""
KB CONTEXT from '{kb_name}' (query: '{optimized_query}'):
{kb_context}

IMPORTANT: Use the KB context above to make your refined prompt SPECIFIC to the actual topics covered, NOT generic concepts."""
    
    # Build final system prompt
    settings_block = f"- Duration: {duration} minutes"
    if request.settings.get('format'):
        settings_block += f"\n- Output Format: {request.settings.get('format')}"
    if request.settings.get('tone'):
        settings_block += f"\n- Tone: {request.settings.get('tone')}"
    if request.settings.get('frameworks'):
        settings_block += f"\n- Content Framework: {', '.join(request.settings.get('frameworks', []))}"
    
    final_system_prompt = f"""You are an expert prompt engineer.

Your task: Transform the provided base prompt into an effective LLM instruction.
{kb_context_summary if kb_context_summary else "(NO KB CONTEXT AVAILABLE)"}

USER SETTINGS:
{settings_block}

Transform the base prompt into an effective LLM instruction using the KB context if available."""

    debug_trace.append({
        "phase": "FINAL_HAIKU_PROMPT",
        "system_prompt_length": len(final_system_prompt),
        "system_prompt": final_system_prompt,
        "user_prompt": request.base_prompt
    })
    
    # Generate refined prompt
    result = llm_client.generate_content(
        provider=refiner_model.provider,
        model_name=refiner_model.model_name,
        system_prompt=final_system_prompt,
        user_prompt=request.base_prompt,
        max_tokens=refiner_model.max_output_tokens,
        temperature=0.7
    )
    
    debug_trace.append({
        "phase": "FINAL_OUTPUT",
        "refined_prompt": result.get("content", ""),
        "input_tokens": result.get("input_tokens", 0),
        "output_tokens": result.get("output_tokens", 0)
    })
    
    return {
        "refined_prompt": result.get("content", ""),
        "debug_trace": debug_trace
    }


@router.post("/content/generate", response_model=ContentGenerateResponse)
async def generate_content(
    request: ContentGenerateRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Generate content from KB or rewrite standalone text.
    
    Two modes:
    1. KB Generation: Requires kb_id + topic, queries RAGFlow, generates script
    2. Rewrite: Requires original_text, applies style templates, generates rewrite
    """
    import json
    logger.info(f"📋 Full request payload: {json.dumps(request.dict(), indent=2, default=str)}")
    
    llm_service = get_llm_service()
    llm_client = get_llm_client()
    prompt_builder = get_prompt_builder()
    
    # Determine content type
    is_kb_script = bool(request.kb_id and request.topic)
    is_rewrite = bool(request.original_text)
    
    if not is_kb_script and not is_rewrite:
        raise HTTPException(
            status_code=400,
            detail="Must provide either (kb_id + topic) for KB generation or original_text for rewrite"
        )
    
    # Get LLM model (user override or default)
    if request.llm_model_id:
        llm_model = llm_service.get_model_by_id(request.llm_model_id)
        if not llm_model:
            raise HTTPException(status_code=400, detail=f"Invalid LLM model: {request.llm_model_id}")
    else:
        llm_model = llm_service.get_default_content_model()
        if not llm_model:
            raise HTTPException(status_code=500, detail="No default content generation model configured")
    
    # Build base prompt
    if is_kb_script:
        from ..utils.ragflow import get_ragflow_client
        
        # DRY: Use shared helper to get RAGFlow dataset ID
        ragflow_dataset_id, kb_name = get_ragflow_dataset_id(request.kb_id, db, user)
        if not ragflow_dataset_id:
            raise HTTPException(
                status_code=400,
                detail=f"Knowledge base not found or has no RAGFlow dataset ID. Please rebuild the KB."
            )
        
        # Query RAGFlow with topic/prompt
        ragflow = get_ragflow_client()
        
        # Use search_query if provided (pure semantic), otherwise fall back to topic
        raw_search_query = request.search_query or request.topic or request.settings.get("topic", "")
        duration = request.settings.get("duration", 7)
        
        # ============================================================
        # THREE-PHASE HAIKU RAG WHISPERER PIPELINE (Quality > Quantity)
        # ============================================================
        # Phase 1: Broad initial search to understand KB structure
        # Phase 2: Haiku optimization with TOP 3 KB chunks
        # Phase 3: Focused final search with optimized query
        # ============================================================
        
        refiner_model = llm_service.get_prompt_refinement_model()
        
        # PHASE 1: Broad initial search to understand KB structure
        # Cast wide net (top_k=15), then filter to best 3 for Haiku
        # This ensures we find relevant content even in large KBs (100+ assets)
        content_ref = needs_kb_context(raw_search_query)
        initial_query = content_ref['full_match'] if content_ref else raw_search_query[:50]
        
        logger.info(f"[PHASE 1] Broad KB probe with '{initial_query}' (top_k=15, threshold=0.15)")
        initial_result = ragflow.retrieve_chunks(
            dataset_ids=[ragflow_dataset_id],
            question=initial_query,
            top_k=15,  # Cast wide net, filter to best
            similarity_threshold=0.15,  # Low threshold to not miss anything
            vector_similarity_weight=0.5
        )
        all_initial_chunks = initial_result.get("chunks", []) if initial_result else []
        
        # Filter to TOP 3 highest-quality for Haiku context (quality > quantity)
        initial_chunks = sorted(all_initial_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:3]
        logger.info(f"[PHASE 1] Got {len(all_initial_chunks)} chunks, using top {len(initial_chunks)} for Haiku")
        
        # PHASE 2: Haiku optimization WITH KB context (top 3 chunks)
        if refiner_model and initial_chunks:
            logger.info(f"[PHASE 2] Haiku optimizing with {len(initial_chunks)} highest-quality KB chunks")
            search_query = haiku_optimize_search_query(
                user_query=raw_search_query,
                llm_client=llm_client,
                llm_model=refiner_model,
                kb_name=kb_name,
                kb_sample_chunks=initial_chunks,
                duration_minutes=duration
            )
        elif refiner_model:
            # No initial chunks, but still use Haiku for basic optimization
            logger.warning(f"[WARN] No initial chunks found, Haiku optimizing without KB context")
            search_query = haiku_optimize_search_query(
                user_query=raw_search_query,
                llm_client=llm_client,
                llm_model=refiner_model,
                kb_name=kb_name,
                duration_minutes=duration
            )
        else:
            # Fallback: simple content reference extraction
            search_query = initial_query
            logger.warning(f"No Haiku model, using fallback extraction: '{search_query}'")
        
        # PHASE 3: Final search with optimized query (FOCUSED, not broad)
        # Quality > Quantity: Get fewer chunks with HIGHER similarity threshold
        # Duration scaling: Minimal impact - 3 perfect chunks beat 20 mediocre ones
        top_k = min(8 + duration, 20)  # Conservative: 8-20 chunks max
        
        logger.info(f"📚 Phase 3: Final RAGFlow search with '{search_query}' (top_k={top_k}, threshold=0.3)")
        retrieval_result = ragflow.retrieve_chunks(
            dataset_ids=[ragflow_dataset_id],
            question=search_query,
            top_k=top_k,
            similarity_threshold=0.3,  # Higher threshold = higher quality
            vector_similarity_weight=0.6
        )
        
        if not retrieval_result:
            raise HTTPException(
                status_code=500,
                detail="Failed to query RAGFlow. Check logs for connection errors."
            )
        
        # QUALITY FILTER: Only use chunks with decent similarity scores
        all_chunks = retrieval_result.get("chunks", [])
        quality_chunks = [c for c in all_chunks if c.get('similarity', 0) > 0.35]
        quality_chunks = sorted(quality_chunks, key=lambda x: x.get('similarity', 0), reverse=True)
        
        # Log quality metrics
        if all_chunks:
            scores = [round(c.get('similarity', 0), 2) for c in all_chunks[:10]]
            logger.info(f"[RAG] Retrieval: {len(all_chunks)} total, {len(quality_chunks)} quality (>0.35). Top scores: {scores}")
        
        if not quality_chunks:
            kb_context = f"[No high-quality matches found in KB '{kb_name}' for topic: {request.topic}. Using top results as fallback.]"
            quality_chunks = sorted(all_chunks, key=lambda x: x.get('similarity', 0), reverse=True)[:5]
        
        if not quality_chunks:
            kb_context = f"[No matching content found in KB '{kb_name}' for topic: {request.topic}]"
        else:
            # Build rich context from QUALITY chunks only
            context_lines = ["=== KNOWLEDGE BASE CONTEXT ===\n"]
            for i, chunk in enumerate(quality_chunks, 1):
                content = chunk.get("content", "")
                doc_name = chunk.get("document_keyword", "Unknown")
                similarity = chunk.get("similarity", 0.0)
                
                context_lines.append(f"--- Source {i}: {doc_name} (Relevance: {similarity:.3f}) ---")
                context_lines.append(content)
                context_lines.append("")
            
            context_lines.append("=== END CONTEXT ===")
            kb_context = "\n".join(context_lines)
        
        # ============================================================
        # BUILD FINAL PROMPT: Use refined topic + KB context
        # ============================================================
        # request.topic contains the Haiku-refined prompt from /prompts/refine
        # This prompt already has KB-specific topics like "Week 4: Befriending Your Fear"
        # We combine it with the actual KB chunks as context for the content LLM
        
        # Get blacklist
        blacklist = prompt_builder.get_merged_blacklist(db)
        blacklist_text = ""
        if blacklist:
            blacklist_text = f"\n\nAVOID these terms: {', '.join(blacklist[:15])}"
        
        # Build final prompt with refined topic + settings + KB context
        duration = request.settings.get("duration", 7)
        target_words = duration * 150
        
        # Optionally refine the user's topic FIRST (before building full prompt)
        # This ensures we refine just the user input, not the full constructed prompt
        topic_to_use = request.topic
        prompt_refinement_cost = None
        
        if request.refine_prompt:
            # Only refine the user's original topic (short), not the full prompt
            refine_response = await refine_prompt(
                PromptRefineRequest(
                    base_prompt=request.topic[:MAX_QUERY_LENGTH],  # Truncate to limit if needed
                    settings=request.settings,
                    kb_id=request.kb_id  # Pass KB ID for context-aware refinement
                ),
                user,
                db
            )
            topic_to_use = refine_response.refined_prompt
            prompt_refinement_cost = refine_response.cost_usd
        
        base_prompt = f"""{topic_to_use}

CRITICAL REQUIREMENTS:
- Duration: EXACTLY {duration} minutes ({target_words} words at 150 words/minute)
- Use ONLY information from the Knowledge Base context below
- Include specific terminology and concepts from the KB material
- Do NOT add generic advice - stay grounded in the KB content
{blacklist_text}

{kb_context}

Generate the content now, using the KB context above as your authoritative source."""
    else:
        # Rewrite mode
        base_prompt = prompt_builder.build_rewrite_prompt(
            db=db,
            settings=request.settings,
            original_content=request.original_text
        )
        # For rewrite mode, optionally refine the prompt
        if request.refine_prompt:
            refine_response = await refine_prompt(
                PromptRefineRequest(
                    base_prompt=request.original_text[:MAX_QUERY_LENGTH] if request.original_text else "",
                    settings=request.settings,
                    mode='rewrite'
                ),
                user,
                db
            )
            # Use refined prompt for rewrite
            base_prompt = refine_response.refined_prompt
            prompt_refinement_cost = refine_response.cost_usd
    
    # ============================================================
    # BUILD SYSTEM PROMPT WITH USER SETTINGS (Critical for accuracy)
    # ============================================================
    # Extract all user settings for the system prompt
    output_format = request.settings.get('output_format', 'Script')
    content_frameworks = request.settings.get('content_frameworks', [])
    speaking_style = request.settings.get('speaking_style', [])
    structure_enhancements = request.settings.get('structure_enhancements', [])
    
    # Build format-specific instructions
    format_instructions = []
    
    # Output format (Article vs Script vs Blog Post, etc.)
    if output_format.lower() == 'article':
        format_instructions.append("OUTPUT FORMAT: Article")
        format_instructions.append("- Write as a properly formatted article with clear structure")
        format_instructions.append("- Use engaging prose, not spoken/conversational script style")
        format_instructions.append("- Include introduction, body sections, and conclusion")
    elif output_format.lower() == 'blog post':
        format_instructions.append("OUTPUT FORMAT: Blog Post")
        format_instructions.append("- Write in an engaging, accessible blog style")
        format_instructions.append("- Include a compelling introduction hook")
    elif output_format.lower() == 'single script':
        format_instructions.append("OUTPUT FORMAT: Script (for speaking/video)")
        format_instructions.append("- Write as spoken word, natural flow for reading aloud")
    else:
        format_instructions.append(f"OUTPUT FORMAT: {output_format}")
    
    # Headings requirement (from Structure & Enhancements)
    if 'Format with headings' in structure_enhancements:
        format_instructions.append("- MUST include clear headings (use ## for main sections)")
        format_instructions.append("- Organize content under meaningful section headers")
    
    # Paragraph structure
    if 'Paragraph structure' in structure_enhancements:
        format_instructions.append("- Use clear paragraph breaks between ideas")
    
    # Content frameworks (Problem-Solution, Hero's Journey, etc.)
    if content_frameworks:
        framework_list = ", ".join(content_frameworks)
        format_instructions.append(f"\nCONTENT FRAMEWORK: {framework_list}")
        
        # Add framework-specific guidance
        for framework in content_frameworks:
            if 'problem-solution' in framework.lower():
                format_instructions.append("- Structure: Present the PROBLEM clearly, then provide the SOLUTION")
                format_instructions.append("- Show the pain point/challenge, then the resolution/transformation")
            elif 'hero' in framework.lower() and 'journey' in framework.lower():
                format_instructions.append("- Structure: Follow the Hero's Journey arc (challenge → transformation → victory)")
            elif 'before-after' in framework.lower():
                format_instructions.append("- Structure: Contrast the BEFORE state with the AFTER transformation")
            elif 'storytelling' in framework.lower():
                format_instructions.append("- Weave narrative elements and stories throughout the content")
            elif 'educational' in framework.lower():
                format_instructions.append("- Structure: Teach concepts progressively with clear explanations")
            elif 'hook' in framework.lower():
                format_instructions.append("- Open with a powerful hook that grabs attention immediately")
            elif 'question-answer' in framework.lower():
                format_instructions.append("- Structure: Pose questions, then provide insightful answers")
            elif 'case study' in framework.lower():
                format_instructions.append("- Use specific examples and case studies to illustrate points")
    
    # Speaking style
    if speaking_style:
        style_list = ", ".join(speaking_style)
        format_instructions.append(f"\nSPEAKING STYLE: {style_list}")
        
        for style in speaking_style:
            if 'clear' in style.lower() and 'simple' in style.lower():
                format_instructions.append("- Use everyday language, avoid jargon and complex terms")
            elif 'storytelling' in style.lower():
                format_instructions.append("- Include stories, metaphors, and analogies")
            elif 'professional' in style.lower():
                format_instructions.append("- Maintain a professional, authoritative tone")
            elif 'conversational' in style.lower():
                format_instructions.append("- Write in a warm, conversational manner")
            elif 'educational' in style.lower():
                format_instructions.append("- Focus on teaching and explaining concepts clearly")
            elif 'persuasive' in style.lower():
                format_instructions.append("- Use persuasive techniques to engage and convince")
    
    format_block = "\n".join(format_instructions) if format_instructions else ""
    
    # Build TTS-Ready voice style section (if enabled)
    voice_style_block = ""
    if request.tts_ready:
        voice_style_block = f"""
{get_voice_style_system_prompt()}
"""
        logger.info("🎙️ TTS-Ready mode enabled - adding voice style instructions")
    
    # Build the comprehensive system prompt
    system_prompt = f"""You are an expert content creator specializing in {output_format.lower()} writing for personal development and coaching content.

{format_block}
{voice_style_block}
CRITICAL RULES:
1. Follow the OUTPUT FORMAT exactly - if Article is requested, write an article NOT a script
2. If headings are requested, you MUST include ## headings to organize the content
3. If a framework (like Problem-Solution) is specified, structure the content using that framework
4. Match the requested speaking style throughout
5. Stay grounded in the knowledge base content provided
6. Do NOT default to "script" format unless specifically requested

Your content should be polished, engaging, and precisely match the user's format and style requirements."""
    
    # Generate content (prompt_refinement_cost is set above if refinement happened)
    refined_prompt = base_prompt  # The prompt is already refined if refine_prompt was True
    
    # Log the settings being used
    logger.info(f"📝 Content Generation Settings: format={output_format}, frameworks={content_frameworks}, style={speaking_style}, enhancements={structure_enhancements}")
    
    result = llm_client.generate_content(
        provider=llm_model.provider,
        model_name=llm_model.model_name,
        system_prompt=system_prompt,
        user_prompt=refined_prompt,
        max_tokens=8000,
        temperature=0.7
    )
    
    # Calculate cost
    generation_cost = llm_client.calculate_cost(
        result["input_tokens"],
        result["output_tokens"],
        llm_model.cost_per_1k_input,
        llm_model.cost_per_1k_output
    )
    
    total_cost = generation_cost + (prompt_refinement_cost or 0)
    
    # Apply TTS-Ready post-processing if enabled
    # This ensures contractions, stripped markdown even if LLM didn't fully comply
    generated_content = result["content"]
    if request.tts_ready:
        logger.info("🎙️ Applying TTS-Ready post-processing (contractions, markdown removal)")
        generated_content = apply_voice_style_post_processing(generated_content)
    
    # Count words
    word_count = len(generated_content.split())
    
    # Extract title from LLM response (first line, cleaned)
    # Common patterns: "**Title:** text", "Title: text", or just first substantial line
    def extract_title_from_content(content: str) -> str:
        """Extract title from LLM-generated content."""
        lines = content.split('\n')
        for line in lines:
            # Clean the line
            cleaned = line.strip().replace('**', '').replace('Title:', '').replace('TITLE:', '').strip()
            # Must be substantial (15-150 chars), not metadata
            if cleaned and len(cleaned) >= 15 and len(cleaned) <= 150:
                if not any(skip in cleaned.lower() for skip in ['speaker', 'duration', 'estimated', 'word count']):
                    return cleaned
        # Fallback: use first 100 chars of content
        return content[:100].replace('\n', ' ').strip() + '...'
    
    extracted_title = extract_title_from_content(generated_content)
    
    # Quality check: If title is a filler phrase, generate a proper one with Haiku
    title_generation_cost = 0.0
    if needs_title_generation(extracted_title):
        logger.info(f"[Generate] Filler title detected: '{extracted_title}' - generating proper title")
        haiku_model = llm_service.get_prompt_refinement_model()
        # Use "Formatted: " prefix for clarify mode, no prefix for KB scripts
        title_prefix = "Formatted: " if not is_kb_script else ""
        extracted_title, title_generation_cost = generate_title_with_haiku(
            generated_content,
            llm_client,
            haiku_model,
            prefix=title_prefix
        )
        total_cost += title_generation_cost
    
    # Create ContentItem
    content_item = ContentItem(
        id=str(uuid.uuid4()),
        type="kb_script" if is_kb_script else "rewrite",
        title=extracted_title,
        content=generated_content,
        kb_id=request.kb_id if is_kb_script else None,
        created_by=user.user_id if user else None,
        style_used=request.settings.get("style"),
        llm_used=llm_model.id,
        prompt_used=refined_prompt,
        cost_usd=total_cost,
        word_count=word_count,
        created_at=datetime.utcnow()
    )
    
    if is_rewrite:
        content_item.original_length = len(request.original_text.split())
        content_item.final_length = word_count
    
    db.add(content_item)
    db.commit()
    db.refresh(content_item)
    
    return ContentGenerateResponse(
        content_item={
            "id": content_item.id,
            "type": content_item.type,
            "title": content_item.title,
            "content": content_item.content,
            "word_count": content_item.word_count,
            "cost_usd": content_item.cost_usd,
            "llm_used": content_item.llm_used,
            "created_at": content_item.created_at.isoformat()
        },
        refined_prompt=refined_prompt if request.refine_prompt else None,
        prompt_refinement_cost=prompt_refinement_cost
    )


@router.post("/content/{content_item_id}/ideas", response_model=ContentIdeasResponse)
async def generate_content_ideas(
    content_item_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Generate content repurposing ideas (YouTube titles, hooks, etc.)."""
    llm_service = get_llm_service()
    llm_client = get_llm_client()
    
    # Get content item
    query = db.query(ContentItem).filter(ContentItem.id == content_item_id)
    if _should_scope_to_user(user):
        query = query.filter(ContentItem.created_by == user.user_id)
    content_item = query.first()
    if not content_item:
        raise HTTPException(status_code=404, detail="Content item not found")
    
    # Get GPT-4o-mini for ideas (fast and cheap) - or use configured default
    ideas_model = llm_service.get_model_by_id("gpt-4o-mini")
    if not ideas_model:
        # Fallback to default content model if gpt-4o-mini not available
        ideas_model = llm_service.get_default_content_model()
    
    system_prompt = """You are an expert content creator specializing in content repurposing.

Analyze the provided content and generate creative ideas for:
1. YouTube Titles (5 compelling, click-worthy titles)
2. Curiosity Hooks (5 engaging opening lines)
3. Thumbnail Concepts (5 visual ideas with text and imagery)
4. Search Questions (5 SEO-focused questions viewers might ask)
5. Viewer Problems (5 pain points this content addresses)
6. Related Topics (5 subjects for future content)

Return a JSON object with these 6 arrays."""

    user_prompt = f"""Content to analyze:

Title: {content_item.title}

Content:
{content_item.content[:2000]}...

Generate the ideas now as JSON."""

    result = llm_client.generate_content(
        provider=ideas_model.provider,
        model_name=ideas_model.model_name,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=2000,
        temperature=0.8
    )
    
    # Parse JSON response (handle markdown code fences)
    content = result["content"].strip()
    if content.startswith("```json"):
        content = content[7:]  # Remove ```json
    if content.startswith("```"):
        content = content[3:]  # Remove ```
    if content.endswith("```"):
        content = content[:-3]  # Remove trailing ```
    content = content.strip()
    
    try:
        ideas = json.loads(content)
        # Normalize keys to lowercase with underscores
        ideas = {
            "youtube_titles": ideas.get("YouTubeTitles", ideas.get("youtube_titles", [])),
            "curiosity_hooks": ideas.get("CuriosityHooks", ideas.get("curiosity_hooks", [])),
            "thumbnail_concepts": ideas.get("ThumbnailConcepts", ideas.get("thumbnail_concepts", [])),
            "search_questions": ideas.get("SearchQuestions", ideas.get("search_questions", [])),
            "viewer_problems": ideas.get("ViewerProblems", ideas.get("viewer_problems", [])),
            "related_topics": ideas.get("RelatedTopics", ideas.get("related_topics", []))
        }
    except json.JSONDecodeError as e:
        # Log the actual response for debugging
        print(f"[WARN] JSON parsing error: {e}")
        print(f"LLM Response (first 500 chars): {content[:500]}")
        
        # Fallback if not valid JSON
        ideas = {
            "youtube_titles": ["Error parsing response"],
            "curiosity_hooks": [],
            "thumbnail_concepts": [],
            "search_questions": [],
            "viewer_problems": [],
            "related_topics": []
        }
    
    # Calculate cost using model config
    cost_usd = llm_client.calculate_cost(
        result["input_tokens"],
        result["output_tokens"],
        ideas_model.cost_per_1k_input,
        ideas_model.cost_per_1k_output
    )
    
    # Save to database
    content_ideas = ContentIdeas(
        id=str(uuid.uuid4()),
        content_item_id=content_item_id,
        youtube_titles=json.dumps(ideas.get("youtube_titles", [])),
        curiosity_hooks=json.dumps(ideas.get("curiosity_hooks", [])),
        thumbnail_concepts=json.dumps(ideas.get("thumbnail_concepts", [])),
        search_questions=json.dumps(ideas.get("search_questions", [])),
        viewer_problems=json.dumps(ideas.get("viewer_problems", [])),
        related_topics=json.dumps(ideas.get("related_topics", [])),
        llm_used=ideas_model.id,
        generated_at=datetime.utcnow()
    )
    
    db.add(content_ideas)
    db.commit()
    
    return ContentIdeasResponse(
        ideas=ideas,
        cost_usd=cost_usd
    )


@router.post("/content/{content_item_id}/add-to-kb")
async def add_content_to_kb(
    content_item_id: str,
    request: AddToKBRequest,
    db: Session = Depends(get_session)
):
    """Add content item to knowledge base via RAGFlow.
    
    ACTUAL IMPLEMENTATION:
    1. Upload document to RAGFlow dataset
    2. Store the RAGFlow document ID in our database
    3. Mark content as in_kb=True
    """
    from ..utils.ragflow import get_ragflow_client
    
    # Get content item
    content_item = db.query(ContentItem).filter(ContentItem.id == content_item_id).first()
    if not content_item:
        raise HTTPException(status_code=404, detail="Content item not found")
    
    if content_item.in_kb:
        raise HTTPException(status_code=400, detail="Content already in knowledge base")
    
    # Get KB
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == request.kb_id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    
    if not kb.ragflow_dataset_id:
        raise HTTPException(status_code=400, detail="Knowledge base not connected to RAGFlow")
    
    # Prepare document content with metadata
    file_content = f"""# {content_item.title}

{content_item.content}
"""
    
    # Document filename - clean title + type
    safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in content_item.title)
    safe_title = safe_title[:50]  # Limit length
    document_name = f"{safe_title}_{content_item.type}_{content_item.id[:8]}.txt"
    
    # Metadata for document header
    metadata = {
        "content_id": content_item.id,
        "type": content_item.type or "generated",
        "created_at": str(content_item.created_at),
        "llm_used": content_item.llm_used or "unknown"
    }
    
    # Upload to RAGFlow
    try:
        ragflow_client = get_ragflow_client()
        ragflow_document_id = ragflow_client.upload_document_and_get_id(
            dataset_id=kb.ragflow_dataset_id,
            document_name=document_name,
            content=file_content,
            metadata=metadata
        )
        
        if not ragflow_document_id:
            raise HTTPException(status_code=500, detail="Failed to upload to RAGFlow - no document ID returned")
        
        # Update content item
        content_item.in_kb = True
        content_item.kb_added_at = datetime.utcnow()
        content_item.ragflow_document_id = ragflow_document_id
        content_item.kb_id = request.kb_id
        
        db.commit()
        
        print(f"[OK] Added content '{content_item.title}' to KB '{kb.name}' (doc_id: {ragflow_document_id})")
        
        return {
            "success": True,
            "ragflow_document_id": ragflow_document_id,
            "message": f"Content added to {kb.name} successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"[FAIL] Failed to add content to KB: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to add to KB: {str(e)}")


# ============================================================================
# PIPELINE 2: WRITING ASSIST - Dedicated Rewrite Endpoint
# ============================================================================

@router.post("/content/rewrite", response_model=ContentGenerateResponse)
async def rewrite_content(
    request: ContentGenerateRequest,
    db: Session = Depends(get_session)
):
    """Pipeline 2: Writing Assist - Enhance user's text without KB queries.
    
    This endpoint:
    - Takes original_text from user
    - Applies structure enhancements (grammar, paragraphs, etc.)
    - Uses LLM to polish and refine
    - Does NOT query knowledge base
    """
    llm_service = get_llm_service()
    llm_client = get_llm_client()
    prompt_builder = get_prompt_builder()
    
    if not request.original_text:
        raise HTTPException(
            status_code=400,
            detail="original_text is required for rewrite mode"
        )
    
    # Get LLM model - use writing_assist default for rewrite mode
    if request.llm_model_id:
        llm_model = llm_service.get_model_by_id(request.llm_model_id)
        if not llm_model:
            raise HTTPException(status_code=400, detail=f"Invalid LLM model: {request.llm_model_id}")
    else:
        llm_model = llm_service.get_default_writing_assist_model()
    
    # Build rewrite prompt
    base_prompt = prompt_builder.build_rewrite_prompt(
        db=db,
        settings=request.settings,
        original_content=request.original_text
    )
    
    # For rewrite mode, use the base prompt directly (already well-structured)
    # Refinement is not needed since build_rewrite_prompt creates a complete prompt
    refined_prompt = base_prompt
    prompt_refinement_cost = None
    
    # Debug logging
    logger.info(f"[Rewrite] Using model: {llm_model.id} ({llm_model.provider})")
    logger.info(f"[Rewrite] Original text length: {len(request.original_text)} chars")
    logger.info(f"[Rewrite] Prompt length: {len(refined_prompt)} chars")
    logger.info(f"[Rewrite] First 500 chars of prompt: {refined_prompt[:500]}")
    logger.info(f"[Rewrite] TTS Ready: {request.tts_ready}")
    
    # Build system prompt - add TTS-Ready instructions if enabled
    system_prompt = "You are an expert writing assistant. Enhance the user's text while preserving their voice and meaning."
    if request.tts_ready:
        voice_style_instructions = get_voice_style_system_prompt()
        system_prompt = f"""{system_prompt}

{voice_style_instructions}"""
        logger.info("🎙️ [Rewrite] TTS-Ready mode enabled - adding voice style instructions")
    
    # Generate enhanced content
    result = llm_client.generate_content(
        provider=llm_model.provider,
        model_name=llm_model.model_name,
        system_prompt=system_prompt,
        user_prompt=refined_prompt,
        max_tokens=8000,
        temperature=0.7
    )
    
    # Calculate cost
    generation_cost = llm_client.calculate_cost(
        result["input_tokens"],
        result["output_tokens"],
        llm_model.cost_per_1k_input,
        llm_model.cost_per_1k_output
    )
    
    total_cost = generation_cost + (prompt_refinement_cost or 0)
    
    # Apply TTS-Ready post-processing if enabled
    generated_content = result["content"]
    if request.tts_ready:
        logger.info("🎙️ [Rewrite] Applying TTS-Ready post-processing")
        generated_content = apply_voice_style_post_processing(generated_content)
    
    word_count = len(generated_content.split())
    
    # Extract title from LLM response (reuse same function)
    def extract_title_from_content(content: str) -> str:
        """Extract title from LLM-generated content."""
        lines = content.split('\n')
        for line in lines:
            # Clean the line
            cleaned = line.strip().replace('**', '').replace('Title:', '').replace('TITLE:', '').strip()
            # Must be substantial (15-150 chars), not metadata
            if cleaned and len(cleaned) >= 15 and len(cleaned) <= 150:
                if not any(skip in cleaned.lower() for skip in ['speaker', 'duration', 'estimated', 'word count']):
                    return cleaned
        # Fallback: use first 100 chars of content
        return content[:100].replace('\n', ' ').strip() + '...'
    
    extracted_title = extract_title_from_content(generated_content)
    
    # Quality check: If title is a filler phrase, generate a proper one with Haiku
    title_generation_cost = 0.0
    if needs_title_generation(extracted_title):
        logger.info(f"[Rewrite] Filler title detected: '{extracted_title}' - generating proper title")
        llm_service = get_llm_service()
        haiku_model = llm_service.get_prompt_refinement_model()
        extracted_title, title_generation_cost = generate_title_with_haiku(
            generated_content,
            llm_client,
            haiku_model,
            prefix="Formatted: "  # Clarify Writing mode prefix (MVP = format only)
        )
        total_cost += title_generation_cost
    
    # Create ContentItem
    content_item = ContentItem(
        id=str(uuid.uuid4()),
        type="rewrite",
        title=extracted_title,
        content=generated_content,
        kb_id=None,  # No KB for rewrite mode
        style_used=request.settings.get("style"),
        llm_used=llm_model.id,
        prompt_used=refined_prompt,
        cost_usd=total_cost,
        word_count=word_count,
        original_length=len(request.original_text.split()),
        final_length=word_count,
        created_at=datetime.utcnow()
    )
    
    db.add(content_item)
    db.commit()
    db.refresh(content_item)
    
    return ContentGenerateResponse(
        content_item={
            "id": content_item.id,
            "type": content_item.type,
            "title": content_item.title,
            "content": content_item.content,
            "word_count": content_item.word_count,
            "cost_usd": content_item.cost_usd,
            "llm_used": content_item.llm_used,
            "created_at": content_item.created_at.isoformat()
        },
        refined_prompt=refined_prompt if request.refine_prompt else None,
        prompt_refinement_cost=prompt_refinement_cost
    )


# ============================================================================
# PIPELINE 3: KB EXPLORER - Query KB without content generation
# ============================================================================

class KBQueryRequest(BaseModel):
    """Request to query knowledge base."""
    kb_id: str = Field(..., description="Knowledge base ID")
    query: str = Field(..., description="User's query/question")
    llm_model: Optional[str] = Field(None, description="Optional LLM model override")


class KBQueryResponse(BaseModel):
    """Response from KB query."""
    results: str = Field(..., description="Formatted results from KB")
    sources_count: int = Field(..., description="Number of sources found")
    cost_usd: float = Field(0.0, description="Query cost (if any)")


@router.post("/kb/query", response_model=KBQueryResponse)
async def query_knowledge_base(
    request: KBQueryRequest,
    db: Session = Depends(get_session)
):
    """Pipeline 3: KB Explorer - Query RAGFlow KB and return formatted results.
    
    This endpoint:
    - Queries RAGFlow vector store with user's question
    - Returns formatted text results (no LLM generation)
    - Shows source chunks, relevance scores, metadata
    - Use cases: "List top topics", "Find metaphors about X", "Show statistics"
    """
    from ..utils.ragflow import get_ragflow_client
    
    # Get KB
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == request.kb_id).first()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    
    # Check if KB has RAGFlow dataset ID
    if not kb.ragflow_dataset_id:
        raise HTTPException(
            status_code=400, 
            detail=f"Knowledge base '{kb.display_name}' does not have a RAGFlow dataset ID. Please rebuild the KB."
        )
    
    # Query RAGFlow
    ragflow = get_ragflow_client()
    retrieval_result = ragflow.retrieve_chunks(
        dataset_ids=[kb.ragflow_dataset_id],
        question=request.query,
        top_k=10  # Get top 10 relevant chunks
    )
    
    if not retrieval_result:
        raise HTTPException(
            status_code=500,
            detail="Failed to query RAGFlow. Check logs for connection errors."
        )
    
    # Format results for display
    chunks = retrieval_result.get("chunks", [])
    total = retrieval_result.get("total", 0)
    
    if not chunks:
        formatted_results = f"""# Knowledge Base Query Results

**Query:** {request.query}
**Knowledge Base:** {kb.display_name}
**Total Videos:** {kb.total_videos}

## No Results Found

No matching content found in the knowledge base for this query.

Try:
- Using different keywords
- Making your query more specific
- Checking if content has been uploaded to the KB
"""
    else:
        # Build formatted results
        lines = [
            "# Knowledge Base Query Results",
            "",
            f"**Query:** {request.query}",
            f"**Knowledge Base:** {kb.display_name}",
            f"**Total Videos:** {kb.total_videos}",
            f"**Matching Chunks:** {total}",
            "",
            "## Results",
            ""
        ]
        
        for i, chunk in enumerate(chunks, 1):
            similarity = chunk.get("similarity", 0.0)
            content = chunk.get("content", "")
            doc_name = chunk.get("document_keyword", "Unknown")
            
            # Extract video ID from document name if present (format: VIDEO_ID.txt)
            video_id = doc_name.replace(".txt", "") if doc_name.endswith(".txt") else doc_name
            
            lines.append(f"### {i}. {doc_name} (Score: {similarity:.3f})")
            lines.append("")
            lines.append(f"**Content:**")
            lines.append(f"```")
            lines.append(content[:500] + ("..." if len(content) > 500 else ""))  # Truncate long content
            lines.append(f"```")
            lines.append("")
        
        formatted_results = "\n".join(lines)
    
    return KBQueryResponse(
        results=formatted_results,
        sources_count=len(chunks),
        cost_usd=0.0  # KB queries are free (just vector search)
    )


# ============================================================================
# PIPELINE 4: KB CHAT - Conversational KB queries with LLM synthesis
# ============================================================================

class KBChatRequest(BaseModel):
    """Request for KB chat."""
    kb_id: str = Field(..., description="Knowledge base ID")
    question: str = Field(..., description="User's question")
    llm_model_id: Optional[str] = Field(None, description="Optional LLM model override")


class KBChatResponse(BaseModel):
    """Response from KB chat."""
    answer: str = Field(..., description="LLM-synthesized answer")
    sources_count: int = Field(..., description="Number of KB sources used")
    cost_usd: float = Field(..., description="Query cost")


@router.post("/kb/chat", response_model=KBChatResponse)
async def chat_with_knowledge_base(
    request: KBChatRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Pipeline 4: KB Chat (Explore Ideas) - Query KB and synthesize natural language answer.
    
    OPTIMIZED FOR REASONING QUESTIONS (Dec 2025):
    - top_k=30 (broad retrieval - sees more content for reasoning)
    - similarity_threshold=0.1 (permissive - don't miss relevant content)
    - Reasoning-focused system prompt (analyzes, recommends, synthesizes)
    
    This enables questions like:
    - "Which themes would resonate with a 40+ audience?"
    - "What unique angles could I take on forgiveness?"
    - "How should I organize this into a 5-part series?"
    
    Also supports standard factual queries:
    - "What are the topics in this KB?"
    - "Summarize Week 2"
    """
    from ..utils.ragflow import get_ragflow_client
    llm_service = get_llm_service()
    llm_client = get_llm_client()
    
    # DRY: Use shared helper to get RAGFlow dataset ID
    ragflow_dataset_id, kb_name = get_ragflow_dataset_id(request.kb_id, db, user)
    if not ragflow_dataset_id:
        raise HTTPException(
            status_code=400,
            detail="Please select a knowledge base to continue."
        )
    
    # Query RAGFlow for relevant chunks
    # OPTIMIZED: Broad retrieval (top_k=30) enables reasoning over more content
    ragflow = get_ragflow_client()
    retrieval_result, retrieval_error = ragflow.retrieve_chunks_detailed(
        dataset_ids=[ragflow_dataset_id],
        question=request.question,
        top_k=30,  # Broad retrieval - see more content for reasoning questions
        similarity_threshold=0.1,  # Permissive - don't miss relevant content
        vector_similarity_weight=0.5,  # Balanced hybrid search
    )

    # Repair path: code 102 = "You don't own the dataset" (stale dataset id in DB)
    if not retrieval_result and retrieval_error and retrieval_error.get("code") == 102:
        repaired_dataset_id, repair_msg = _try_repair_kb_ragflow_dataset(
            kb_id=request.kb_id,
            db=db,
            ragflow=ragflow,
            user=user,
        )
        if repaired_dataset_id and repaired_dataset_id != ragflow_dataset_id:
            ragflow_dataset_id = repaired_dataset_id
            retrieval_result, retrieval_error = ragflow.retrieve_chunks_detailed(
                dataset_ids=[ragflow_dataset_id],
                question=request.question,
                top_k=30,
                similarity_threshold=0.1,
                vector_similarity_weight=0.5,
            )
            if not retrieval_result:
                raise HTTPException(
                    status_code=502,
                    detail=(
                        f"RAGFlow retrieval failed after KB relink. kb='{kb_name}' "
                        f"dataset_id='{ragflow_dataset_id}'. error={retrieval_error}. repair='{repair_msg}'"
                    ),
                )
        else:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Knowledge base '{kb_name}' is linked to a RAGFlow dataset you don't own. "
                    f"kb_id='{request.kb_id}' dataset_id='{ragflow_dataset_id}'. "
                    f"error={retrieval_error}. repair='{repair_msg}'"
                ),
            )

    if not retrieval_result:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Failed to query RAGFlow for kb='{kb_name}' dataset_id='{ragflow_dataset_id}'. "
                f"error={retrieval_error}"
            ),
        )
    
    chunks = retrieval_result.get("chunks", [])

    # 2-PASS RETRIEVAL (Explore Ideas): for structured references (Week/Module/Lesson/etc)
    # Run an anchor retrieval using the explicit reference, then merge/dedupe.
    # This keeps LLM token cost low (we still slice to optimal_chunks) while improving recall.
    content_ref = needs_kb_context(request.question or "")
    if content_ref and content_ref.get("type") in {"week", "module", "chapter", "lesson", "session"}:
        anchor_phrase = f"{content_ref['type'].capitalize()} {content_ref['number']}"
        anchor_result, anchor_error = ragflow.retrieve_chunks_detailed(
            dataset_ids=[ragflow_dataset_id],
            question=anchor_phrase,
            top_k=30,
            similarity_threshold=0.0,
            vector_similarity_weight=0.5,
            enable_keywords=True,
        )
        if anchor_result and anchor_result.get("chunks"):
            chunks = merge_and_dedupe_chunks(chunks, anchor_result.get("chunks", []))
            logger.info(
                "[KB CHAT] Two-pass retrieval enabled. primary=%s anchor=%s merged=%s phrase=%s",
                len(retrieval_result.get("chunks", []) or []),
                len(anchor_result.get("chunks", []) or []),
                len(chunks),
                anchor_phrase,
            )
        else:
            logger.info(
                "[KB CHAT] Two-pass retrieval skipped (no anchor chunks). phrase=%s error=%s",
                anchor_phrase,
                anchor_error,
            )
    
    # Handle no results
    if not chunks:
        return KBChatResponse(
            answer=f"I couldn't find any relevant information in the '{kb_name}' knowledge base to answer your question. Try rephrasing or asking about different topics.",
            sources_count=0,
            cost_usd=0.0
        )
    
    # COST OPTIMIZATION: Dynamic chunk scaling based on query complexity
    # Simple queries: 5 chunks (~3K tokens) | Complex: 14 chunks (~8K tokens)
    optimal_chunks = get_optimal_chunk_count(query=request.question, mode="chat")

    # Rerank structured-reference queries so exact matches are included before slicing
    if content_ref:
        exact_phrase = f"{content_ref['type'].capitalize()} {content_ref['number']}"
        chunks = rerank_chunks_by_exact_phrase(chunks, exact_phrase)

    # For short/simple queries (typically optimal_chunks=5), also rerank by query terms
    # to avoid losing an explicit match outside the top-N.
    if optimal_chunks <= 6:
        chunks = rerank_chunks_by_query_terms(chunks, request.question or "")
    chunks_for_llm = chunks[:optimal_chunks]
    
    # Build context from chunks
    context_parts = []
    for i, chunk in enumerate(chunks_for_llm, 1):
        content = chunk.get("content", "")
        doc_name = chunk.get("document_keyword", "Unknown")
        similarity = chunk.get("similarity", 0.0)
        
        context_parts.append(f"[Source {i}: {doc_name} (Relevance: {similarity:.2f})]")
        context_parts.append(content)
        context_parts.append("")  # Blank line between sources
    
    kb_context = "\n".join(context_parts)
    
    # Get LLM model - use KB Chat model (Claude Haiku) for quality
    if request.llm_model_id:
        llm_model = llm_service.get_model_by_id(request.llm_model_id)
        if not llm_model:
            raise HTTPException(status_code=400, detail=f"Invalid LLM model: {request.llm_model_id}")
    else:
        # Default to KB Chat model (Claude Haiku 3.5 for quality)
        llm_model = llm_service.get_kb_chat_model()
        if not llm_model:
            raise HTTPException(status_code=500, detail="No KB chat model configured. Check llm_models.json.")
    
    print(f"KB Chat (Explore Ideas) using model: {llm_model.id} ({llm_model.provider})")
    
    # Build prompt for LLM - REASONING-FOCUSED (Dec 2025)
    # This prompt enables reasoning questions, not just factual retrieval
    system_prompt = f"""You are a creative content strategist analyzing the "{kb_name}" knowledge base.

IMPORTANT: The user may ask questions requiring REASONING, ANALYSIS, or RECOMMENDATIONS - not just factual retrieval.

Your job is to:
1. Analyze ALL the provided content holistically
2. Apply your own reasoning and judgment when asked for recommendations
3. Make specific, actionable suggestions with examples from the knowledge base
4. Consider audience demographics, content angles, and creative opportunities

When asked about audience fit, themes, or content strategies:
- Analyze the tone, depth, and themes present in the content
- Apply general knowledge about what resonates with different audiences
- Be specific about WHY certain content would work for certain goals

Guidelines:
- Give clear, organized answers with bullet points or numbered lists
- If recommending specific content, cite which part of the KB it's from
- If the user asks for "top N" items, provide exactly that many with reasoning
- Never say "I don't have information" if the content IS in the context
- Instead, analyze what IS there and draw informed conclusions"""

    user_prompt = f"""Based on the knowledge base content below, please answer this question:

**Question:** {request.question}

**Knowledge Base Content:**
{kb_context}

**Your Answer:**"""

    # Generate answer with LLM
    result = llm_client.generate_content(
        provider=llm_model.provider,
        model_name=llm_model.model_name,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=2000,  # Shorter answers for chat
        temperature=0.7
    )
    
    # Calculate cost
    cost = llm_client.calculate_cost(
        result["input_tokens"],
        result["output_tokens"],
        llm_model.cost_per_1k_input,
        llm_model.cost_per_1k_output
    )
    
    # Log token usage for debugging
    print(f"💰 KB Chat (Explore Ideas) cost breakdown:")
    print(f"   Model: {llm_model.id}")
    print(f"   Input tokens: {result['input_tokens']} @ ${llm_model.cost_per_1k_input}/1K = ${result['input_tokens'] * llm_model.cost_per_1k_input / 1000:.5f}")
    print(f"   Output tokens: {result['output_tokens']} @ ${llm_model.cost_per_1k_output}/1K = ${result['output_tokens'] * llm_model.cost_per_1k_output / 1000:.5f}")
    print(f"   Total cost: ${cost:.5f}")
    
    return KBChatResponse(
        answer=result["content"],
        sources_count=len(chunks_for_llm),
        cost_usd=cost
    )


class SaveChatInsightRequest(BaseModel):
    """Request to save a chat Q&A insight to the knowledge base."""
    kb_id: str  # Knowledge base ID (UUID string)
    question: str  # The user's question
    answer: str  # The AI's answer
    sources_count: Optional[int] = None  # Number of sources used


class SaveChatInsightResponse(BaseModel):
    """Response after saving chat insight to KB."""
    success: bool
    document_id: Optional[str] = None
    document_name: str
    message: str


@router.post("/kb/chat/save", response_model=SaveChatInsightResponse)
async def save_chat_insight_to_kb(
    request: SaveChatInsightRequest,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """Save a valuable chat Q&A insight back to the knowledge base.
    
    This enables a "knowledge feedback loop" where:
    1. User asks a reasoning question ("Which themes for 40+ audience?")
    2. LLM generates insightful analysis
    3. User clicks "Save to KB" to preserve the insight
    4. Future queries can find this cached insight via RAG
    
    The saved document includes:
    - The original question (for semantic matching)
    - The full answer (the insight)
    - Metadata (timestamp, sources, etc.)
    
    TODO: Add admin role check when multi-user: if not is_admin(user): raise HTTPException(403)
    """
    from datetime import datetime
    from ..utils.ragflow import get_ragflow_client
    
    # Get RAGFlow dataset ID for this KB
    ragflow_dataset_id, kb_name = get_ragflow_dataset_id(request.kb_id, db, user)
    if not ragflow_dataset_id:
        raise HTTPException(
            status_code=400,
            detail="Knowledge base not found or has no RAGFlow dataset ID."
        )
    
    # Generate a document name based on the question
    # Truncate question for filename, sanitize
    question_slug = request.question[:50].strip()
    question_slug = "".join(c if c.isalnum() or c in " -_" else "" for c in question_slug)
    question_slug = question_slug.replace(" ", "-").lower()
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")
    document_name = f"insight-{question_slug}-{timestamp}.md"
    
    # Format the document content
    sources_info = f"Sources referenced: {request.sources_count}" if request.sources_count else "Sources: N/A"
    
    document_content = f"""# Knowledge Base Insight
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}

## Question
{request.question}

## Analysis
{request.answer}

## Metadata
- {sources_info}
- Original KB: {kb_name}
- Type: AI-generated insight (Explore Ideas)
"""
    
    # Upload to RAGFlow
    ragflow = get_ragflow_client()
    doc_id = ragflow.upload_document_and_get_id(
        dataset_id=ragflow_dataset_id,
        document_name=document_name,
        content=document_content,
        metadata={
            "type": "ai_insight",
            "question": request.question[:200],  # Truncate for metadata
            "kb_name": kb_name,
            "generated_at": datetime.now().isoformat()
        },
        auto_parse=True  # Trigger parsing immediately
    )
    
    if doc_id:
        print(f"[OK] Saved chat insight to KB '{kb_name}': {document_name} (ID: {doc_id})")
        return SaveChatInsightResponse(
            success=True,
            document_id=doc_id,
            document_name=document_name,
            message=f"Insight saved to '{kb_name}' knowledge base. It will be available for future queries after parsing completes."
        )
    else:
        print(f"[FAIL] Failed to save chat insight to KB '{kb_name}'")
        raise HTTPException(
            status_code=500,
            detail="Failed to save insight to knowledge base. Check RAGFlow connection."
        )


@router.post("/system/reload-blacklist")
async def reload_system_blacklist():
    """Reload avoid terms from voice_style.json (or legacy system_blacklist.json).
    
    Call this endpoint after manually editing voice_style.json avoid_terms.
    """
    prompt_builder = get_prompt_builder()
    prompt_builder.reload_blacklist()
    return {
        "success": True,
        "message": f"Reloaded {len(prompt_builder.system_blacklist)} avoid terms from voice_style.json",
        "terms": prompt_builder.system_blacklist[:25]  # Show first 25
    }
