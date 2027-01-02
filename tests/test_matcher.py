from datetime import datetime, timedelta

from free_food_dartmouth.matcher import match_event
from free_food_dartmouth.models import EventRecord
from free_food_dartmouth.utils import EASTERN


def event(
    title: str,
    description: str = "",
    categories: tuple[str, ...] = (),
    summary: str = "",
) -> EventRecord:
    start = datetime(2026, 7, 9, 12, tzinfo=EASTERN)
    return EventRecord(
        title,
        start,
        start + timedelta(hours=1),
        description,
        summary=summary,
        categories=categories,
    )


def test_free_food_category_always_matches() -> None:
    assert "Free Food category" in match_event(event("Lecture", categories=("Free Food",)))


def test_explicit_food_service_matches() -> None:
    assert match_event(event("Seminar", "A light lunch will be provided first-come, first-served."))


def test_food_in_title_matches() -> None:
    assert match_event(event("Pizza Retreat"))


def test_food_topic_and_bring_your_own_are_excluded() -> None:
    assert not match_event(event("Food Systems Research Seminar", "Bring your lunch."))
    assert not match_event(
        event("Nutrition Research", "Dietary research methods and food science.")
    )


def test_explicit_provision_overrides_generic_exclusion() -> None:
    assert match_event(event("Food Systems Talk", "A complimentary lunch will be provided."))


def test_food_subject_without_service_context_does_not_match() -> None:
    assert not match_event(
        event(
            "Public Figure",
            summary="A show about babyccinos, a drink you won't be able to forget.",
        )
    )


def test_food_in_summary_with_service_context_matches() -> None:
    assert match_event(
        event(
            "Community Gathering",
            summary="Pizza and snacks will be available for attendees.",
        )
    )


def test_common_event_service_phrases_match() -> None:
    assert match_event(event("Documentary", summary="Join colleagues for a lunch screening."))
    assert match_event(event("Community Walk", "Followed by a coffee or tea break at Ramekin."))
    assert match_event(event("Celebration", "We are hosting a meal for students."))
    assert match_event(event("Festival", "Complete with local food trucks and Kona Ice."))


def test_allen_house_snack_and_food_break_match() -> None:
    # Regression test for Allen House Groups events that the published
    # feed missed entirely: "serving up a new snack" and "for food".
    assert match_event(
        event(
            "Bites in Bisco",
            "We'll be in Bisco lounge every week serving up a new snack-- just for you.",
        )
    )
    assert match_event(
        event(
            "Sundays in Streeter",
            "meet you down in Streeter basement for food and a break from studying :)",
        )
    )


def test_dinner_and_discussion_matches() -> None:
    # South House dinner-and-discussion events (Risam, Chuck Sams)
    # only match once their own descriptions are parsed; the old
    # shifted descriptions matched by borrowing the next event's text.
    assert match_event(
        event(
            "SxSH: Data, Power, and Inequality: A Conversation with Prof. Roopika Risam",
            "Join South and East Wheelock Houses for a dinner and discussion "
            "with Prof. Roopika Risam.",
        )
    )
    assert match_event(
        event(
            "Being a Public Advocate for the Earth: An Evening with Chuck Sams",
            "Join South and School Houses for a dinner and discussion with Chuck Sams.",
        )
    )


def test_for_some_pastries_coffee_tea_matches() -> None:
    # South House International Student Appreciation (Week 7):
    # "for some pastries, coffee, and tea" has no service-context
    # word like "served" nearby, so it needs the explicit pattern.
    assert match_event(
        event(
            "International Student Appreciation",
            "Please join the House Communities for some pastries, coffee, "
            "and tea in recognition of international education week.",
        )
    )


def test_school_house_waffles_and_pastries_are_food_matches() -> None:
    assert match_event(event("Waffle Wellness Study Break"))
    assert match_event(event("School Grounds - Free coffee & pastries"))


def test_provide_and_joining_us_and_on_hand_are_service_context() -> None:
    # Regression tests for the Nov 22, 2026 audit: four events the
    # published feed missed because their food-service wording did not
    # match any SERVICE_CONTEXT term.
    # Guarini "Snow Globe Making" (Dec 3): "we will provide ...
    # hot chocolate and other refreshments" — "provide" (present
    # tense) was not covered, only "provided".
    assert match_event(
        event(
            "Snow Globe Making",
            "Join your Guarini peers for a cozy winter craft! We will provide "
            "all the supplies to make a snow globe along with some hot "
            "chocolate and other refreshments.",
        )
    )
    # DCAL "Grading Co-Work Café 2" (Nov 30): "snacks and caffeine
    # on hand" — "on hand" was not a service-context term.
    assert match_event(
        event(
            "Grading Co-Work Café 2",
            "Get your grading done in the company of others doing the same, "
            "and with the necessary supports of snacks and caffeine on hand.",
        )
    )
    # DCAL "Course Design Co-Work Café 1/2" (Dec 2, Dec 8): "joining
    # us in DCAL (with the good snacks ...)" — only "join us for"
    # was covered, not "joining us".
    assert match_event(
        event(
            "Course Design Co-Work Café 1",
            "Find camaraderie and accountability among colleagues preparing "
            "winter courses and syllabi by joining us in DCAL (with the "
            "good snacks, natural light, and espresso machine) for an "
            "afternoon course design co-work café!",
        )
    )


