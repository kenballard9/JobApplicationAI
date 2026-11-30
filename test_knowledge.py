
from knowledge_handler import (
    load_knowledge,
    has_skill,
    get_years_of_experience,
    get_certifications,
    get_professional_summary,
    get_employment_history,
    get_accomplishments,
    get_projects,
    get_employment_preferences
)


def main():

    knowledge = load_knowledge()

    print("=" * 60)
    print("APPLICANT KNOWLEDGE BASE TEST")
    print("=" * 60)

    tests = [
        (
            "Power BI experience",
            has_skill("Power BI", knowledge),
            True
        ),
        (
            "Power Apps experience",
            has_skill("PowerApps", knowledge),
            True
        ),
        (
            "Power Automate experience",
            has_skill("Power Automate", knowledge),
            True
        ),
        (
            "SQL experience",
            has_skill("SQL", knowledge),
            True
        ),
        (
            "C# experience",
            has_skill("C#", knowledge),
            True
        ),
        (
            "Python experience",
            has_skill("Python", knowledge),
            True
        ),
        (
            "Salesforce experience",
            has_skill("Salesforce", knowledge),
            True
        ),
        (
            "Help desk experience",
            has_skill("Help Desk", knowledge),
            True
        ),
        (
            "Business Intelligence years",
            get_years_of_experience(
                "Business Intelligence",
                knowledge
            ),
            5
        ),
        (
            "Technical support years",
            get_years_of_experience(
                "Technical Support",
                knowledge
            ),
            4
        ),
        (
            "Unknown skill",
            has_skill("Unknown Technology", knowledge),
            None
        ),
        (
            "Unconfirmed Python years",
            get_years_of_experience(
                "Python",
                knowledge
            ),
            None
        ),
        (
            "Microsoft PL-300 certification",
            any(
                item.get("exam") == "PL-300"
                for item in get_certifications(knowledge)
            ),
            True
        ),
        (
            "Education",
            get_professional_summary(
                knowledge
            ).get("degree"),
            "Bachelor's Degree"
        ),
        (
            "Employment history",
            len(get_employment_history(knowledge)),
            2
        ),
        (
            "Accomplishments",
            len(get_accomplishments(knowledge)),
            5
        ),
        (
            "Personal projects",
            len(get_projects(knowledge)),
            4
        ),
        (
            "Desired salary",
            get_employment_preferences(
                knowledge
            ).get("desired_annual_salary"),
            65000
        ),
        (
            "Remote work preference",
            get_employment_preferences(
                knowledge
            ).get("preferred_work_arrangement"),
            "Remote"
        )
    ]

    passed = 0
    failed = 0

    for name, actual, expected in tests:

        if actual == expected:

            print(f"PASS: {name}")
            passed += 1

        else:

            print(f"FAIL: {name}")
            print(f"  Expected: {expected}")
            print(f"  Actual:   {actual}")

            failed += 1

    print("\n" + "=" * 60)
    print("FINAL KNOWLEDGE BASE TEST SUMMARY")
    print("=" * 60)

    print(f"Tests performed: {len(tests)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print("=" * 60)


if __name__ == "__main__":

    main()
