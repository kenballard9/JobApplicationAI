import re

from knowledge_handler import normalize_text

from question_matcher import (
    detect_skills,
    classify_question,
    MANUAL_REVIEW_PATTERNS
)


AMBIGUITY_PATTERNS = {

    "professional_experience": [
        r"\bprofessional experience\b",
        r"\bprofessional\b.*\bexperience\b",
        r"\bcommercial\b",
        r"\bproduction environment",
        r"\benterprise environment",
        r"\bpaid experience\b",
        r"\bprofessional setting\b",
        r"\bwork experience\b",
        r"\bprofessionally\b"
    ],

    "proficiency_requirement": [
        r"\bexpert\b",
        r"\badvanced\b",
        r"\bintermediate\b",
        r"\bproficient\b",
        r"\bproficiency\b",
        r"\bmastery\b",
        r"\bskill level\b",
        r"\brate your\b",
        r"\bfamiliar with\b"
    ],

    "recent_experience": [
        r"\bwithin the last\b",
        r"\bin the last\b",
        r"\bpast \d+\b",
        r"\blast \d+\b",
        r"\brecently\b",
        r"\bmost recent\b",
        r"\bcurrently using\b",
        r"\bcurrent experience\b"
    ],

    "exact_experience": [
        r"\bexactly\b",
        r"\bprecisely\b",
        r"\bno more than\b",
        r"\bless than\b",
        r"\bfewer than\b",
        r"\bbetween\b.*\byears?\b"
    ],

    "conditional_question": [
        r"\bif applicable\b",
        r"\bif yes\b",
        r"\bif no\b",
        r"\bif so\b",
        r"\bprovided that\b",
        r"\bdepending on\b",
        r"\bassuming\b"
    ],

    "certification_validity": [
        r"\bactive\b.*\bcertification\b",
        r"\bcurrent\b.*\bcertification\b",
        r"\bvalid\b.*\bcertification\b",
        r"\bunexpired\b",
        r"\bcurrently certified\b",
        r"\bcertification\b.*\bvalid\b",
        r"\bcertification\b.*\bexpired\b"
    ],

    "unconfirmed_qualification": [
        r"\bgpa\b",
        r"\bgrade point average\b",
        r"\bgraduation date\b",
        r"\bgraduation year\b",
        r"\byear did you graduate\b",
        r"\bcertification number\b",
        r"\blicense number\b"
    ]
}


def analyze_ambiguity(question):

    normalized = normalize_text(question)

    reasons = []

    skills = detect_skills(question)

    category = classify_question(question)

    if not normalized:

        reasons.append("empty_question")

    # Multiple technologies

    if len(skills) > 1:

        reasons.append("multiple_technologies")

    # Compound questions

    if re.search(r"\b(and|or)\b", normalized):

        allowed_phrases = [
            r"\b\d+ or more years?\b",
            r"\bdegree or higher\b"
        ]

        remaining = normalized

        for phrase in allowed_phrases:

            remaining = re.sub(
                phrase,
                "",
                remaining
            )

        if re.search(r"\b(and|or)\b", remaining):

            reasons.append("compound_question")

    # Sensitive, legal or negative wording

    for pattern in MANUAL_REVIEW_PATTERNS:

        if re.search(pattern, normalized):

            reasons.append("restricted_question")

            break

    # Check ambiguity categories

    for reason, patterns in AMBIGUITY_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, normalized):

                reasons.append(reason)

                break

    # Remove duplicate reasons

    reasons = list(dict.fromkeys(reasons))

    return {
        "question": question,
        "category": category,
        "skills": skills,
        "is_ambiguous": bool(reasons),
        "requires_manual_review": bool(reasons),
        "reasons": reasons
    }
