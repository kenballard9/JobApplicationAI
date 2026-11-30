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
