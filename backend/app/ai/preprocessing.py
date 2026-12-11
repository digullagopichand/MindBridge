import re
import string
from typing import List


STOP_WORDS = {
    "i", "me", "my", "myself", "we", "our", "you", "your", "he", "she", "it",
    "they", "them", "this", "that", "am", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "a", "an",
    "the", "and", "but", "if", "or", "because", "as", "until", "while", "of",
    "at", "by", "for", "with", "about", "into", "through", "to", "from", "in",
    "out", "on", "off", "over", "under", "again", "then", "once", "here",
    "there", "when", "where", "why", "how", "all", "any", "both", "each",
    "more", "most", "other", "some", "such", "no", "nor", "not", "only",
    "so", "than", "too", "very", "can", "will", "just", "should", "now",
    "im", "ive", "dont", "cant", "could", "would", "really", "feeling", "feel",
}


def preprocess_text(text: str) -> dict:
    """Normalize text, remove punctuation, and produce tokens and bigrams."""
    if not text:
        return {"normalized": "", "tokens": [], "bigrams": []}

    normalized = text.lower().strip()
    normalized = re.sub(r"['’]", "", normalized)
    cleaned = re.sub(rf"[{re.escape(string.punctuation)}]", " ", normalized)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    raw_tokens = cleaned.split()
    tokens: List[str] = [t for t in raw_tokens if t not in STOP_WORDS and len(t) > 1]
    bigrams: List[str] = [
        f"{raw_tokens[i]} {raw_tokens[i + 1]}" for i in range(len(raw_tokens) - 1)
    ]
    return {
        "normalized": cleaned,
        "tokens": tokens,
        "bigrams": bigrams,
    }
