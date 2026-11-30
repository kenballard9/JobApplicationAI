from source_option_matcher import match_source_option


# Source, options, expected option, expected match type.
TEST_CASES = [

    # Exact matches.
    ("LinkedIn",
     ["Indeed", "LinkedIn", "Other"],
     "LinkedIn", "exact"),

    ("Indeed",
     ["LinkedIn", "Indeed", "Glassdoor"],
     "Indeed", "exact"),

    ("Glassdoor",
     ["Glassdoor", "Monster"],
     "Glassdoor", "exact"),

    ("Dice",
     ["Indeed", "Dice"],
     "Dice", "exact"),

    ("Employee Referral",
     ["Employee Referral", "Job Board"],
     "Employee Referral", "exact"),

    ("Company Website",
     ["Company Website", "LinkedIn"],
     "Company Website", "exact"),

    ("Google",
     ["Google", "Indeed"],
     "Google", "exact"),

    # Normalization.
    ("linkedin",
     ["LinkedIn", "Indeed"],
     "LinkedIn", "exact"),

    ("LINKEDIN",
     ["LinkedIn"],
     "LinkedIn", "exact"),

    (" LinkedIn ",
     ["LinkedIn"],
     "LinkedIn", "exact"),

    ("LinkedIn",
     ["  LinkedIn  "],
     "  LinkedIn  ", "exact"),

    ("Company Website",
     ["Company   Website"],
     "Company   Website", "exact"),

    # Approved aliases.
    ("LinkedIn",
     ["LinkedIn Jobs", "Indeed"],
     "LinkedIn Jobs", "alias"),

    ("LinkedIn",
     ["LinkedIn.com"],
     "LinkedIn.com", "alias"),

    ("LinkedIn",
     ["LinkedIn Job Board"],
     "LinkedIn Job Board", "alias"),

    ("Indeed",
     ["Indeed.com"],
     "Indeed.com", "alias"),

    ("Indeed",
     ["Indeed Jobs"],
     "Indeed Jobs", "alias"),

    ("Glassdoor",
     ["Glassdoor.com"],
     "Glassdoor.com", "alias"),

    ("ZipRecruiter",
     ["Zip Recruiter"],
     "Zip Recruiter", "alias"),

    ("Dice",
     ["Dice.com"],
     "Dice.com", "alias"),

    ("FlexJobs",
     ["Flex Jobs"],
     "Flex Jobs", "alias"),

    ("Wellfound",
     ["Wellfound.com"],
     "Wellfound.com", "alias"),

    ("Remote.co",
     ["Remote Co"],
     "Remote Co", "alias"),

    ("We Work Remotely",
     ["WeWorkRemotely.com"],
     "WeWorkRemotely.com", "alias"),

    ("Built In",
     ["BuiltIn.com"],
     "BuiltIn.com", "alias"),

    ("Monster",
     ["Monster.com"],
     "Monster.com", "alias"),

    ("CareerBuilder",
     ["Career Builder"],
     "Career Builder", "alias"),

    ("SimplyHired",
     ["Simply Hired"],
     "Simply Hired", "alias"),

    ("Google",
     ["Google Search"],
     "Google Search", "alias"),

    ("Company Website",
     ["Company Careers Page"],
     "Company Careers Page", "alias"),

    ("Company Website",
     ["Corporate Website"],
     "Corporate Website", "alias"),

    ("Employee Referral",
     ["Referred by an Employee"],
     "Referred by an Employee", "alias"),

    # Reverse alias matching.
    ("LinkedIn Jobs",
     ["LinkedIn"],
     "LinkedIn", "alias"),

    ("Indeed.com",
     ["Indeed"],
     "Indeed", "alias"),

    ("Company Careers Page",
     ["Company Website"],
     "Company Website", "alias"),

    # Category matching.
    ("LinkedIn",
     ["Job Board", "Employee Referral"],
     "Job Board", "category"),

    ("Indeed",
     ["Online Job Board", "Other"],
     "Online Job Board", "category"),

    ("Dice",
     ["External Job Board"],
     "External Job Board", "category"),

    ("Glassdoor",
     ["Job Search Website"],
     "Job Search Website", "category"),

    ("FlexJobs",
     ["Job Boards"],
     "Job Boards", "category"),

    ("Google",
     ["Search Engine", "Job Board"],
     "Search Engine", "category"),

    ("Google",
     ["Online Search Engine"],
     "Online Search Engine", "category"),

    # Matching priority.
    ("LinkedIn",
     ["Job Board", "LinkedIn Jobs", "LinkedIn"],
     "LinkedIn", "exact"),

    ("LinkedIn",
     ["Job Board", "LinkedIn Jobs"],
     "LinkedIn Jobs", "alias"),

    ("Indeed",
     ["Indeed.com", "Indeed", "Job Board"],
     "Indeed", "exact"),

    ("Google",
     ["Google Search", "Search Engine"],
     "Google Search", "alias"),

    # Ambiguous options.
    ("LinkedIn",
     ["LinkedIn", "LinkedIn"],
     None, None),

    ("LinkedIn",
     ["LinkedIn", "LINKEDIN"],
     None, None),

    ("LinkedIn",
     ["LinkedIn Jobs", "LinkedIn.com"],
     None, None),

    ("LinkedIn",
     ["LinkedIn Jobs", "LinkedIn.com", "Job Board"],
     None, None),

    ("LinkedIn",
     ["Job Board", "Online Job Board"],
     None, None),

    ("Company Website",
     ["Corporate Website", "Company Careers Page"],
     None, None),

    # Incompatible options.
    ("LinkedIn",
     ["Indeed", "Glassdoor"],
     None, None),

    ("LinkedIn",
     ["Employee Referral"],
     None, None),

    ("LinkedIn",
     ["LinkedIn Recruiter contacted me"],
     None, None),

    ("LinkedIn",
     ["LinkedIn or Employee Referral"],
     None, None),

    ("LinkedIn",
     ["Not LinkedIn"],
     None, None),

    ("LinkedIn",
     ["Social Media"],
     None, None),

    ("Employee Referral",
     ["Job Board"],
     None, None),

    ("Company Website",
     ["Job Board"],
     None, None),

    ("Google",
     ["Job Board"],
     None, None),

    ("Indeed",
     ["Search Engine"],
     None, None),

    # Unknown sources.
    (None,
     ["LinkedIn", "Other"],
     None, None),

    ("",
     ["LinkedIn", "Other"],
     None, None),

    ("Unknown",
     ["Unknown", "Other"],
     None, None),

    ("Other",
     ["Other"],
     None, None),

    ("N/A",
     ["N/A"],
     None, None),

    ("Unspecified",
     ["Unspecified"],
     None, None),

    # Invalid options.
    ("LinkedIn",
     [],
     None, None),

    ("LinkedIn",
     None,
     None, None),

    ("LinkedIn",
     "LinkedIn",
     None, None),

    ("LinkedIn",
     {"option": "LinkedIn"},
     None, None),

    ("LinkedIn",
     ["", None, 123, "Other"],
     None, None),

    ("LinkedIn",
     ["", None, 123, "LinkedIn"],
     "LinkedIn", "exact"),

    # Unlisted but explicitly recorded sources.
    ("Local Career Fair",
     ["Local Career Fair", "LinkedIn"],
     "Local Career Fair", "exact"),

    ("Local Career Fair",
     ["Career Event", "Other"],
     None, None),

    # No automatic Other selection.
    ("LinkedIn",
     ["Other"],
     None, None),

    ("Employee Referral",
     ["Other"],
     None, None)
]


