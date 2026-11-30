import re

from knowledge_handler import (
    load_knowledge,
    normalize_text,
    has_skill,
    get_years_of_experience
)


SKILL_PATTERNS = {
    "Power BI": ["power bi", "powerbi"],
    "Power Apps": ["power apps", "powerapps"],
    "Power Automate": ["power automate", "powerautomate"],
    "SQL": ["sql", "sql server", "t sql", "tsql"],
    "C#": ["c#", "c sharp"],
    "Python": ["python"],
    "Salesforce": ["salesforce"],
    "Technical Support": [
        "technical support",
        "help desk",
        "helpdesk",
        "it support"
    ],
    "Business Intelligence": [
        "business intelligence",
        "bi"
    ],
    "DAX": ["dax"]
}


def detect_skills(question):
    normalized = normalize_text(question)
    matches = []

    for skill, aliases in SKILL_PATTERNS.items():
        for alias in aliases:
            pattern = (
                r"(?<!\w)"
                + re.escape(alias)
                + r"(?!\w)"
            )

            if re.search(pattern, normalized):
                matches.append(skill)
                break

    # Power BI should not also count as
    # a separate Business Intelligence match.
    if "Power BI" in matches:
        if "business intelligence" not in normalized:
            matches = [
                skill for skill in matches
                if skill != "Business Intelligence"
            ]

    return matches


# ==========================================
# QUESTION CLASSIFICATION
# ==========================================

QUESTION_PATTERNS = {

    "minimum_experience": [
        r"\bat least\b.*\byears?\b",
        r"\bminimum\b.*\byears?\b",
        r"\b\d+\s+or more years?\b",
        r"\b\d+\s*\+\s*years?\b",
        r"\bmore than\b.*\byears?\b"
    ],

    "years_of_experience": [
        r"\bhow many years\b",
        r"\bnumber of years\b",
        r"\byears? of experience\b",
        r"\byears? of .* experience\b",
        r"\btotal years\b"
    ],

    "certification": [
        r"\bcertifications?\b",
        r"\bcertified\b",
        r"\bprofessional credentials\b"
    ],

    "education": [
        r"\bhighest.*education\b",
        r"\bhighest.*degree\b",
        r"\bfield of study\b",
        r"\beducational background\b",
        r"\bbachelor\b",
        r"\bmaster\b",
        r"\buniversity\b",
        r"\bcollege\b"
    ],

    "skill_experience": [
        r"^do you have .*experience\b",
        r"^have you worked with\b",
        r"^have you used\b",
        r"^are you familiar with\b",
        r"^do you know\b",
        r"^are you proficient in\b",
        r"^have you ever used\b"
    ]
}


MANUAL_REVIEW_PATTERNS = [
    r"\bconsent\b",
    r"\battest\b",
    r"\bcertify\b",
    r"\backnowledge\b",
    r"\bagree\b",
    r"\bterms and conditions\b",
    r"\bprivacy policy\b",
    r"\bsignature\b",
    r"\bdisability\b",
    r"\bethnicity\b",
    r"\brace\b",
    r"\bgender\b",
    r"\bveteran\b",
    r"\bcriminal history\b",
    r"\bsecurity clearance\b",
    r"\bnot\b",
    r"\bnever\b",
    r"\bunless\b",
    r"\bexcept\b"
]


def classify_question(question):

    normalized = normalize_text(question)

    if not normalized:
        return "manual_review"

    # Check questions that require manual review.

    for pattern in MANUAL_REVIEW_PATTERNS:

        if re.search(pattern, normalized):
            return "manual_review"

    # Preserve plus signs for minimum experience
    # questions such as "3+ years".

    raw_question = str(question or "").lower()

    if re.search(r"\b\d+\s*\+\s*years?\b", raw_question):
        return "minimum_experience"

    # Identify the question category.

    for category, patterns in QUESTION_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, normalized):
                return category

    return "manual_review"


# ==========================================
# QUESTION ANALYSIS
# ==========================================

def analyze_question(question):

    skills = detect_skills(question)

    category = classify_question(question)

    return {
        "question": question,
        "normalized_question": normalize_text(question),
        "category": category,
        "skills": skills,
        "skill_count": len(skills),
        "requires_manual_review": (
            category == "manual_review"
            or len(skills) > 1
        )
    }
