from form_state import capture_form_state

from conditional_handler import (
    analyze_conditional_changes
)


DEFAULT_MAX_SCANS = 10
DEFAULT_SCAN_DELAY_MS = 500
DEFAULT_STABLE_SCANS = 3


def validate_settings(
    max_scans,
    scan_delay_ms,
    stable_scans
):

    settings = {
        "max_scans": max_scans,
        "scan_delay_ms": scan_delay_ms,
        "stable_scans": stable_scans
    }

    for name, value in settings.items():

        if type(value) is not int:

            raise ValueError(
                f"{name} must be an integer"
            )

    if max_scans < 1:
        raise ValueError(
            "max_scans must be at least 1"
        )

    if scan_delay_ms < 0:
        raise ValueError(
            "scan_delay_ms cannot be negative"
        )

    if stable_scans < 1:
        raise ValueError(
            "stable_scans must be at least 1"
        )

    if stable_scans > max_scans:
        raise ValueError(
            "stable_scans cannot exceed max_scans"
        )


def create_result(
    status,
    reason,
    scans,
    stable_count,
    history,
    initial_state,
    final_state
):

    return {
        "status": status,
        "reason": reason,
        "stabilized": status == "STABILIZED",
        "scan_count": scans,
        "consecutive_stable_scans": stable_count,
        "history": history,
        "initial_state": initial_state,
        "final_state": final_state,

        "change_count": sum(
            item["has_changed"]
            for item in history
        ),

        "evaluation_event_count": sum(
            item["evaluation_count"]
            for item in history
        ),

        "manual_review_event_count": sum(
            item["manual_review_count"]
            for item in history
        )
    }


def monitor_form(
    page,
    max_scans=DEFAULT_MAX_SCANS,
    scan_delay_ms=DEFAULT_SCAN_DELAY_MS,
    stable_scans=DEFAULT_STABLE_SCANS,
    capture_state=None
):

    validate_settings(
        max_scans,
        scan_delay_ms,
        stable_scans
    )

    if capture_state is None:
        capture_state = capture_form_state

    history = []

    scans = 0
    stable_count = 0

    initial_state = None
    previous_state = None

    try:

        if page.is_closed():

            return create_result(
                "PAGE_CLOSED",
                "Browser page is closed",
                scans,
                stable_count,
                history,
                initial_state,
                previous_state
            )

        initial_url = page.url

        initial_state = capture_state(page)
        previous_state = initial_state

        for scan_number in range(
            1, max_scans + 1
        ):

            if page.is_closed():

                return create_result(
                    "PAGE_CLOSED",
                    "Browser page closed during scanning",
                    scans,
                    stable_count,
                    history,
                    initial_state,
                    previous_state
                )

            if scan_delay_ms:

                page.wait_for_timeout(
                    scan_delay_ms
                )

            if page.is_closed():

                return create_result(
                    "PAGE_CLOSED",
                    "Browser page closed while waiting",
                    scans,
                    stable_count,
                    history,
                    initial_state,
                    previous_state
                )

            if page.url != initial_url:

                return create_result(
                    "PAGE_NAVIGATED",
                    "Application URL changed",
                    scans,
                    stable_count,
                    history,
                    initial_state,
                    previous_state
                )

            current_state = capture_state(page)

            changes = analyze_conditional_changes(
                previous_state,
                current_state
            )

            scans += 1

            if changes["has_changed"]:

                stable_count = 0

            else:

                stable_count += 1

            history.append({
                "scan_number": scan_number,
                "has_changed": changes["has_changed"],
                "stable_count": stable_count,
                "event_count": changes["event_count"],
                "evaluation_count":
                    changes["evaluation_count"],
                "manual_review_count":
                    changes["manual_review_count"],
                "events": changes["events"]
            })

            previous_state = current_state

            if stable_count >= stable_scans:

                return create_result(
                    "STABILIZED",
                    "Required consecutive stable scans reached",
                    scans,
                    stable_count,
                    history,
                    initial_state,
                    previous_state
                )

        return create_result(
            "MAX_SCANS_REACHED",
            "Form did not stabilize within scan limit",
            scans,
            stable_count,
            history,
            initial_state,
            previous_state
        )

    except Exception as error:

        status = (
            "PAGE_CLOSED"
            if page.is_closed()
            else "ERROR"
        )

        return create_result(
            status,
            f"Scanning stopped: {type(error).__name__}",
            scans,
            stable_count,
            history,
            initial_state,
            previous_state
        )
