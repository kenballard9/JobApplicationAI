from trusted_domains import (
    validate_application_url,
    is_trusted_application_url,
    get_application_platform,
    get_trusted_domains
)


TEST_CASES = [

    # Approved domains

    ("https://job-boards.greenhouse.io/company/jobs/123", True),
    ("https://boards.greenhouse.io/company/jobs/123", True),
    ("https://jobs.lever.co/company/123", True),
    ("https://jobs.ashbyhq.com/company/123", True),
    ("https://JOBS.LEVER.CO/company/123", True),
    ("https://jobs.lever.co:443/company/123", True),
    ("https://jobs.lever.co/company?source=linkedin", True),
    ("https://jobs.lever.co/company#application", True),

    # Unapproved domains

    ("https://google.com", False),
    ("https://linkedin.com", False),
    ("https://indeed.com", False),
    ("https://example.com", False),
    ("https://greenhouse.io", False),
    ("https://lever.co", False),
    ("https://ashbyhq.com", False),
    ("https://localhost", False),
    ("https://127.0.0.1", False),

    # Deceptive domains

    ("https://jobs.lever.co.example.com", False),
    ("https://fakejobs.lever.co", False),
    ("https://example.com/jobs.lever.co", False),
    ("https://example.com?url=jobs.lever.co", False),
    ("https://example.com#jobs.lever.co", False),
    ("https://jobs.lever.co@example.com", False),
    ("https://example.com@jobs.lever.co", False),
    ("https://user:password@jobs.lever.co", False),
    ("https://jobs.lever.co.", False),

    # Unsupported protocols and ports

    ("http://jobs.lever.co", False),
    ("ftp://jobs.lever.co", False),
    ("file:///application.html", False),
    ("about:blank", False),
    ("javascript:void(0)", False),
    ("data:text/html,application", False),
    ("https://jobs.lever.co:8080", False),
    ("https://jobs.lever.co:80", False),
    ("https://jobs.lever.co:invalid", False),

    # Invalid input

    ("", False),
    (None, False),
    (123, False),
    ([], False),
    ({}, False),
    ("jobs.lever.co", False),
    ("//jobs.lever.co", False),
    ("https://", False),
    ("https://[invalid", False),
    (" https://jobs.lever.co", False),
    ("https://jobs.lever.co\n", False),
    ("https://jobs.lever.co\\example.com", False)
]


passed = 0
failed = 0


def check(description, actual, expected):

    global passed, failed

    if actual == expected:

        passed += 1
        print(f"PASS: {description}")

    else:

        failed += 1
        print(f"FAIL: {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")


def main():

    print("=" * 65)
    print("TRUSTED DOMAIN VALIDATION TESTS")
    print("=" * 65)

    for url, expected in TEST_CASES:

        check(
            repr(url),
            is_trusted_application_url(url),
            expected
        )

    check(
        "Greenhouse platform identification",
        get_application_platform(
            "https://job-boards.greenhouse.io/company"
        ),
        "Greenhouse"
    )

    check(
        "Lever platform identification",
        get_application_platform(
            "https://jobs.lever.co/company"
        ),
        "Lever"
    )

    check(
        "Ashby platform identification",
        get_application_platform(
            "https://jobs.ashbyhq.com/company"
        ),
        "Ashby"
    )

    check(
        "Untrusted platform identification",
        get_application_platform(
            "https://example.com"
        ),
        None
    )

    check(
        "Trusted domain count",
        len(get_trusted_domains()),
        4
    )

    domains = get_trusted_domains()
    domains["example.com"] = "Untrusted"

    check(
        "Returned domain dictionary is isolated",
        is_trusted_application_url(
            "https://example.com"
        ),
        False
    )

    check(
        "Validation result includes hostname",
        validate_application_url(
            "https://jobs.lever.co/company"
        )["hostname"],
        "jobs.lever.co"
    )

    print("\n" + "=" * 65)
    print("TRUSTED DOMAIN TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
