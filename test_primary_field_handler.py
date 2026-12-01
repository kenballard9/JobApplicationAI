from primary_field_handler import (
    classify_primary_field,
    is_primary_field
)


TEST_CASES = [

    # Personal information

    ({"question": "First Name"}, True),
    ({"question": "Last Name"}, True),
    ({"question": "Preferred First Name"}, True),
    ({"question": "Legal First Name"}, True),
    ({"question": "Legal Last Name"}, True),
    ({"question": "Middle Name"}, True),
    ({"question": "Full Name"}, True),
    ({"question": "Given Name"}, True),
    ({"question": "Family Name"}, True),
    ({"question": "Email Address"}, True),
    ({"question": "Phone Number"}, True),
    ({"question": "Mobile Phone Number"}, True),

    # Location information

    ({"question": "Country"}, True),
    ({"question": "Country Code"}, True),
    ({"question": "Phone Country Code"}, True),
    ({"question": "City"}, True),
    ({"question": "Location (City)"}, True),
    ({"question": "Current City"}, True),
    ({"question": "Location"}, True),
    ({"question": "State"}, True),
    ({"question": "Zip Code"}, True),
    ({"question": "Postal Code"}, True),
    ({"question": "Street Address"}, True),
    ({"question": "Address Line 2"}, True),

    # Attachments and social profiles

    ({"question": "Resume"}, True),
    ({"question": "Curriculum Vitae"}, True),
    ({"question": "Cover Letter"}, True),
    ({"question": "LinkedIn Profile"}, True),
    ({"question": "LinkedIn Profile URL"}, True),
    ({"question": "GitHub Profile"}, True),
    ({"question": "GitHub URL"}, True),

    # Alternative metadata

    ({"type": "email"}, True),
    ({"type": "tel"}, True),
    ({"type": "file"}, True),
    ({"autocomplete": "given-name"}, True),
    ({"autocomplete": "family-name"}, True),
    ({"autocomplete": "address-level2"}, True),
    ({"autocomplete": "section-contact email"}, True),
    ({"id": "firstName"}, True),
    ({"name": "last_name"}, True),
    ({"placeholder": "Email Address"}, True),
    ({"aria_label": "Phone Number"}, True),

    # Qualification and compensation questions

    ({"question": "Education"}, False),
    ({"question": "Highest Education"}, False),
    ({"question": "Degree"}, False),
    ({"question": "University"}, False),
    ({"question": "Field of Study"}, False),
    ({"question": "Desired Salary"}, False),
    ({"question": "Compensation"}, False),
    ({"question": "What is your desired annual salary?"}, False),
    ({"question": "What is your time zone?"}, False),
    ({"question": "Are you willing to relocate?"}, False),
    ({"question": "Are you based in the USA?"}, False),
    ({"question": "Do you require visa sponsorship?"}, False),
    ({"question": "Are you willing to travel?"}, False),
    ({"question": "Do you have Power BI experience?"}, False),

    # Ambiguous or misleading metadata

    ({"question": "Do you have GitHub experience?"}, False),
    ({"question": "How did you hear about us on LinkedIn?"}, False),
    ({"id": "linkedin"}, False),
    ({"name": "github"}, False),
    ({"question": "What is your time zone?", "id": "city"}, False),
    ({"question": "Do you require sponsorship?", "name": "country"}, False),
    ({"question": "Country", "type": "radio"}, False),
    ({"question": "Email", "type": "checkbox"}, False),
    ({"question": "Country", "is_radio_group": True}, False),
    ({}, False),
    (None, False),

    # Case and punctuation normalization

    ({"question": "FIRST NAME *"}, True),
    ({"question": "EmaIL Address:"}, True),
    ({"question": "GITHUB PROFILE URL"}, True)
]


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("PRIMARY FIELD CLASSIFICATION TESTS")
    print("=" * 65)

    for field, expected in TEST_CASES:

        result = classify_primary_field(field)
        actual = is_primary_field(field)

        success = (
            actual == expected
            and result["is_primary"] == expected
        )

        if success:
            passed += 1
            print(f"PASS: {field}")
        else:
            failed += 1
            print(f"FAIL: {field}")

        print(f"Expected: {expected}")
        print(f"Actual:   {actual}")
        print(f"Category: {result['category']}")
        print(f"Reason:   {result['reason']}")
        print()

    print("=" * 65)
    print("PRIMARY FIELD CLASSIFICATION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
