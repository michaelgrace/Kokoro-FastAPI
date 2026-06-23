"""Prompt Builder Service - Convert settings into optimized content generation prompts."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from sqlalchemy.orm import Session

from ..utils.admin_config import resolve_admin_config_path


class PromptBuilder:
    """Build content generation prompts from user settings and templates."""
    
    def __init__(self):
        self.system_blacklist = self._load_system_blacklist()
        self.system_styles = self._get_system_styles()
    
    def _load_system_blacklist(self) -> list[str]:
        """Load system blacklist terms from voice_style.json (consolidated source).
        
        Falls back to system_blacklist.json for backwards compatibility.
        """
        # Primary source: voice_style.json (consolidated)
        voice_style_path = resolve_admin_config_path("voice_style.json")
        try:
            with open(voice_style_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                avoid_terms = data.get('avoid_terms', [])
                # Handle both simple array and legacy nested structure
                if isinstance(avoid_terms, list):
                    if avoid_terms and isinstance(avoid_terms[0], str):
                        # New simple format: ["delve", "realm", ...]
                        return [term.lower() for term in avoid_terms]
                    elif avoid_terms and isinstance(avoid_terms[0], dict):
                        # Legacy format: [{"term": "delve", "reason": "..."}]
                        return [item['term'].lower() for item in avoid_terms]
                elif isinstance(avoid_terms, dict):
                    # Old nested format: {"terms": [...]}
                    terms = avoid_terms.get('terms', [])
                    return [item['term'].lower() for item in terms]
                return []
        except Exception as e:
            print(f"Warning: Could not load voice_style.json avoid_terms: {e}")
        
        # Fallback: legacy system_blacklist.json
        config_path = resolve_admin_config_path("system_blacklist.json")
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [item['term'].lower() for item in data['blacklist']]
        except Exception as e:
            print(f"Warning: Could not load system blacklist: {e}")
            return []
    
    def reload_blacklist(self):
        """Reload system blacklist from disk (for changes made externally)."""
        self.system_blacklist = self._load_system_blacklist()
        print(f"🔄 Reloaded system blacklist: {len(self.system_blacklist)} terms")
    
    def _get_system_styles(self) -> dict[str, str]:
        """Get system style templates."""
        return {
            "professional": (
                "Write in a professional, authoritative tone suitable for business audiences. "
                "Use clear, concise language with well-structured paragraphs. "
                "Focus on credibility and expertise."
            ),
            "storytelling": (
                "Write in an engaging storytelling style that captures attention. "
                "Use narrative techniques, vivid examples, and emotional connection. "
                "Structure content with clear beginning, middle, and end."
            ),
            "educational": (
                "Write in a clear, instructional tone for learners. "
                "Break down complex concepts step-by-step. "
                "Use examples and analogies to aid understanding."
            ),
            "conversational": (
                "Write in a conversational tone as if talking to a friend. "
                "Use contractions, questions, and personal touches. "
                "Keep language accessible and relatable."
            ),
            "persuasive": (
                "Write in a compelling, persuasive style to convince readers. "
                "Use strong arguments, evidence, and calls to action. "
                "Build credibility while addressing objections."
            )
        }
    
    def get_merged_blacklist(self, db: Session, user_id: str = "default") -> list[str]:
        """Get combined system + user blacklist terms."""
        from ..models import UserBlacklist
        
        # Start with system blacklist
        merged = self.system_blacklist.copy()
        
        # Add user custom terms
        user_terms = db.query(UserBlacklist).filter(
            UserBlacklist.user_id == user_id
        ).all()
        
        for item in user_terms:
            term_lower = item.term.lower()
            if term_lower not in merged:
                merged.append(term_lower)
        
        return merged
    
    def get_style_prompt(
        self, 
        db: Session, 
        style_name: str,
        user_id: str = "default"
    ) -> str:
        """Get style prompt (system or custom)."""
        from ..models import UserStyle
        
        # Check if it's a custom style (starts with "Custom:")
        if style_name.startswith("Custom:"):
            # Extract custom style name
            custom_name = style_name.replace("Custom:", "").strip()
            
            # Look up user's custom style
            custom_style = db.query(UserStyle).filter(
                UserStyle.user_id == user_id,
                UserStyle.name == custom_name
            ).first()
            
            if custom_style:
                return custom_style.prompt_template
            else:
                # Fallback to professional if custom not found
                return self.system_styles["professional"]
        
        # System style
        style_key = style_name.lower()
        return self.system_styles.get(style_key, self.system_styles["professional"])
    
    def format_audience_instruction(self, audience_level: str) -> str:
        """Convert audience level to writing instruction."""
        instructions = {
            "beginner": (
                "Write for complete beginners with no prior knowledge. "
                "Define all terms, avoid jargon, and use simple explanations with examples."
            ),
            "intermediate": (
                "Write for intermediate readers with basic understanding. "
                "Balance detail with accessibility, explain advanced concepts clearly."
            ),
            "advanced": (
                "Write for advanced audiences with strong background knowledge. "
                "Use technical terminology appropriately, focus on depth and nuance."
            ),
            "expert": (
                "Write for expert-level professionals in the field. "
                "Assume deep knowledge, focus on cutting-edge insights and implications."
            )
        }
        return instructions.get(audience_level.lower(), instructions["intermediate"])
    
    def build_content_prompt(
        self,
        db: Session,
        settings: dict[str, Any],
        kb_context: str,
        user_id: str = "default"
    ) -> str:
        """Build complete content generation prompt from settings and KB context.
        
        Args:
            db: Database session
            settings: User content settings
            kb_context: RAGFlow retrieved context from knowledge base
            user_id: User identifier
            
        Returns:
            Complete prompt ready for LLM content generation
        """
        # Extract settings with fallbacks
        output_format = settings.get("format", "Single Script")
        audience = settings.get("audience_level", "Plain & Simple Language")
        duration = settings.get("duration", settings.get("target_length", 7))  # Support both keys
        tone = settings.get("tone", "")  # NO DEFAULT - user must select (or empty for neutral)
        frameworks = settings.get("frameworks", [])
        
        # Interpret audience level as language simplicity directive
        if "plain" in audience.lower() or "simple" in audience.lower() or "clear" in audience.lower():
            language_guidance = """LANGUAGE REQUIREMENT: Use clear, simple, everyday language throughout.
