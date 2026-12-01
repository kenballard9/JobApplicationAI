from browser_domain_guard import BrowserDomainGuard


GREENHOUSE = "https://job-boards.greenhouse.io/company/jobs/123"
LEVER = "https://jobs.lever.co/company/123"
UNTRUSTED = "https://example.com/application"


class MockPage:

    def __init__(self, url):

        self.url = url
        self.closed = False

    def is_closed(self):

        return self.closed


class MockControl:

    def __init__(self, url, connected=True, error=False):

        self.url = url
        self.connected = connected
        self.error = error

    def evaluate(self, script):

        if self.error:
            raise RuntimeError("Control unavailable")

        return {
            "connected": self.connected,
            "url": self.url
        }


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


def create_guard(url=GREENHOUSE):

    page = MockPage(url)

    return page, BrowserDomainGuard(page)


def main():

    print("=" * 65)
    print("BROWSER DOMAIN GUARD TESTS")
    print("=" * 65)

    print("\nSCENARIO 1: Initial domain verification")

    page, guard = create_guard()

    check("Trusted page accepted",
          guard.get_status()["valid"], True)

    check("Processing allowed",
          guard.get_status()["processing_allowed"], True)

    check("Initial hostname recorded",
          guard.get_status()["hostname"],
          "job-boards.greenhouse.io")

    page, guard = create_guard(UNTRUSTED)

    check("Untrusted page rejected",
          guard.get_status()["valid"], False)

    check("Untrusted processing blocked",
          guard.get_status()["processing_allowed"], False)

    page, guard = create_guard("about:blank")

    check("Blank page rejected",
          guard.get_status()["valid"], False)

    page, guard = create_guard(
        "http://jobs.lever.co/company"
    )

    check("HTTP page rejected",
          guard.get_status()["valid"], False)


    print("\nSCENARIO 2: Navigation verification")

    page, guard = create_guard()

    page.url = GREENHOUSE + "?source=linkedin"

    check("Same-domain navigation accepted",
          guard.verify_page()["valid"], True)

    page.url = LEVER

    check("Different trusted domain rejected",
          guard.verify_page()["valid"], False)

    page.url = GREENHOUSE

    check("Invalidation remains permanent",
          guard.verify_page()["valid"], False)

    page, guard = create_guard()

    page.url = UNTRUSTED

    check("Untrusted navigation rejected",
          guard.verify_page()["valid"], False)

    check("Navigation blocks processing",
          guard.get_status()["processing_allowed"], False)


    print("\nSCENARIO 3: Document verification")

    page, guard = create_guard()

    check("Same-domain document accepted",
          guard.verify_document_url(GREENHOUSE)["valid"],
          True)

    page, guard = create_guard()

    check("Different trusted document rejected",
          guard.verify_document_url(LEVER)["valid"],
          False)

    page, guard = create_guard()

    check("Untrusted document rejected",
          guard.verify_document_url(UNTRUSTED)["valid"],
          False)

    page, guard = create_guard()

    check("Blank document rejected",
          guard.verify_document_url("about:blank")["valid"],
          False)

    page, guard = create_guard()

    check("Missing document URL rejected",
          guard.verify_document_url(None)["valid"],
          False)


    print("\nSCENARIO 4: Control verification")

    page, guard = create_guard()

    check("Trusted control accepted",
          guard.verify_control(
              MockControl(GREENHOUSE)
          )["valid"], True)

    page, guard = create_guard()

    check("Untrusted control rejected",
          guard.verify_control(
              MockControl(UNTRUSTED)
          )["valid"], False)

    page, guard = create_guard()

    check("Cross-domain control rejected",
          guard.verify_control(
              MockControl(LEVER)
          )["valid"], False)

    page, guard = create_guard()

    check("Disconnected control rejected",
          guard.verify_control(
              MockControl(
                  GREENHOUSE,
                  connected=False
              )
          )["valid"], False)

    page, guard = create_guard()

    check("Control evaluation failure rejected",
          guard.verify_control(
              MockControl(
                  GREENHOUSE,
                  error=True
              )
          )["valid"], False)

    page, guard = create_guard()

    check("Missing control rejected",
          guard.verify_control(None)["valid"], False)


    print("\nSCENARIO 5: Closed browser protection")

    page, guard = create_guard()

    page.closed = True

    check("Closed browser rejected",
          guard.verify_page()["valid"], False)

    check("Closed browser processing blocked",
          guard.get_status()["processing_allowed"], False)

    check("Invalidation reason recorded",
          guard.get_status()["reason"],
          "Browser page is closed")

    page.closed = False

    check("Reopened mock cannot restore session",
          guard.verify_page()["valid"], False)


    print("\nSCENARIO 6: Historical invalidation")

    page, guard = create_guard()

    guard.verify_document_url(UNTRUSTED)

    check("Invalid document blocks trusted control",
          guard.verify_control(
              MockControl(GREENHOUSE)
          )["valid"], False)

    check("Invalid document blocks trusted page",
          guard.verify_page()["valid"], False)

    check("Original invalidation reason preserved",
          guard.get_status()["reason"],
          "Untrusted application document")


    print("\n" + "=" * 65)
    print("BROWSER DOMAIN GUARD TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
