from knowledge_handler import load_knowledge

from question_matcher import (
    answer_experience_question
)


knowledge = load_knowledge()


tests = [

    ("Do you have experience with Power BI?", "Yes"),

    ("Have you worked with SQL?", "Yes"),

    ("Have you used PowerApps?", "Yes"),

    ("Have you used Power Automate?", "Yes"),

    ("Do you have C# experience?", "Yes"),

    ("Have you used Python?", "Yes"),

    ("Do you have Salesforce experience?", "Yes"),

    ("Do you have help desk experience?", "Yes"),

    ("Do you have Business Intelligence experience?", "Yes"),

    ("Have you used DAX?", "Yes"),

    ("How many years of technical support experience do you have?", 4),

    ("How many years of help desk experience do you have?", 4),

    ("How many years of Business Intelligence experience do you have?", 5),

    ("How many years of experience do you have with SQL?", None),

    ("How many years of Python experience do you have?", None),

    ("How many years of Power BI experience do you have?", None),

    ("Do you have at least 3 years of technical support experience?", "Yes"),

    ("Do you have at least 4 years of technical support experience?", "Yes"),

    ("Do you have at least 5 years of technical support experience?", "No"),

    ("Do you have more than 4 years of technical support experience?", "No"),

    ("Do you have 3+ years of help desk experience?", "Yes"),

    ("Do you have a minimum of 5 years of Business Intelligence experience?", "Yes"),

    ("Do you have at least 3 years of Python experience?", None),

    ("Do you have experience with Kubernetes?", None),

    ("Do you have experience with Power BI and SQL?", None),

    ("Do you have professional Python experience?", None),

    ("Do you have advanced Python experience?", None),

    ("Do you have experience with Python in production environments?", None),

    ("Do you agree to the terms and conditions?", None),

    ("What is your favorite color?", None)

]


passed = 0
failed = 0


print("=" * 60)
print("EXPERIENCE RETRIEVAL TEST")
print("=" * 60)


for question, expected in tests:

    result = answer_experience_question(
        question,
        knowledge
    )

    actual = result["answer"]

    if actual == expected:

        passed += 1
        print("\nPASS")

    else:

        failed += 1
        print("\nFAIL")

    print(f"Question: {question}")
    print(f"Category: {result['category']}")
    print(f"Skill:    {result['skill']}")
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")
    print(f"Status:   {result['status']}")
    print(f"Reason:   {result['reason']}")


print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)

print(f"Tests performed: {len(tests)}")
print(f"Tests passed:    {passed}")
print(f"Tests failed:    {failed}")

print("=" * 60)


if failed:
    raise SystemExit(1)
