"""Small, explainable catalog of business concepts used by the demo."""
import re

ALIASES = {
    "food_delivery": ("deliveries", "delivery", "food delivery", "takeout"),
    "online_shopping": ("e-commerce", "online shopping", "online orders"),
    "promotion": ("offer", "discount", "off", "sale", "deal", "promo"),
    "payments": ("upi", "cashback", "card payment", "checkout"),
    "automotive": ("motorcycle", "scooter", "vehicle", "motorbike"),
    "launch": ("launch", "unveils", "release"),
}
PATTERNS = {
    concept: re.compile(r"\b(?:" + "|".join(map(re.escape, terms)) + r")\b", re.I)
    for concept, terms in ALIASES.items()
}


def classify(text):
    return {concept for concept, pattern in PATTERNS.items() if pattern.search(text)}


def rank(text, subscriptions):
    """Accept subscriptions whose complete concept set is present in the post."""
    concepts = classify(text)
    matches = {}
    for subscription in subscriptions:
        required = set(subscription["topics"].split(","))
        if required <= concepts:
            matches.setdefault(subscription["agent_id"], []).append(
                {"subscription": subscription["label"], "matched_topics": sorted(required)}
            )
    ranked = sorted(
        matches.items(),
        key=lambda item: (-max(len(match["matched_topics"]) for match in item[1]), item[0]),
    )
    return sorted(concepts), ranked[:5]
