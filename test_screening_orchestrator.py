from copy import deepcopy

from screening_orchestrator import (
    monitor_form,
    validate_settings
)

from test_conditional_handler import (
    make_field,
    make_state
)


class FakePage:

    def __init__(
        self,
        states,
        closed=False,
        close_after=None,
        navigate_after=None,
        error_after=None
    ):

        self.states = states
        self.index = 0
        self.closed = closed

        self.close_after = close_after
        self.navigate_after = navigate_after
        self.error_after = error_after

        self.wait_count = 0

        self.url = "https://example.test/application"

    def is_closed(self):

        return self.closed

    def wait_for_timeout(self, milliseconds):

        self.wait_count += 1

        if self.wait_count == self.close_after:

            self.closed = True

        if self.wait_count == self.navigate_after:

            self.url = "https://example.test/other"

    def capture(self):

        if self.index == self.error_after:

            raise RuntimeError(
                "Simulated capture error"
            )

        index = min(
            self.index,
            len(self.states) - 1
        )

        self.index += 1

        return deepcopy(
            self.states[index]
        )


def capture_fake_state(page):

    return page.capture()


def run_monitor(page, **settings):

    settings.setdefault("max_scans", 10)
    settings.setdefault("scan_delay_ms", 1)
    settings.setdefault("stable_scans", 3)

    return monitor_form(
        page,
        capture_state=capture_fake_state,
        **settings
    )


