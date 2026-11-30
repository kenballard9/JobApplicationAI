import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_PATH = BASE_DIR / "config" / "applicant_knowledge.json"

SKILL_ALIASES = {
    "powerbi": "Power BI",
    "power bi": "Power BI",
    "dax": "Power BI",
    "powerapps": "Power Apps",
    "power apps": "Power Apps",
    "powerautomate": "Power Automate",
    "power automate": "Power Automate",
    "sql": "SQL",
    "t sql": "SQL",
    "tsql": "SQL",
    "sql server": "SQL",
    "c#": "C#",
    "c sharp": "C#",
    "python": "Python",
    "salesforce": "Salesforce",
    "technical support": "Technical Support",
    "help desk": "Technical Support",
    "helpdesk": "Technical Support",
    "it support": "Technical Support"
}


def normalize_text(value):
    text = str(value or "").lower().strip()
    text = re.sub(r"[^a-z0-9#\s]", " ", text)
    return " ".join(text.split())


def load_knowledge():
    with open(KNOWLEDGE_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def resolve_skill_name(skill_name):
    return SKILL_ALIASES.get(normalize_text(skill_name))


def get_skill(skill_name, knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    resolved_name = resolve_skill_name(skill_name)

    if resolved_name is None:
        return None

    return knowledge.get("technical_skills", {}).get(resolved_name)


def has_skill(skill_name, knowledge=None):
    skill = get_skill(skill_name, knowledge)

    if skill is None:
        return None

    return skill.get("has_experience")


def get_years_of_experience(skill_name, knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    normalized = normalize_text(skill_name)

    if normalized in ["business intelligence", "bi"]:
        return knowledge.get("professional_summary", {}).get(
            "years_of_business_intelligence_experience"
        )

    if normalized == "dax":
        return None

    skill = get_skill(skill_name, knowledge)

    if skill is None:
        return None

    return skill.get("years")


def get_certifications(knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    return knowledge.get("certifications", [])


def get_professional_summary(knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    return knowledge.get("professional_summary", {})


def get_employment_history(knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    return knowledge.get("employment_history", [])


def get_accomplishments(knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    return knowledge.get("accomplishments", [])


def get_projects(knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    return knowledge.get("personal_projects", [])


def get_employment_preferences(knowledge=None):
    if knowledge is None:
        knowledge = load_knowledge()

    return knowledge.get("employment_preferences", {})