- NO jargon or technical terms unless absolutely necessary (then explain them simply)
- NO fancy vocabulary or complex words when simple ones work
- Write like you're talking to a smart friend, not writing an academic paper
- Think: Would my non-expert friend understand this without googling?"""
        elif "college" in audience.lower() or "advanced" in audience.lower():
            language_guidance = "LANGUAGE REQUIREMENT: More sophisticated vocabulary and in-depth technical concepts are appropriate for this educated audience."
        else:
            language_guidance = f"LANGUAGE REQUIREMENT: Adjust language complexity to match {audience}."
        
        # Get components
        blacklist = self.get_merged_blacklist(db, user_id)
        
        # Build blacklist instruction
        blacklist_text = ""
        if blacklist:
            terms_list = ", ".join(f"'{term}'" for term in blacklist[:10])
            if len(blacklist) > 10:
                terms_list += f" and {len(blacklist) - 10} more terms"
            blacklist_text = f"\n\nAVOID these overused terms: {terms_list}. Use fresh, specific language instead."
        
        # Calculate approximate word count (150 words per minute for speaking)
        target_words = duration * 150
        
        # Build framework instruction
        framework_instruction = ""
        if frameworks and len(frameworks) > 0:
            framework_list = ", ".join(frameworks)
            framework_instruction = f"\nCONTENT FRAMEWORKS: Use {framework_list} structure to organize the content."
        
        # Build format instruction
        format_instruction = ""
        if "3-Part" in output_format or "Three-Part" in output_format or "Multi-Part" in output_format:
            format_instruction = "This is part of a multi-part series. Structure accordingly with clear episode framing."
        else:
            format_instruction = "This is a SINGLE, STANDALONE script. Do NOT structure it as a series or multiple parts."
        
        # Build tone instruction ONLY if user selected a tone
        tone_requirement = ""
        tone_guidance = ""
        if tone:
            tone_requirement = f"- Tone: {tone}"
            if tone.lower() == "conversational":
                tone_guidance = "\nTONE GUIDANCE:\nWrite in a conversational style - like you're sharing insights with a friend. Be warm, engaging, and approachable."
            elif tone.lower() == "professional":
                tone_guidance = "\nTONE GUIDANCE:\nWrite in a professional, clear, and direct style. Be authoritative yet accessible."
            else:
                tone_guidance = f"\nTONE GUIDANCE:\nWrite in a {tone} style."
        
        # Construct final prompt with STRICT constraints
        prompt = f"""You are an expert content creator. Generate a compelling script based on the knowledge base context below.

CRITICAL OUTPUT REQUIREMENTS (DO NOT DEVIATE):
- Format: {output_format}
- Duration: EXACTLY {duration} minutes of speaking time
- Target Word Count: Approximately {target_words} words (150 words/minute)
{tone_requirement}
{format_instruction}
{framework_instruction}

{language_guidance}

STRUCTURE REQUIREMENTS:
1. HOOK (30-60 seconds): Start with an attention-grabbing opening that creates curiosity
2. MAIN CONTENT: Deliver value through clear, engaging content with examples
3. CONCLUSION: End with a memorable summary and call-to-action{blacklist_text}
{tone_guidance}

KNOWLEDGE BASE CONTEXT:
{kb_context}

