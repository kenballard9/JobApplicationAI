from knowledge_handler import load_knowledge

from question_matcher import (
    answer_qualification_question
)


knowledge = load_knowledge()

CERTIFICATION_NAME = (
    "Microsoft Certified: Power BI Data Analyst Associate"
)


tests = [

    # EDUCATION

    ("What is your highest level of education?",
     "Bachelor's Degree"),

    ("What is your highest degree?",
     "Bachelor's Degree"),

    ("Highest level of education",
     "Bachelor's Degree"),

    ("What is your field of study?",
     "Computer Information Systems"),

    ("What university did you attend?",
     "University of Louisville"),

    ("What college did you attend?",
     "University of Louisville"),

    ("Do you have a bachelor's degree?",
     "Yes"),

    ("Do you hold a bachelor's degree?",
     "Yes"),

    ("Have you earned a bachelor's degree?",
     "Yes"),

    ("Do you have a master's degree?",
     "No"),

    ("Do you have an associate degree?",
     None),

    ("Do you have at least a bachelor's degree?",
     "Yes"),

    ("Do you have at least an associate degree?",
     "Yes"),

    ("Do you have at least a master's degree?",
     "No"),

    ("Do you have a bachelor's degree or higher?",
     "Yes"),

    ("Do you have a bachelor's degree in nursing?",
     None),

    ("What was your GPA?",
     None),

    ("What year did you graduate?",
     None),

    # CERTIFICATIONS

    ("What certifications do you hold?",
     CERTIFICATION_NAME),

    ("What certifications do you have?",
     CERTIFICATION_NAME),

    ("List your professional certifications",
     CERTIFICATION_NAME),

    ("Are you Microsoft certified?",
     "Yes"),

    ("Do you hold a Microsoft certification?",
     "Yes"),

    ("What Microsoft certifications do you hold?",
     CERTIFICATION_NAME),

    ("Do you hold a PL-300 certification?",
     "Yes"),

    ("Do you have a PL300 certification?",
     "Yes"),

    ("Have you earned a PL-300 certification?",
     "Yes"),

    ("Are you PL-300 certified?",
     "Yes"),

    ("Do you hold an AWS certification?",
     None),

    ("Do you have an active PL-300 certification?",
     None),

    ("Is your PL-300 certification currently valid?",
     None),

    ("Do you hold a PL-300 and AWS certification?",
     None),

    # MANUAL REVIEW

    ("Do you certify that all information is accurate?",
     None),

    ("Do you agree to the terms and conditions?",
     None),

    ("What is your favorite color?",
     None)

]


passed = 0
failed = 0


print("=" * 60)
print("QUALIFICATION RETRIEVAL TEST")
print("=" * 60)


for question, expected in tests:

    result = answer_qualification_question(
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
