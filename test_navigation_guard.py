from navigation_guard import NavigationGuard


GREENHOUSE = (
    "https://job-boards.greenhouse.io/company/jobs/123"
)

LEVER = "https://jobs.lever.co/company/123"

UNTRUSTED = "https://example.com/application"


class MockFrame:

    def __init__(self, url):

        self.url = url


class MockPage:

    def __init__(self, url):

        self.url = url
        self.closed = False
        self.main_frame = MockFrame(url)
        self.listeners = {}


    def is_closed(self):

        return self.closed


    def on(self, event, callback):

        self.listeners.setdefault(
            event, []
        ).append(callback)


    def remove_listener(self, event, callback):

        callbacks = self.listeners.get(event, [])

        if callback in callbacks:
            callbacks.remove(callback)


    def emit(self, event, *args):

        for callback in list(
            self.listeners.get(event, [])
        ):

            callback(*args)


    def navigate(self, url):

        self.url = url
        self.main_frame.url = url

        self.emit(
            "framenavigated",
            self.main_frame
        )


    def navigate_child(self, url):

        self.emit(
            "framenavigated",
            MockFrame(url)
        )


    def close(self):

        self.closed = True
        self.emit("close")


class MockControl:

    def __init__(self, url):

        self.url = url


    def evaluate(self, script):

        return {
            "connected": True,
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

    return page, NavigationGuard(page)


def main():

    print("=" * 65)
    print("NAVIGATION GUARD TESTS")
    print("=" * 65)


    print("\nSCENARIO 1: Initialization")

    page, guard = create_guard()

    check("Trusted session accepted",
          guard.verify()["valid"], True)

    check("Monitoring enabled",
          guard.get_status()["monitoring"], True)

    check("Processing allowed",
          guard.get_status()["processing_allowed"], True)

    check("Navigation listener registered",
          len(page.listeners["framenavigated"]), 1)

    check("Close listener registered",
          len(page.listeners["close"]), 1)

    check("Initial navigation count",
          guard.get_status()["navigation_count"], 0)

    check("Repeated initialization is safe",
          guard.start_monitoring(), True)

    check("No duplicate listeners",
          len(page.listeners["framenavigated"]), 1)


    print("\nSCENARIO 2: Untrusted initialization")

    page, guard = create_guard(UNTRUSTED)

    check("Untrusted session rejected",
          guard.verify()["valid"], False)

    check("Monitoring remains disabled",
          guard.get_status()["monitoring"], False)

    check("Processing blocked",
          guard.get_status()["processing_allowed"], False)


    print("\nSCENARIO 3: Untrusted navigation")

    page, guard = create_guard()

    page.navigate(UNTRUSTED)

    check("Untrusted navigation rejected",
          guard.verify()["valid"], False)

    check("Navigation recorded",
          guard.get_status()["navigation_count"], 1)

    check("Blocked navigation recorded",
          guard.get_status()["blocked_navigation_count"], 1)

    check("Processing blocked",
          guard.get_status()["processing_allowed"], False)

    page.navigate(GREENHOUSE)

    check("Returning to trusted domain cannot restore session",
          guard.verify()["valid"], False)


    print("\nSCENARIO 4: Cross-platform navigation")

    page, guard = create_guard()

    page.navigate(LEVER)

    check("Different trusted platform rejected",
          guard.verify()["valid"], False)

    check("Cross-platform navigation recorded",
          guard.get_status()["blocked_navigation_count"], 1)


    print("\nSCENARIO 5: Same-domain navigation")

    page, guard = create_guard()

    page.navigate(GREENHOUSE + "?updated=true")

    check("Same-domain navigation invalidates session",
          guard.verify()["valid"], False)

    check("Document navigation recorded",
          guard.get_status()["navigation_count"], 1)

    check("Document navigation blocks processing",
          guard.get_status()["processing_allowed"], False)

    page, guard = create_guard()

    page.navigate(GREENHOUSE)

    check("Same-URL reload invalidates session",
          guard.verify()["valid"], False)


    print("\nSCENARIO 6: Child-frame navigation")

    page, guard = create_guard()

    page.navigate_child(UNTRUSTED)

    check("Unrelated child-frame navigation ignored",
          guard.verify()["valid"], True)

    check("Main navigation count unchanged",
          guard.get_status()["navigation_count"], 0)

    check("Child-frame control independently rejected",
          guard.verify_control(
              MockControl(UNTRUSTED)
          )["valid"], False)


    print("\nSCENARIO 7: URL verification fallback")

    page, guard = create_guard()

    page.url = GREENHOUSE + "#changed"

    check("Unreported URL change rejected",
          guard.verify()["valid"], False)

    check("Processing blocked",
          guard.get_status()["processing_allowed"], False)


    print("\nSCENARIO 8: Control verification")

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

    page.navigate(UNTRUSTED)

    check("Invalid session rejects trusted control",
          guard.verify_control(
              MockControl(GREENHOUSE)
          )["valid"], False)


    print("\nSCENARIO 9: Browser closure")

    page, guard = create_guard()

    page.close()

    check("Closed page invalidated",
          guard.verify()["valid"], False)

    check("Monitoring stopped",
          guard.get_status()["monitoring"], False)

    check("Navigation listener removed",
          len(page.listeners["framenavigated"]), 0)

    check("Close listener removed",
          len(page.listeners["close"]), 0)


    print("\nSCENARIO 10: Monitoring cleanup")

    page, guard = create_guard()

    guard.stop_monitoring()

    check("Stopped monitoring invalidates session",
          guard.verify()["valid"], False)

    check("Navigation listener removed",
          len(page.listeners["framenavigated"]), 0)

    check("Close listener removed",
          len(page.listeners["close"]), 0)

    check("Monitoring cannot restart invalidated session",
          guard.start_monitoring(), False)

    check("Processing remains blocked",
          guard.get_status()["processing_allowed"], False)

    page.navigate(UNTRUSTED)

    check("Removed listener receives no events",
          guard.get_status()["navigation_count"], 0)


    print("\n" + "=" * 65)
    print("NAVIGATION GUARD TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