Generate the complete script now, strictly following the {duration}-minute duration and {output_format} format specified above."""

        return prompt
    
    def build_format_prompt(
        self,
        db: Session,
        settings: dict[str, Any],
        original_content: str,
        user_id: str = "default"
    ) -> str:
        """Build formatting prompt - cleans up text WITHOUT changing content.
        
        Feature A: Format/Organize
        - Fix grammar and punctuation
        - Add proper paragraph structure
        - Optionally add headings
        - Preserve the user's original words and voice
        - Do NOT rewrite, expand, or change meaning
        
        Args:
            db: Database session
            settings: Format settings (structure_enhancements, etc.)
            original_content: The messy text to format
            user_id: User identifier
            
        Returns:
            Prompt for formatting (not rewriting)
        """
        # Extract formatting options
        structure_enhancements = settings.get("structure_enhancements", [])
        
        # Build formatting instructions based on selected options
        format_instructions = []
        
        if "Fix grammar" in structure_enhancements or not structure_enhancements:
            format_instructions.append("- Fix all grammar, spelling, and punctuation errors")
        
        if "Paragraph structure" in structure_enhancements or not structure_enhancements:
            format_instructions.append("- Organize into clear, logical paragraphs")
            format_instructions.append("- Add paragraph breaks where topics shift")
        
        if "Format with headings" in structure_enhancements:
            format_instructions.append("- Add clear section headings where appropriate")
            format_instructions.append("- Use markdown format for headings (## for main sections)")
        
        if "Organize my thoughts" in structure_enhancements:
            format_instructions.append("- Reorder sentences if needed for better logical flow")
            format_instructions.append("- Group related ideas together")
        
        format_list = "\n".join(format_instructions) if format_instructions else "- Fix grammar and organize into paragraphs"
        
        prompt = f"""You are a text formatter. Your job is to CLEAN UP the text below, NOT rewrite it.

CRITICAL RULES:
1. Keep the EXACT same words and phrases - do not substitute synonyms
2. Keep the SAME length - do not add or remove content
3. Keep the author's voice and style - this is THEIR writing
4. Only fix formatting issues, not content

FORMATTING TASKS:
{format_list}

ORIGINAL TEXT:
{original_content}

OUTPUT:
Return the formatted text. Same words, same meaning, just properly organized and corrected."""

        return prompt
    
    def build_creative_rewrite_prompt(
        self,
        db: Session,
        settings: dict[str, Any],
        original_content: str,
        user_instructions: str = "",
        user_id: str = "default"
    ) -> str:
        """Build creative rewrite prompt - transforms content while keeping core message.
        
        Feature B: Creative Rewrite (future)
        - Change story/metaphor but keep lesson
        - Rewrite in different style
        - Requires user instructions for what to change
        
        Args:
            db: Database session
            settings: User content settings
            original_content: The script to creatively rewrite
            user_instructions: What the user wants changed (e.g., "change the metaphor")
            user_id: User identifier
            
        Returns:
            Complete prompt ready for creative rewriting
        """
        # Extract settings
        style = settings.get("style", "Professional")
        audience = settings.get("audience_level", "Intermediate")
        target_length = settings.get("target_length", 5)  # minutes
        
        # Get components
        style_prompt = self.get_style_prompt(db, style, user_id)
        audience_instruction = self.format_audience_instruction(audience)
        blacklist = self.get_merged_blacklist(db, user_id)
        
        # Build blacklist instruction
        blacklist_text = ""
        if blacklist:
            terms_list = ", ".join(f"'{term}'" for term in blacklist[:10])
            if len(blacklist) > 10:
                terms_list += f" and {len(blacklist) - 10} more terms"
            blacklist_text = f"\n\nAVOID these overused terms: {terms_list}. Use fresh, specific language instead."
        
        # Calculate approximate word count
        target_words = target_length * 150
        
        # User instructions (from prompt refiner or direct input)
        user_guidance = ""
        if user_instructions:
            user_guidance = f"\n\nUSER'S REWRITE INSTRUCTIONS:\n{user_instructions}"
        
        # Construct creative rewrite prompt
        prompt = f"""You are an expert content creator. Creatively rewrite the script below according to these requirements:

STYLE:
{style_prompt}

AUDIENCE:
{audience_instruction}

TARGET LENGTH:
Approximately {target_words} words ({target_length} minutes of speaking time).{blacklist_text}{user_guidance}

REWRITE GOALS:
1. Maintain the core MESSAGE and LESSON from the original
2. You MAY change stories, examples, and metaphors
3. Apply the specified style and audience level
4. Make it fresh and engaging while preserving meaning

ORIGINAL SCRIPT:
{original_content}

Provide the complete rewritten script now, following all guidelines above."""

        return prompt
    
    # Keep old method for backwards compatibility (calls format_prompt now)
    def build_rewrite_prompt(
        self,
        db: Session,
        settings: dict[str, Any],
        original_content: str,
        user_id: str = "default"
    ) -> str:
        """Backwards compatible - now calls build_format_prompt for Feature A."""
        return self.build_format_prompt(db, settings, original_content, user_id)


# Singleton instance
_prompt_builder: PromptBuilder | None = None


def get_prompt_builder() -> PromptBuilder:
    """Get singleton PromptBuilder instance."""
    global _prompt_builder
    if _prompt_builder is None:
        _prompt_builder = PromptBuilder()
    return _prompt_builder
