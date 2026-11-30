from knowledge_handler import load_knowledge
from ambiguity_handler import analyze_ambiguity
from answer_engine import generate_answer


knowledge = load_knowledge()


tests = [

    # SUPPORTED EXPERIENCE QUESTIONS

    ("Have you used Python?", "Yes"),

    ("Do you have experience with Power BI?", "Yes"),

    ("Have you worked with SQL?", "Yes"),

    ("How many years of help desk experience do you have?", 4),

    ("How many years of Business Intelligence experience do you have?", 5),

    ("Do you have at least 3 years of technical support experience?", "Yes"),

    ("Do you have at least 5 years of technical support experience?", "No"),

    ("Do you have 3 or more years of technical support experience?", "Yes"),

    # PROFESSIONAL EXPERIENCE

    ("Do you have professional Python experience?", None),

    ("Have you used Python professionally?", None),

    ("Do you have commercial Python experience?", None),

    ("Do you have experience with Python in production environments?", None),

    ("Do you have enterprise environment experience with SQL?", None),

    # MULTIPLE TECHNOLOGIES

    ("Do you have experience with Power BI and SQL?", None),

    ("Have you used Python or SQL?", None),

    ("Do you have experience with Power Apps and Power Automate?", None),

    ("Do you have experience with Power BI and Kubernetes?", None),

    # PROFICIENCY

    ("Are you an expert in Power BI?", None),

    ("Are you proficient in Python?", None),

    ("Do you have advanced SQL experience?", None),

    ("Rate your Power BI proficiency", None),

    # RECENT EXPERIENCE

    ("Have you used SQL within the last 12 months?", None),

    ("Have you recently used Power BI?", None),

    ("Are you currently using Python?", None),

    # EXACT EXPERIENCE

    ("Do you have exactly 4 years of technical support experience?", None),

    ("Do you have between 3 and 5 years of SQL experience?", None),

    ("Do you have less than 5 years of Python experience?", None),

    # CONDITIONAL QUESTIONS

    ("If applicable, describe your SQL experience", None),

    ("If yes, how many years of Python experience?", None),

    # EDUCATION

    ("What is your highest degree?", "Bachelor's Degree"),

    ("Do you have a bachelor's degree?", "Yes"),

    ("Do you have a bachelor's degree or higher?", "Yes"),

    ("Do you have a master's degree?", "No"),

    ("What is your field of study?", "Computer Information Systems"),

    ("What was your GPA?", None),

    ("What year did you graduate?", None),

    # CERTIFICATIONS

    ("Are you Microsoft certified?", "Yes"),

    ("Do you hold a PL-300 certification?", "Yes"),

    ("Do you have an active PL-300 certification?", None),

    ("Is your PL-300 certification currently valid?", None),

    ("Do you hold an AWS certification?", None),

    # RESTRICTED QUESTIONS

    ("Do you agree to the privacy policy?", None),

    ("Do you certify that all information is accurate?", None),

    ("Have you never worked with Python?", None),

    ("Do you have a security clearance?", None),

    # UNKNOWN QUESTIONS

    ("Do you have Kubernetes experience?", None),

    ("How many years of Python experience do you have?", None),

    ("What is your favorite color?", None),

    ("", None)

]


passed = 0
failed = 0


print("=" * 60)
print("AMBIGUITY AND UNIFIED ANSWER ENGINE TEST")
print("=" * 60)


for question, expected in tests:

    result = generate_answer(
        question,
        knowledge
    )

    actual = result.get("answer")

    ambiguity = analyze_ambiguity(question)

    expected_review = expected is None

    actual_review = result.get(
        "requires_manual_review"
    )

    expected_status = (
        "MANUAL REVIEW"
        if expected_review
        else "ANSWER FOUND"
    )

    success = (
        actual == expected
        and actual_review == expected_review
        and result.get("status") == expected_status
    )

    if success:

        passed += 1

        print("\nPASS")

    else:

        failed += 1

        print("\nFAIL")

    print(f"Question: {question}")
    print(f"Category: {result.get('category')}")
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")
    print(f"Ambiguous: {ambiguity['is_ambiguous']}")
    print(f"Manual review: {actual_review}")
    print(f"Status: {result.get('status')}")
    print(f"Reason: {result.get('reason')}")


print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)

print(f"Tests performed: {len(tests)}")
print(f"Tests passed:    {passed}")
print(f"Tests failed:    {failed}")

print("=" * 60)


if failed:
    raise SystemExit(1)