def test_with_meal_phrasing_is_explicit_food_service() -> None:
    # Regression test for the Nov 29, 2026 audit: the published feed
    # missed this event because "(with lunch at noon)" matched no
    # EXPLICIT_FOOD wording and no SERVICE_CONTEXT term fell within
    # 90 characters of "lunch".
    # DCAL "Foundations of GenAI for Teaching" (Dec 2): "Wed Dec 2,
    # 9:30 am -12:30 pm (with lunch at noon), on campus."
    assert match_event(
        event(
            "Foundations of GenAI for Teaching",
            "Join us for a half-day workshop designed for instructors who "
            "would like to have a foundation in AI but have little or no "
            "experience using AI tools themselves. Wed Dec 2, 9:30 am "
            "-12:30 pm (with lunch at noon), on campus.",
        )
    )
    # A meal mentioned only as a break or a bring-your-own note still
    # does not match.
    assert not match_event(
        event(
            "Morning Writing Retreat",
            "We will break for lunch at noon; please bring your own lunch or buy one nearby.",
        )
    )


def test_cocoa_in_title_matches() -> None:
    # Regression test for the Dec 6, 2026 audit: the published feed
    # missed this event because "cocoa" was not a FOOD_TERM, while the
    # sibling event "Cocoa, Cookies and Connection" (Dec 16) matched
    # on "cookies" alone. Student Life "Cocoa and Crafts!" (Dec 8,
    # 1:00-3:30 PM, Collis 211 per the flyer; FREE) serves hot cocoa
    # with a crafts social — the same kind of event.
    assert match_event(event("Cocoa and Crafts!"))


def test_negated_service_is_not_an_offer() -> None:
    for wording in (
        "No food served.",
        "No food will be provided.",
        "NO FOOD PROVIDED",
        "No food will be served.",
        "No food\nwill be provided.",
        "Food will not be provided.",
        "Refreshments will not be served.",
        "No lunch is available.",
        "No free food will be provided.",
        "No free food.",
        "No free food",
        "Lunch won't be provided.",
        "Refreshments aren\u2019t available.",
        "No complimentary lunch is available.",
        "Lunch isn\u2019t provided.",
    ):
        assert not match_event(event(wording)), wording
        assert not match_event(event("Lecture", summary=wording)), wording
        assert not match_event(event("Lecture", wording)), wording


def test_negated_service_cannot_override_an_exclusion() -> None:
    assert not match_event(event("Food Systems Talk", "No food provided. No food served."))
    assert not match_event(event("Lunch Break", "No food served."))


def test_separate_offer_survives_negation() -> None:
    for description in (
        "No food served during the talk. Lunch will be provided afterward.",
        "Lunch will be provided beforehand. No food served during the talk.",
    ):
        assert "explicit food-service wording" in match_event(
            event("Food Systems Talk", description)
        )


def test_free_food_category_preserves_only_genuine_reasons() -> None:
    record = event("Lecture", "No food will be provided.", categories=("Free Food",))
    assert match_event(record) == ("Free Food category",)


def test_negated_service_keeps_offers_found_by_keyword() -> None:
    for wording in (
        "No lunch is provided, but there will be free pizza.",
        "No food will be served, but there will be pizza.",
        "No food served. Coffee and cookies available in the lobby.",
        "No lunch will be provided. Pizza will be served.",
    ):
        assert match_event(event("Community Gathering", wording)), wording


def test_negated_meal_keeps_other_food_in_title() -> None:
    for title in ("Pizza Night", "Cocoa and Crafts", "Community Dinner"):
        assert match_event(event(title, "No lunch provided.")), title
    assert not match_event(event("Lunch Break", "No lunch provided."))
    assert not match_event(event("Brunch Break", "No food will be provided."))


def test_extended_negation_respects_field_and_offer_boundaries() -> None:
    assert not match_event(event("No free food", "Doors open at noon."))
    assert not match_event(event("Lecture", "No free food", summary="Registration available."))
    assert match_event(event("No food waste workshop"))
    assert match_event(
        event("Lecture", "No complimentary lunch is available. Pizza will be offered.")
    )
    assert match_event(event("Lecture", "No free food. Lunch will be provided afterward."))
    assert match_event(event("Lecture", "No lunch provided; snacks will be served."))
    assert match_event(event("Lecture", "No food will be provided, but pizza will be available."))
    assert match_event(event("Lecture", "No free food.", categories=("Free Food",))) == (
        "Free Food category",
    )
