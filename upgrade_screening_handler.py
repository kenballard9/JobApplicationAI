from pathlib import Path
import ast

path = Path("screening_handler.py")
source = path.read_text(encoding="utf-8")

if "SCREENING QUESTION DETECTION - V4" not in source:
    raise SystemExit("Upgrade stopped: V4 not found.")

integration = '''

def resolve_screening_answer(question, profile):
    from answer_engine import generate_answer
    from question_matcher import MANUAL_REVIEW_PATTERNS
    from knowledge_handler import normalize_text

    normalized = normalize_text(question)

    for pattern in MANUAL_REVIEW_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "answer": None,
                "source": None,
                "reason": "Restricted question"
            }

    answer = get_screening_answer(question, profile)

    if answer is not None:
        return {
            "answer": answer,
            "source": "applicant_profile",
            "reason": "Configured profile answer"
        }

    try:
        result = generate_answer(question)

        if result.get("requires_manual_review", True):
            return {
                "answer": None,
                "source": None,
                "reason": result.get("reason")
            }

        return {
            "answer": result.get("answer"),
            "source": result.get("source"),
            "reason": result.get("reason")
        }

    except Exception as error:
        return {
            "answer": None,
            "source": None,
            "reason": f"Answer engine error: {error}"
        }


'''

replacements = [
    (
        "def answer_matches(option, answer, field=None):",
        integration +
        "def answer_matches(option, answer, field=None):"
    ),
    (
        "SCREENING QUESTION DETECTION - V4",
        "SCREENING QUESTION DETECTION - V5"
    ),
    (
        "        answer = get_screening_answer(question, profile)",
        """        resolution = resolve_screening_answer(question, profile)
        answer = resolution["answer"]
        answer_source = resolution["source"]
        answer_reason = resolution["reason"]"""
    ),
    (
        '            "answer": answer,\n            "options": options,',
        '''            "answer": answer,
            "answer_source": answer_source,
            "answer_reason": answer_reason,
            "options": options,'''
    ),
    (
        '        print(f"Answer: {answer}")',
        '''        print(f"Answer: {answer}")
        print(f"Source: {answer_source}")
        print(f"Reason: {answer_reason}")'''
    )
]

for old, new in replacements:
    if source.count(old) != 1:
        raise SystemExit(
            f"Upgrade stopped: Expected exactly one match for {old!r}"
        )

    source = source.replace(old, new, 1)

# Validate Python syntax before writing.
ast.parse(source)

path.write_text(source, encoding="utf-8")

print("=" * 60)
print("SCREENING HANDLER UPGRADE SUCCESSFUL")
print("Previous version: V4")
print("Current version:  V5")
print("Answer engine integration: Enabled")
print("Answer source tracking: Enabled")
print("Python syntax: Valid")
print("=" * 60)
