import re

from knowledge_handler import normalize_text
from ambiguity_handler import analyze_ambiguity
from question_matcher import classify_question


APPROVED_PREFIXES = [
    "please answer the following question",
    "please provide the following information",
    "as part of our application process",
    "for our application process",
    "for recruitment purposes",
    "to help us evaluate your qualifications",
    "to help us understand your background",
    "to coordinate with our distributed team",
    "our organization operates remotely",
    "this position requires occasional travel"
]


PROFILE_QUESTION_ALIASES = {
    "please indicate your time zone":
        "What is your time zone?",

    "please specify your time zone":
        "What is your time zone?",

    "what time zone are you in":
        "What is your time zone?",

    "what is your preferred work arrangement":
        "What is your preferred work arrangement?",

    "are you willing to travel":
        "Are you willing to travel?",

    "are you willing to relocate":
        "Are you willing to relocate?",

    "when are you available to start":
        "When are you available to start?",

    "what is your desired annual salary":
        "What is your desired annual salary?"
}


ADDITIONAL_REVIEW_PATTERNS = [
    r"\bnon compete\b",
    r"\bnon solicitation\b",
    r"\bconfidentiality agreement",
    r"\binterview recording\b",
    r"\btransgender\b",
    r"\bsexual orientation\b",
    r"\bunderstanding of this requirement\b",
    r"\bcomfortable moving forward\b",
    r"\bovernight\b",
    r"\binternational travel\b"
]


def create_result(
    question,
    matched_question=None,
    category=None,
    reason=None
):
    return {
        "original_question": question,
        "matched_question": matched_question,
        "category": category,
        "contextual_match": matched_question is not None,
        "requires_manual_review": matched_question is None,
        "reason": reason
    }


def match_contextual_question(question):

    raw = str(question or "").strip()
    normalized = normalize_text(raw)

    if not normalized:
        return create_result(
            question,
            reason="Empty question"
        )

    # Validate the complete original question.
    ambiguity = analyze_ambiguity(raw)

    if ambiguity["requires_manual_review"]:
        return create_result(
            question,
            reason="; ".join(ambiguity["reasons"])
        )

    for pattern in ADDITIONAL_REVIEW_PATTERNS:
        if re.search(pattern, normalized):
            return create_result(
                question,
                reason="Additional requirement needs review"
            )

    # Separate introductory sentences from the question.
    parts = re.split(r"[.!?]\s+|:\s+|,\s+", raw)

    parts = [
        part.strip()
        for part in parts
        if part.strip()
    ]

    if len(parts) < 2:
        return create_result(
            question,
            reason="No contextual introduction detected"
        )

    prefixes = parts[:-1]
    candidate = parts[-1]

    # Only remove explicitly approved introductions.
    for prefix in prefixes:

        if normalize_text(prefix) not in APPROVED_PREFIXES:
            return create_result(
                question,
                reason="Unrecognized contextual introduction"
            )

    candidate_normalized = normalize_text(candidate)

    # Occasional travel context must remain attached
    # to a travel-related question.
    if any(
        normalize_text(prefix) ==
        "this position requires occasional travel"
        for prefix in prefixes
    ):
        if candidate_normalized != "are you willing to travel":
            return create_result(
                question,
                reason="Travel context does not match question"
            )

    # Profile-based questions.
    if candidate_normalized in PROFILE_QUESTION_ALIASES:

        return create_result(
            question,
            matched_question=PROFILE_QUESTION_ALIASES[
                candidate_normalized
            ],
            category="applicant_profile",
            reason="Approved contextual profile question"
        )

    # Knowledge-based questions.
    category = classify_question(candidate)

    supported_categories = {
        "skill_experience",
        "years_of_experience",
        "minimum_experience",
        "education",
        "certification"
    }

    if category in supported_categories:

        return create_result(
            question,
            matched_question=candidate,
            category=category,
            reason="Approved contextual knowledge question"
        )

    return create_result(
        question,
        reason="Unsupported contextual question"
    )
