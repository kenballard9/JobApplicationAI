
import json
from pathlib import Path

from screening_handler import (
    identify_screening_question,
    get_screening_answer
)


profile_path = (
    Path(__file__).resolve().parent
    / "config"
    / "applicant_profile.json"
)

with open(profile_path, "r", encoding="utf-8") as file:
    profile = json.load(file)


questions = [
    "Are you legally authorized to work in the United States?",
    "Are you authorized to work in the United States for any employer?*",
    "Will you require visa sponsorship?",
    "Will you now or in the future require visa sponsorship?*",
    "Are you willing to relocate?",
    "Are you willing to travel?",
    "What is the Time Zone you most commonly operate in?*",
    "Please confirm you're based in the USA",
    "Do you have a legal right to work in Canada?",
    "What is your favorite color?"
]


answered = 0
unanswered = 0


for question in questions:

    field = identify_screening_question(question)
    answer = get_screening_answer(question, profile)

    print(f"Question: {question}")
    print(f"Identified Field: {field}")
    print(f"Answer: {answer}")

    if answer is not None:
        answered += 1
        print("Status: ANSWER FOUND")
    else:
        unanswered += 1
        print("Status: MANUAL REVIEW REQUIRED")

    print("-" * 60)


print("=" * 60)
print("SCREENING TEST SUMMARY")
print("=" * 60)
print(f"Questions tested: {len(questions)}")
print(f"Answers found:    {answered}")
print(f"Manual review:    {unanswered}")
print("=" * 60)