def main():

    passed = 0
    failed = 0

    def check(name, actual, expected):

        nonlocal passed, failed

        success = actual == expected

        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\n{status}: {name}")
        print(f"Expected: {expected}")
        print(f"Actual:   {actual}")

    print("=" * 65)
    print("SCREENING ORCHESTRATOR TEST")
    print("=" * 65)

    base = make_state(
        make_field(key="a")
    )

    revealed = make_state(
        make_field(key="a"),
        make_field(key="b")
    )

    answered = make_state(
        make_field(
            key="a",
            answered=True
        ),
        make_field(key="b")
    )

    # STABLE FORM: 5 checks

    result = run_monitor(
        FakePage([base])
    )

    check(
        "Stable form status",
        result["status"],
        "STABILIZED"
    )

    check(
        "Stable form flag",
        result["stabilized"],
        True
    )

    check(
        "Stable form scan count",
        result["scan_count"],
        3
    )

    check(
        "Consecutive stable scans",
        result["consecutive_stable_scans"],
        3
    )

    check(
        "Stable form change count",
        result["change_count"],
        0
    )

    # NEW FIELD: 5 checks

    result = run_monitor(
        FakePage([base, revealed])
    )

    check(
        "Changed form stabilizes",
        result["status"],
        "STABILIZED"
    )

    check(
        "Changed form scan count",
        result["scan_count"],
        4
    )

    check(
        "One changed scan",
        result["change_count"],
        1
    )

    check(
        "New evaluation event",
        result["evaluation_event_count"],
        1
    )

    check(
        "Final form state preserved",
        result["final_state"],
        revealed
    )

    # DELAYED CHANGE: 4 checks

    result = run_monitor(
        FakePage([
            base,
            base,
            base,
            revealed
        ])
    )

    check(
        "Delayed change detected",
        result["change_count"],
        1
    )

    check(
        "Delayed change resets stable count",
        result["history"][2]["stable_count"],
        0
    )

    check(
        "Delayed form scan count",
        result["scan_count"],
        6
    )

    check(
        "Delayed form stabilizes",
        result["stabilized"],
        True
    )

    # MULTIPLE CHANGES: 4 checks

    result = run_monitor(
        FakePage([
            base,
            revealed,
            answered
        ])
    )

    check(
        "Multiple changes detected",
        result["change_count"],
        2
    )

    check(
        "Multiple changes scan count",
        result["scan_count"],
        5
    )

    check(
        "Multiple changes final state",
        result["final_state"],
        answered
    )

    check(
        "Answered field preserved",
        result["history"][1]["events"][0]["action"],
        "PRESERVE"
    )

    # CONTINUALLY CHANGING FORM: 4 checks

    result = run_monitor(
        FakePage([
            base,
            revealed,
            base,
            revealed,
            base,
            revealed
        ]),
        max_scans=5
    )

    check(
        "Unstable form stops",
        result["status"],
        "MAX_SCANS_REACHED"
    )

    check(
        "Maximum scan limit respected",
        result["scan_count"],
        5
    )

    check(
        "Unstable form flag",
        result["stabilized"],
        False
    )

    check(
        "All unstable scans changed",
        result["change_count"],
        5
    )

    # PAGE CLOSURE: 4 checks

    result = run_monitor(
        FakePage([base], closed=True)
    )

    check(
        "Initially closed page",
        result["status"],
        "PAGE_CLOSED"
    )

    check(
        "Initially closed page scan count",
        result["scan_count"],
        0
    )

    result = run_monitor(
        FakePage(
            [base],
            close_after=2
        )
    )

    check(
        "Page closes during monitoring",
        result["status"],
        "PAGE_CLOSED"
    )

    check(
        "Closed page completed scans",
        result["scan_count"],
        1
    )

    # NAVIGATION: 2 checks

    result = run_monitor(
        FakePage(
            [base],
            navigate_after=2
        )
    )

    check(
        "Unexpected navigation detected",
        result["status"],
        "PAGE_NAVIGATED"
    )

    check(
        "Navigation stops scanning",
        result["scan_count"],
        1
    )

    # CAPTURE ERRORS: 4 checks

    result = run_monitor(
        FakePage(
            [base],
            error_after=0
        )
    )

    check(
        "Initial capture error",
        result["status"],
        "ERROR"
    )

    check(
        "Initial error scan count",
        result["scan_count"],
        0
    )

    result = run_monitor(
        FakePage(
            [base],
            error_after=2
        )
    )

    check(
        "Later capture error",
        result["status"],
        "ERROR"
    )

    check(
        "Completed scans before error",
        result["scan_count"],
        1
    )

    # CLEARED ANSWER: 2 checks

    result = run_monitor(
        FakePage([
            answered,
            revealed
        ])
    )

    check(
        "Cleared answer review event",
        result["manual_review_event_count"],
        1
    )

    check(
        "Cleared answer not queued for autofill",
        result["evaluation_event_count"],
        0
    )

    # CUSTOM SETTINGS: 3 checks

    result = run_monitor(
        FakePage([base]),
        stable_scans=1
    )

    check(
        "Single stable scan configuration",
        result["scan_count"],
        1
    )

    page = FakePage([base])

    result = run_monitor(
        page,
        scan_delay_ms=0
    )

    check(
        "Zero delay skips waiting",
        page.wait_count,
        0
    )

    check(
        "Zero delay still stabilizes",
        result["stabilized"],
        True
    )

    # INVALID SETTINGS: 8 checks

    invalid_settings = [
        (0, 500, 1),
        (-1, 500, 1),
        (10, -1, 3),
        (10, 500, 0),
        (2, 500, 3),
        (True, 500, 1),
        (10, 1.5, 3),
        (10, 500, "3")
    ]

    for settings in invalid_settings:

        rejected = False

        try:

            validate_settings(*settings)

        except ValueError:

            rejected = True

        check(
            f"Invalid settings rejected: {settings}",
            rejected,
            True
        )

    # STATE PRESERVATION: 3 checks

    states = [base, revealed, answered]
    original = deepcopy(states)

    result = run_monitor(
        FakePage(states)
    )

    check(
        "Original states unchanged",
        states,
        original
    )

    check(
        "Initial state preserved",
        result["initial_state"],
        base
    )

    check(
        "History matches completed scan count",
        len(result["history"]),
        result["scan_count"]
    )

    print("\n" + "=" * 65)
    print("SCREENING ORCHESTRATOR TEST SUMMARY")
    print("=" * 65)

    print(f"Tests performed: {passed + failed}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")

    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
