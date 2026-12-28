"""Simple heuristic text analysis for INDEPENDENTLY SOURCED, consented test
data only. Never call this on Telegram-collected content (see compliance doc).
This is a teaching baseline, not a production classifier.
"""
_KEYWORDS = {
    "non_consensual_sharing": ["without consent", "share her", "share his", "leaked", "private photos"],
    "harassment": ["harass", "stalk", "threaten", "ruin your life"],
    "doxxing": ["home address", "phone number is", "dox", "address is"],
}


def analyze_text(text):
    lowered = (text or "").lower()
    labels, matched = [], []
    for label, words in _KEYWORDS.items():
        hits = [w for w in words if w in lowered]
        if hits:
            labels.append(label)
            matched.extend(hits)
    if len(matched) >= 2:
        level = "high"
    elif matched:
        level = "medium"
    else:
        level = "low"
    return {
        "risk_level": level,
        "labels": labels,
        "matched_keywords": matched,
        "explanation": "Heuristic baseline for permitted test datasets. Human review required.",
    }