def main():

    passed = 0
    failed = 0

    cases = [
        (*case, True)
        for case in TEST_CASES
    ]

    # Disable broad category matching.
    cases.extend([

        ("LinkedIn",
         ["Job Board"],
         None, None, False),

        ("LinkedIn",
         ["LinkedIn Jobs", "Job Board"],
         "LinkedIn Jobs", "alias", False),

        ("LinkedIn",
         ["LinkedIn", "Job Board"],
         "LinkedIn", "exact", False),

        ("Google",
         ["Search Engine"],
         None, None, False)
    ])

    print("=" * 65)
    print("SOURCE OPTION MATCHER TEST")
    print("=" * 65)

    for index, case in enumerate(cases, start=1):

        (
            source,
            options,
            expected_option,
            expected_type,
            allow_category
        ) = case

        try:

            result = match_source_option(
                source,
                options,
                allow_category=allow_category
            )

            success = (
                result["matched_option"]
                == expected_option

                and result["match_type"]
                == expected_type

                and result["requires_manual_review"]
                == (expected_option is None)
            )

            if success:
                passed += 1
                status = "PASS"
            else:
                failed += 1
                status = "FAIL"

            print(f"\nTest {index}: {status}")
            print(f"Discovery source: {source}")
            print(f"Options: {options}")
            print(f"Expected option: {expected_option}")
            print(f"Actual option: {result['matched_option']}")
            print(f"Expected type: {expected_type}")
            print(f"Actual type: {result['match_type']}")
            print(f"Reason: {result['reason']}")

        except Exception as error:

            failed += 1

            print(f"\nTest {index}: ERROR")
            print(f"Discovery source: {source}")
            print(f"Error: {error}")

    print("\n" + "=" * 65)
    print("SOURCE OPTION MATCHER TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(cases)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
