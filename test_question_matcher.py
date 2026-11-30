from question_matcher import detect_skills


tests = [
    ("Do you have Power BI experience?", ["Power BI"]),
    ("Have you worked with SQL?", ["SQL"]),
    ("Do you have PowerApps experience?", ["Power Apps"]),
    ("Have you used Power Automate?", ["Power Automate"]),
    ("Do you have C# experience?", ["C#"]),
    ("Have you worked with Python?", ["Python"]),
    ("Do you have Salesforce experience?", ["Salesforce"]),
    ("How many years of help desk experience?", ["Technical Support"]),
    ("Do you have Business Intelligence experience?", ["Business Intelligence"]),
    ("Have you used DAX?", ["DAX"]),
    ("Do you know Power BI and SQL?", ["Power BI", "SQL"]),
    ("What is your favorite color?", []),
    ("Do you have Kubernetes experience?", [])
]

passed = 0
failed = 0

print("=" * 60)
print("SKILL DETECTION TEST")
print("=" * 60)

for question, expected in tests:
    actual = detect_skills(question)

    if actual == expected:
        passed += 1
        print("\nPASS")
    else:
        failed += 1
        print("\nFAIL")

    print(f"Question: {question}")
    print(f"Expected: {expected}")
    print(f"Detected: {actual}")

print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)
print(f"Tests performed: {len(tests)}")
print(f"Tests passed:    {passed}")
print(f"Tests failed:    {failed}")
print("=" * 60)

if failed:
    raise SystemExit(1)
