from __future__ import annotations

import re

from free_food_dartmouth.models import EventRecord

FOOD_TERMS = re.compile(
    r"\b(food|meal|bbq|barbecue|cookout|lunch|dinner|breakfast|brunch|pizza|snacks?|"
    r"dessert|ice cream|cake|cookies?|pies?|candy|chocolate|cocoa|coffee|tea|drinks?|beverage|"
    r"beer|wine|cocktails?|mocktails?|refreshments?|popcorn|dole whip|"
    r"waffles?|pastr(?:y|ies)|doughnuts?|donuts?|bagels?)\b",
    re.IGNORECASE,
)
_SERVICE_ITEM = r"(?:food|meal|lunch|dinner|breakfast|snacks?|refreshments?)"
_SERVICE_VERB = r"(?:provided|served|available|included|offered)"
EXPLICIT_FOOD = re.compile(
    rf"\b(?:free|complimentary)\s+{_SERVICE_ITEM}\b|"
    # "meet you down in Streeter basement for food" — food is the draw,
    # not a research topic; likewise "serving up a new snack".
    r"\bfor\s+(?:food|snacks?|refreshments?)\b|"
    # "join ... for some pastries, coffee, and tea" — food is the
    # draw, not a research topic; the "some" keeps this narrower
    # than a bare "for coffee".
    r"\bfor\s+some\s+(?:food|snacks?|refreshments?|pastries|coffee|tea)\b|"
    r"\bserving\s+(?:up\s+)?(?:a\s+new\s+)?(?:food|snacks?|refreshments?)\b|"
    rf"\b{_SERVICE_ITEM}\s+(?:will\s+be\s+|is\s+|are\s+)?{_SERVICE_VERB}\b|"
    r"\bcatered\s+(?:food|meal|lunch|dinner|breakfast)\b|"
    # "Wed Dec 2, 9:30 am -12:30 pm (with lunch at noon)" — the meal
    # is part of the event, not a break or a BYO note.
    r"\bwith\s+(?:lunch|dinner|breakfast|brunch|refreshments?|snacks?|food|meal)\b|"
    r"\b(?:light\s+lunch|lunch\s+will\s+be\s+provided|pizza\s+(?:will\s+be\s+)?provided|"
    r"reception\s+(?:immediately\s+)?following|join\s+us\s+for\s+(?:lunch|dinner|breakfast|"
    r"brunch|pizza|refreshments)|(?:lunch|dinner|breakfast|brunch)\s+(?:and\s+)?"
    r"(?:screening|seminar|talk|workshop|meeting|lecture|session|event|discussion|conversation))\b",
    re.IGNORECASE,
)
SERVICE_CONTEXT = re.compile(
    r"\b(provid(?:e|ed|ing)|served|serving|available|complimentary|free|"
    r"first[- ]come|while supplies last|included|offered|on hand|catered|"
    r"join(?:ing)? us(?: for)?|enjoy|reception|social|mixer|there will be|"
    r"we(?:'|\u2019)ll have|for (?:attendees|participants|guests)|host(?:ed|ing)?|"
    r"followed by|complete with)\b",
    re.IGNORECASE,
)
NEGATED_SERVICE = re.compile(
    rf"\b(?:no\s+(?:(?:free|complimentary)\s+)?{_SERVICE_ITEM}\s+"
    rf"(?:(?:will\s+be|is|are)\s+)?|"
    rf"{_SERVICE_ITEM}\s+(?:will\s+not\s+be|won['\u2019]t\s+be|"
    rf"is\s+not|are\s+not|isn['\u2019]t|aren['\u2019]t)\s+){_SERVICE_VERB}\b|"
    # A standalone disclaimer is also a denial, not an offer. Require a
    # punctuation/field boundary so "No food waste" remains a separate phrase.
    rf"\bno\s+(?:(?:free|complimentary)\s+)?{_SERVICE_ITEM}\b(?=[ \t]*(?:[.!?;\n]|$))",
    re.IGNORECASE,
)
EXCLUSIONS = re.compile(
    r"\b(closed for lunch|bring your (?:own )?lunch|brown[ -]bag lunch|"
    r"food systems?|food insecurity|food science|"
    r"dietary research|nutrition research)\b",
    re.IGNORECASE,
)


def _nearby_context(text: str) -> bool:
    for food_match in FOOD_TERMS.finditer(text):
        start = max(0, food_match.start() - 90)
        end = min(len(text), food_match.end() + 90)
        if SERVICE_CONTEXT.search(text[start:end]):
            return True
    return False


def _negated_words(text: str) -> re.Pattern[str]:
    """Meal words that no longer count as evidence, given what the text rules out."""
    items = {
        item.casefold().rstrip("s")
        for negation in NEGATED_SERVICE.finditer(text)
        for item in re.findall(rf"\b{_SERVICE_ITEM}\b", negation.group(0), re.IGNORECASE)
    }
    # "No food" or "no meal" rules out every generic meal word. "No lunch" rules out only lunch.
    words = (
        rf"(?:{_SERVICE_ITEM}|brunch)"
        if items & {"food", "meal"}
        else rf"(?:{'|'.join(sorted(items))})s?"
    )
    return re.compile(rf"\b{words}\b", re.IGNORECASE)


def match_event(event: EventRecord) -> tuple[str, ...]:
    full_text = "\n".join((event.title, event.summary, event.description)).strip()
    category_match = any(category.casefold() == "free food" for category in event.categories)

    # "No food served" contains "food served". Only an independent offer
    # may override an exclusion. Keep a boundary between the remaining words.
    positive_text, negations = NEGATED_SERVICE.subn(".", full_text)
    explicit = EXPLICIT_FOOD.search(positive_text)
    if not category_match and not explicit and EXCLUSIONS.search(full_text):
        return ()

    reasons: list[str] = []
    if category_match:
        reasons.append("Free Food category")
    if explicit:
        reasons.append("explicit food-service wording")
    title, summary, description = event.title, event.summary, event.description
    if negations:
        negated_words = _negated_words(full_text)
        title, summary, description = (
            negated_words.sub(".", NEGATED_SERVICE.sub(".", field))
            for field in (title, summary, description)
        )
    if FOOD_TERMS.search(title):
        reasons.append("food or meal keyword in title")
    elif _nearby_context(summary):
        reasons.append("food keyword near service context in summary")
    elif _nearby_context(description):
        reasons.append("food keyword near service context")

    return tuple(dict.fromkeys(reasons))
