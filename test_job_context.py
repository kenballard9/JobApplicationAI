from job_context import (
    extract_hostname,
    detect_discovery_source,
    detect_application_platform,
    create_job_context,
    update_application_url,
    get_discovery_source,
    has_known_discovery_source
)


def build_tests():

    tests = []

    source_cases = [

        ("https://www.linkedin.com/jobs/view/123", "LinkedIn"),
        ("https://linkedin.com/jobs/123", "LinkedIn"),
        ("https://www.indeed.com/viewjob?jk=123", "Indeed"),
        ("https://www.glassdoor.com/job/123", "Glassdoor"),
        ("https://www.ziprecruiter.com/jobs/123", "ZipRecruiter"),
        ("https://www.dice.com/job-detail/123", "Dice"),
        ("https://www.flexjobs.com/jobs/123", "FlexJobs"),
        ("https://wellfound.com/jobs/123", "Wellfound"),
        ("https://remote.co/jobs/123", "Remote.co"),
        ("https://weworkremotely.com/jobs/123", "We Work Remotely"),
        ("https://builtin.com/job/123", "Built In"),
        ("https://www.monster.com/job/123", "Monster"),
        ("https://www.careerbuilder.com/job/123", "CareerBuilder"),
        ("https://www.simplyhired.com/job/123", "SimplyHired"),
        ("https://www.google.com/search?q=jobs", "Google"),

        ("https://job-boards.greenhouse.io/company/jobs/123", None),
        ("https://jobs.lever.co/company/123", None),
        ("https://careers.example.com/jobs/123", None),

        ("https://linkedin.com.example.com/jobs", None),
        ("https://fakelinkedin.com/jobs", None),
        ("https://example.com/linkedin.com", None),
        ("https://linkedin.com@example.com/jobs", None),

        ("linkedin.com", None),
        ("javascript:linkedin.com", None),
        ("", None),
        (None, None)
    ]

    for url, expected in source_cases:

        tests.append((
            f"Discovery source: {url}",
            detect_discovery_source(url),
            expected
        ))

    platform_cases = [

        ("https://job-boards.greenhouse.io/company/jobs/123", "Greenhouse"),
        ("https://boards.greenhouse.io/company/jobs/123", "Greenhouse"),
        ("https://jobs.lever.co/company/123", "Lever"),
        ("https://jobs.ashbyhq.com/company/123", "Ashby"),
        ("https://company.myworkdayjobs.com/jobs/123", "Workday"),
        ("https://careers.icims.com/jobs/123", "iCIMS"),
        ("https://jobs.smartrecruiters.com/company/123", "SmartRecruiters"),
        ("https://jobs.jobvite.com/company/123", "Jobvite"),
        ("https://company.bamboohr.com/careers/123", "BambooHR"),
        ("https://company.taleo.net/jobs/123", "Taleo"),
        ("https://apply.workable.com/company/123", "Workable"),
        ("https://linkedin.com/jobs/123", None),
        ("https://greenhouse.io.example.com/jobs", None),
        ("https://careers.example.com/jobs", None),
        (None, None)
    ]

    for url, expected in platform_cases:

        tests.append((
            f"Application platform: {url}",
            detect_application_platform(url),
            expected
        ))

    context = create_job_context(
        discovery_url="https://linkedin.com/jobs/123",
        application_url="https://jobs.lever.co/company/123",
        job_title="Power BI Developer",
        company_name="Example Company"
    )

    tests.extend([

        (
            "LinkedIn discovery preserved",
            context["discovery_source"],
            "LinkedIn"
        ),
        (
            "Lever platform detected",
            context["application_platform"],
            "Lever"
        ),
        (
            "Discovery method",
            context["discovery_source_method"],
            "discovery_url"
        ),
        (
            "Job title preserved",
            context["job_title"],
            "Power BI Developer"
        ),
        (
            "Company name preserved",
            context["company_name"],
            "Example Company"
        ),
        (
            "Discovery timestamp created",
            bool(context["discovered_at"]),
            True
        ),
        (
            "Known discovery source",
            has_known_discovery_source(context),
            True
        )
    ])

    updated = update_application_url(
        context,
        "https://job-boards.greenhouse.io/company/jobs/123"
    )

    tests.extend([

        (
            "Redirect preserves discovery source",
            updated["discovery_source"],
            "LinkedIn"
        ),
        (
            "Redirect updates application platform",
            updated["application_platform"],
            "Greenhouse"
        ),
        (
            "Original context remains unchanged",
            context["application_platform"],
            "Lever"
        )
    ])

    explicit = create_job_context(
        discovery_source="Employee Referral",
        application_url="https://jobs.lever.co/company/123"
    )

    tests.extend([

        (
            "Explicit discovery source",
            get_discovery_source(explicit),
            "Employee Referral"
        ),
        (
            "Explicit discovery method",
            explicit["discovery_source_method"],
            "explicit"
        )
    ])

    unknown = create_job_context(
        application_url="https://jobs.lever.co/company/123"
    )

    tests.extend([

        (
            "Unknown source remains unknown",
            get_discovery_source(unknown),
            None
        ),
        (
            "Unknown discovery method",
            unknown["discovery_source_method"],
            "unknown"
        ),
        (
            "Unknown source validation",
            has_known_discovery_source(unknown),
            False
        ),
        (
            "Missing context",
            get_discovery_source(None),
            None
        ),
        (
            "Empty context",
            has_known_discovery_source({}),
            False
        ),
        (
            "Whitespace source",
            has_known_discovery_source(
                {"discovery_source": " "}
            ),
            False
        ),
        (
            "Hostname extraction",
            extract_hostname(
                "https://WWW.LINKEDIN.COM/jobs"
            ),
            "www.linkedin.com"
        ),
        (
            "Malformed URL",
            extract_hostname("https://[invalid"),
            None
        )
    ])

    return tests


def main():

    tests = build_tests()

    passed = 0
    failed = 0

    print("=" * 65)
    print("JOB CONTEXT TEST")
    print("=" * 65)

    for index, test in enumerate(tests, start=1):

        description, actual, expected = test

        if actual == expected:

            passed += 1
            status = "PASS"

        else:

            failed += 1
            status = "FAIL"

        print(f"\nTest {index}: {status}")
        print(f"Description: {description}")
        print(f"Expected: {expected}")
        print(f"Actual: {actual}")

    print("\n" + "=" * 65)
    print("JOB CONTEXT TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(tests)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
