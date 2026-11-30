from question_matcher import (
    classify_question,
    analyze_question
)


tests = [

    (
        "Do you have experience with Power BI?",
        "skill_experience"
    ),
    (
        "Have you worked with SQL?",
        "skill_experience"
    ),
    (
        "Have you used Power Apps?",
        "skill_experience"
    ),
    (
        "Are you familiar with Python?",
        "skill_experience"
    ),
    (
        "Are you proficient in C#?",
        "skill_experience"
    ),
    (
        "How many years of SQL experience do you have?",
        "years_of_experience"
    ),
    (
        "Years of experience with Power BI",
        "years_of_experience"
    ),
    (
        "Number of years of technical support experience",
        "years_of_experience"
    ),
    (
        "Do you have at least 3 years of Python experience?",
        "minimum_experience"
    ),
    (
        "Do you have a minimum of 5 years of SQL experience?",
        "minimum_experience"
    ),
    (
        "Do you have 3+ years of Power BI experience?",
        "minimum_experience"
    ),
    (
        "Do you have more than 2 years of Salesforce experience?",
        "minimum_experience"
    ),
    (
        "What certifications do you hold?",
        "certification"
    ),
    (
        "Are you Microsoft certified?",
        "certification"
    ),
    (
        "What is your highest level of education?",
        "education"
    ),
    (
        "What is your field of study?",
        "education"
    ),
    (
        "What university did you attend?",
        "education"
    ),
    (
        "Do you agree to the terms and conditions?",
        "manual_review"
    ),
    (
        "Do you certify that your information is accurate?",
        "manual_review"
    ),
    (
        "What is your favorite color?",
        "manual_review"
    ),
    (
        "Have you never worked with Python?",
        "manual_review"
    ),
    (
        "Do you have a security clearance?",
        "manual_review"
    ),
    (
        "",
        "manual_review"
    )
]


passed = 0
failed = 0

print("=" * 60)
print("QUESTION CLASSIFICATION TEST")
print("=" * 60)

for question, expected in tests:

    actual = classify_question(question)

    if actual == expected:

        passed += 1
        print("\nPASS")

    else:

        failed += 1
        print("\nFAIL")

    print(f"Question: {question}")
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")


print("\n" + "=" * 60)
print("COMBINED QUESTION ANALYSIS")
print("=" * 60)

sample_questions = [
    "Do you have experience with Power BI?",
    "How many years of SQL experience do you have?",
    "Do you have at least 3 years of Python experience?",
    "Do you have experience with Power BI and SQL?",
    "Do you agree to the terms and conditions?"
]

for question in sample_questions:

    result = analyze_question(question)

    print()
    print(f"Question: {result['question']}")
    print(f"Category: {result['category']}")
    print(f"Skills:   {result['skills']}")
    print(f"Manual review: {result['requires_manual_review']}")


print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)
print(f"Tests performed: {len(tests)}")
print(f"Tests passed:    {passed}")
print(f"Tests failed:    {failed}")
print("=" * 60)

if failed:
    raise SystemExit(1)
