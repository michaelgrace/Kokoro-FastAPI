"""Text quality analysis utilities."""
import re
from typing import Tuple


def has_good_punctuation(text: str, min_length: int = 100) -> Tuple[bool, dict]:
    """
    Analyze if text has adequate punctuation and capitalization.
    
    Args:
        text: The text to analyze
        min_length: Minimum text length to perform analysis (default: 100 chars)
        
    Returns:
        Tuple of (has_good_quality, metrics_dict)
        
    Metrics include:
        - has_capitals: Proper capitalization present
        - has_periods: Sentence endings present
        - has_commas: Clause separation present
        - capital_ratio: Percentage of uppercase letters
        - period_ratio: Periods per 100 characters
        - comma_ratio: Commas per 100 characters
    """
    if not text or len(text) < min_length:
        return False, {"reason": "text_too_short", "length": len(text) if text else 0}
    
    # Count punctuation marks
    capitals = sum(1 for c in text if c.isupper())
    periods = text.count('.')
    commas = text.count(',')
    question_marks = text.count('?')
    exclamations = text.count('!')
    
    # Calculate ratios
    text_len = len(text)
    capital_ratio = capitals / text_len
    period_ratio = (periods * 100) / text_len
    comma_ratio = (commas * 100) / text_len
    sentence_endings = periods + question_marks + exclamations
    sentence_ending_ratio = (sentence_endings * 100) / text_len
    
    # Metrics dictionary
    metrics = {
        "length": text_len,
        "capitals": capitals,
        "periods": periods,
        "commas": commas,
        "question_marks": question_marks,
        "exclamations": exclamations,
        "capital_ratio": round(capital_ratio, 4),
        "period_ratio": round(period_ratio, 4),
        "comma_ratio": round(comma_ratio, 4),
        "sentence_ending_ratio": round(sentence_ending_ratio, 4),
    }
    
    # Quality thresholds (tuned based on typical well-punctuated text)
    has_capitals = capital_ratio > 0.015  # At least 1.5% uppercase (sentence starts, names, etc.)
    has_sentence_endings = sentence_ending_ratio > 0.3  # At least 3 sentence endings per 1000 chars
    has_commas = comma_ratio > 0.15  # At least 1.5 commas per 1000 chars
    
    # Check for sentence structure
    sentences = re.split(r'[.!?]+', text)
    avg_sentence_length = sum(len(s.strip()) for s in sentences if s.strip()) / max(len([s for s in sentences if s.strip()]), 1)
    reasonable_sentence_length = 20 < avg_sentence_length < 200
    
    metrics["avg_sentence_length"] = round(avg_sentence_length, 1)
    metrics["has_capitals"] = has_capitals
    metrics["has_sentence_endings"] = has_sentence_endings
    metrics["has_commas"] = has_commas
    metrics["reasonable_sentence_length"] = reasonable_sentence_length
    
    # Overall quality assessment
    quality_score = sum([
        has_capitals,
        has_sentence_endings,
        has_commas,
        reasonable_sentence_length
    ])
    
    metrics["quality_score"] = quality_score
    
    # Require at least 3 out of 4 quality indicators
    has_good_quality = quality_score >= 3
    
    return has_good_quality, metrics


def estimate_punctuation_cost(text: str, model: str = "gpt-3.5-turbo") -> dict:
    """
    Estimate OpenAI API cost for punctuating text.
    
    Args:
        text: Text to be punctuated
        model: OpenAI model to use
        
    Returns:
        Dictionary with token estimates and cost
    """
    # Rough estimation: 1 token ≈ 4 characters
    input_tokens = len(text) / 4
    # Assume output is similar length (punctuation doesn't add much text)
    output_tokens = input_tokens * 1.1  # 10% overhead for added punctuation
    
    # Pricing (as of 2025)
    if model == "gpt-3.5-turbo":
        input_price_per_1k = 0.0005  # $0.50 per 1M tokens = $0.0005 per 1K
        output_price_per_1k = 0.0015  # $1.50 per 1M tokens = $0.0015 per 1K
    elif model == "gpt-4":
        input_price_per_1k = 0.03
        output_price_per_1k = 0.06
    else:
        input_price_per_1k = 0.001
        output_price_per_1k = 0.002
    
    input_cost = (input_tokens / 1000) * input_price_per_1k
    output_cost = (output_tokens / 1000) * output_price_per_1k
    total_cost = input_cost + output_cost
    
    return {
        "text_length": len(text),
        "estimated_input_tokens": int(input_tokens),
        "estimated_output_tokens": int(output_tokens),
        "estimated_total_tokens": int(input_tokens + output_tokens),
        "input_cost_usd": round(input_cost, 6),
        "output_cost_usd": round(output_cost, 6),
        "total_cost_usd": round(total_cost, 6),
        "model": model,
    }
