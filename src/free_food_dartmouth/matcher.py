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
EXPLICIT_FOOD = re.compile(
    r"\b(?:free|complimentary)\s+(?:food|meal|lunch|dinner|breakfast|snacks?|refreshments?)\b|"
    # "meet you down in Streeter basement for food" — food is the draw,
    # not a research topic; likewise "serving up a new snack".
    r"\bfor\s+(?:food|snacks?|refreshments?)\b|"
    # "join ... for some pastries, coffee, and tea" — food is the
    # draw, not a research topic; the "some" keeps this narrower
    # than a bare "for coffee".
    r"\bfor\s+some\s+(?:food|snacks?|refreshments?|pastries|coffee|tea)\b|"
    r"\bserving\s+(?:up\s+)?(?:a\s+new\s+)?(?:food|snacks?|refreshments?)\b|"
    r"\b(?:food|meal|lunch|dinner|breakfast|snacks?|refreshments?)\s+"
    r"(?:will\s+be\s+|is\s+|are\s+)?(?:provided|served|available|included|offered)\b|"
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
EXCLUSIONS = re.compile(
    r"\b(closed for lunch|bring your (?:own )?lunch|brown[ -]bag lunch|"
    r"food will not be provided|no food (?:will be )?(?:provided|served)|"
    r"refreshments will not be served|food systems?|food insecurity|food science|"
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


def match_event(event: EventRecord) -> tuple[str, ...]:
    full_text = " ".join((event.title, event.summary, event.description)).strip()
    category_match = any(category.casefold() == "free food" for category in event.categories)

    if EXCLUSIONS.search(full_text) and not category_match and not EXPLICIT_FOOD.search(full_text):
        return ()

    reasons: list[str] = []
    if category_match:
        reasons.append("Free Food category")
    if EXPLICIT_FOOD.search(full_text):
        reasons.append("explicit food-service wording")
    if FOOD_TERMS.search(event.title):
        reasons.append("food or meal keyword in title")
    elif _nearby_context(event.summary):
        reasons.append("food keyword near service context in summary")
    elif _nearby_context(event.description):
        reasons.append("food keyword near service context")

    return tuple(dict.fromkeys(reasons))
