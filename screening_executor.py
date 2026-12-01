from screening_orchestrator import validate_settings
from processing_history import ProcessingHistory
from radio_group_handler import capture_logical_form_state
from radio_group_safety import RadioGroupSafety
from session_identity import SessionIdentityGuard
from navigation_guard import NavigationGuard
from dynamic_scope_guard import DynamicScopeGuard
from conditional_handler import analyze_conditional_changes
from conditional_dependency import evaluate_dependency
from targeted_screening import process_targeted_field
from primary_field_handler import is_primary_field
from form_state import create_fingerprint


def classify_review_reason(reason):

    text = str(reason).lower()

    if "reappeared" in text:
        return "FIELD_REAPPEARED"

    if "cleared" in text:
        return "ANSWER_CLEARED"

    if "changed" in text:
        return "FIELD_CHANGED"

    if any(word in text for word in (
        "conditional",
        "parent",
        "dependency"
    )):
        return "CONDITIONAL"

    if any(word in text for word in (
        "protected",
        "protection",
        "blocked"
    )):
        return "PROTECTED_FIELD"

    return "OTHER"


def execute_screening(
    page,
    profile,
    job_context=None,
    auto_fill=False,
    max_scans=150,
    scan_delay_ms=500,
    stable_scans=3,
    max_attempts=100,
    enforce_trusted_domain=False,
    enforce_application_scope=False
):

    validate_settings(
        max_scans,
        scan_delay_ms,
        stable_scans
    )

    history = ProcessingHistory(max_attempts)
    radio_safety = RadioGroupSafety()

    results = []
    review = {}
    observed_answers = set()
    removed_keys = set()
    excluded_primary_keys = set()

    previous = None
    current = None

    scans = 0
    stable_count = 0
    guard = None
    navigation_guard = None
    scope_guard = None
    excluded_scope_keys = set()

    def finish(status, reason):

        filled_keys = {
            item["field_key"]
            for item in results
            if item["status"] == "FILLED"
        }

        retention_verified = (
            status == "STABILIZED"
            and current is not None
        )

        retained_keys = set()
        cleared_keys = set()
        missing_keys = set()

        if retention_verified:

            final_fields = {
                field["key"]: field
                for field in current["fields"]
            }

            for key in filled_keys:

                if key not in final_fields:
                    missing_keys.add(key)

                elif final_fields[key].get("answered"):
                    retained_keys.add(key)

                else:
                    cleared_keys.add(key)

        candidate_reporting_verified = (
            current is not None
            and status in {
                "STABILIZED",
                "MAX_ATTEMPTS_REACHED"
            }
        )

        remaining_candidates = []
        limit_deferred_fields = []

        if candidate_reporting_verified:

            for field in current["fields"]:

                decision = history.can_process(field)

                if decision["action"] not in {
                    "PROCESS",
                    "LIMIT_REACHED"
                }:
                    continue

                candidate = {
                    "field_key": field["key"],
                    "question": field.get("question", ""),
                    "required": field.get("required", False),
                    "decision": decision["action"],
                    "reason": decision["reason"]
                }

                remaining_candidates.append(candidate)

                if decision["action"] == "LIMIT_REACHED":
                    limit_deferred_fields.append(candidate.copy())

        return {
            "status": status,
            "reason": reason,
            "auto_fill": auto_fill,
            "application_scope_enabled":
                enforce_application_scope,
            "application_scope":
                scope_guard.get_status()
                if scope_guard is not None
                else None,
            "excluded_scope_count":
                len(excluded_scope_keys),
            "domain_enforcement_enabled":
                enforce_trusted_domain,
            "domain_security":
                navigation_guard.get_status()
                if navigation_guard is not None
                else None,
            "excluded_primary_count": len(excluded_primary_keys),
            "candidate_reporting_verified": candidate_reporting_verified,
            "attempt_budget_exhausted": (
                history.get_summary()["limit_reached"]
            ),
            "remaining_candidate_count": (
                len(remaining_candidates)
                if candidate_reporting_verified else None
            ),
            "remaining_candidates": (
                remaining_candidates
                if candidate_reporting_verified else None
            ),
            "limit_deferred_count": (
                len(limit_deferred_fields)
                if candidate_reporting_verified else None
            ),
            "limit_deferred_fields": (
                limit_deferred_fields
                if candidate_reporting_verified else None
            ),
            "stabilized": status == "STABILIZED",
            "scan_count": scans,
            "consecutive_stable_scans": stable_count,
            "results": results,
            "manual_review": list(review.values()),
            "manual_review_count": len(review),
            "manual_review_categories": {
                category: sum(
                    entry["category"] == category
                    for entry in review.values()
                )
                for category in sorted({
                    entry["category"]
                    for entry in review.values()
                })
            },
            "filled_count": sum(
                item["status"] == "FILLED"
                for item in results
            ),
            "answer_found_count": sum(
                item["status"] == "ANSWER_FOUND"
                for item in results
            ),
            "retention_verified": retention_verified,
            "retained_answer_count": (
                len(retained_keys)
                if retention_verified else None
            ),
            "cleared_answer_count": (
                len(cleared_keys)
                if retention_verified else None
            ),
            "missing_answer_count": (
                len(missing_keys)
                if retention_verified else None
            ),
            "history": history.get_summary(),
            "final_state": current
        }

    def flag_review(field, reason, category=None):

        key = field["key"]

        category = category or classify_review_reason(reason)

        history.block_field(key, reason)

        if key not in review:

            review[key] = {
                "field_key": key,
                "question": field.get("question", ""),
                "reason": reason,
                "category": category,
                "reasons": [],
                "categories": []
            }

        entry = review[key]

        if reason not in entry["reasons"]:
            entry["reasons"].append(reason)

        if category not in entry["categories"]:
            entry["categories"].append(category)

    try:

        if page.is_closed():
            return finish(
                "PAGE_CLOSED",
                "Browser page is closed"
            )

        if enforce_trusted_domain:

            navigation_guard = NavigationGuard(page)

            security = navigation_guard.verify()

            if not security["valid"]:

                return finish(
                    "SECURITY_BLOCKED",
                    security["reason"]
                )

        guard = SessionIdentityGuard(page)

        if enforce_application_scope:

            scope_guard = DynamicScopeGuard(page)

            scope_status = scope_guard.refresh()

            if not scope_status["valid"]:

                return finish(
                    "SCOPE_BLOCKED",
                    scope_status["reason"]
                )

        for scan_number in range(1, max_scans + 1):

            if page.is_closed():
                return finish(
                    "PAGE_CLOSED",
                    "Browser page closed"
                )

            if not guard.verify_scope()["processing_allowed"]:
                return finish(
                    "SESSION_INVALIDATED",
                    guard.get_status()["reason"]
                )

            if scans and scan_delay_ms:
                page.wait_for_timeout(scan_delay_ms)

            if navigation_guard is not None:

                security = navigation_guard.verify()

                if not security["valid"]:

                    return finish(
                        "SECURITY_BLOCKED",
                        security["reason"]
                    )

            current = capture_logical_form_state(page)
            scans += 1

            if not guard.inspect_state(current)["processing_allowed"]:
                return finish(
                    "SESSION_INVALIDATED",
                    guard.get_status()["reason"]
                )

            # Restrict screening to the original application.

            if scope_guard is not None:

                scoped_state = scope_guard.capture_scoped_state()

                if scoped_state is None:

                    return finish(
                        "SCOPE_BLOCKED",
                        scope_guard.get_status()["reason"]
                    )

                scoped_keys = {
                    field["key"]
                    for field in scoped_state["fields"]
                }

                excluded_scope_keys.update(
                    field["key"]
                    for field in current["fields"]
                    if field["key"] not in scoped_keys
                )

                current = scoped_state

            # Identify primary fields before screening.
            # Preserve exclusions throughout the session.

            for field in current["fields"]:

                if is_primary_field(field):

                    excluded_primary_keys.add(
                        field["key"]
                    )

            # Keep the complete snapshot available to
            # the session guard, but filter screening fields.

            screening_fields = [
                field
                for field in current["fields"]
                if field["key"] not in excluded_primary_keys
            ]

            current = {
                **current,
                "fields": screening_fields,
                "field_count": len(screening_fields),
                "visible_count": sum(
                    field["visible"]
                    for field in screening_fields
                ),
                "actionable_count": sum(
                    field["actionable"]
                    for field in screening_fields
                ),
                "answered_count": sum(
                    field["answered"]
                    for field in screening_fields
                ),
                "fingerprint": create_fingerprint(
                    screening_fields
                )
            }

            # Remove any earlier review entry if a field
            # is subsequently identified as primary.

            for key in excluded_primary_keys:
                review.pop(key, None)

            radio_events = radio_safety.observe(current)
            history.apply_events(radio_events)

            fields = current["fields"]

            indexed = {
                field["key"]: field
                for field in fields
            }

            changed = previous is None

            if previous is not None:

                changes = analyze_conditional_changes(
                    previous,
                    current
                )

                changed = changes["has_changed"]

                history.apply_events(changes["events"])

                for event in changes["events"]:

                    key = event["key"]

                    if event["action"] == "REMOVE":
                        removed_keys.add(key)

                    if (
                        event["action"] == "REVIEW"
                        and key in indexed
                    ):
                        event_category = {
                            "field_definition_changed": "FIELD_CHANGED",
                            "answer_cleared": "ANSWER_CLEARED"
                        }.get(event.get("event_type"))

                        flag_review(
                            indexed[key],
                            event["reason"],
                            category=event_category
                        )

            for field in fields:

                key = field["key"]

                if key in removed_keys:
                    flag_review(
                        field,
                        "Previously removed field reappeared"
                    )
                    continue

                if field.get("answered"):

                    observed_answers.add(key)

                    if history.get_record(key) is None:
                        history.block_field(
                            key,
                            "Existing answer protected"
                        )

                    continue

                if key in observed_answers:

                    flag_review(
                        field,
                        "Previously observed answer was cleared"
                    )

                    continue

                if field.get("requires_manual_review"):

                    flag_review(
                        field,
                        "Protected field"
                    )

                elif radio_safety.is_protected(key):

                    flag_review(
                        field,
                        radio_safety.get_reason(key)
                        or "Protected radio group"
                    )

            # Capture history-based review decisions
            # before building the processing queue.

            for field in fields:

                if field.get("answered"):
                    continue

                if not field.get("actionable"):
                    continue

                if field["key"] in review:
                    continue

                decision = history.can_process(field)

                if decision["action"] == "REVIEW":

                    flag_review(
                        field,
                        decision["reason"]
                    )

            previous = current

            queue = history.build_queue(current)

            if not queue:

                limit_deferred_fields = [
                    field
                    for field in fields
                    if history.can_process(field)["action"]
                    == "LIMIT_REACHED"
                ]

                if limit_deferred_fields:

                    return finish(
                        "MAX_ATTEMPTS_REACHED",
                        "Processing limit reached with "
                        f"{len(limit_deferred_fields)} "
                        "unprocessed candidate fields"
                    )

                if changed:
                    stable_count = 0
                else:
                    stable_count += 1

                if stable_count >= stable_scans:

                    return finish(
                        "STABILIZED",
                        "No additional eligible fields"
                    )

                continue

            stable_count = 0

            # Process only one field before rescanning.

            field = queue[0]
            key = field["key"]

            dependency = evaluate_dependency(
                page,
                key,
                fields,
                guard
            )

            if dependency["action"] != "STANDALONE":

                flag_review(
                    field,
                    dependency["reason"]
                )

                continue

            reservation = history.reserve_attempt(field)

            if not reservation["allowed"]:
                continue

            if navigation_guard is not None:

                security = navigation_guard.verify()

                if not security["valid"]:

                    history.record_outcome(
                        field["key"],
                        "SKIPPED"
                    )

                    return finish(
                        "SECURITY_BLOCKED",
                        security["reason"]
                    )

            if scope_guard is not None:

                if not scope_guard.is_field_allowed(field):

                    history.record_outcome(
                        field["key"],
                        "SKIPPED"
                    )

                    return finish(
                        "SCOPE_BLOCKED",
                        "Target field failed scope verification"
                    )

            outcome = process_targeted_field(
                page,
                profile,
                key,
                guard,
                job_context=job_context,
                auto_fill=auto_fill,
                navigation_guard=navigation_guard
            )

            if navigation_guard is not None:

                security = navigation_guard.verify()

                if (
                    not security["valid"]
                    or outcome.get("status") == "SECURITY_BLOCKED"
                ):

                    history.record_outcome(
                        field["key"],
                        "FAILED"
                    )

                    return finish(
                        "SECURITY_BLOCKED",
                        outcome.get("reason")
                        if security["valid"]
                        else security["reason"]
                    )


            status = outcome["status"]

            # Avoid storing raw applicant answers
            # in the executor's result history.

            results.append({
                "field_key": key,
                "question": field.get("question", ""),
                "status": status,
                "reason": outcome["reason"],
                "answer_source": outcome.get("answer_source")
            })

            if status == "FILLED":

                history.record_outcome(key, "FILLED")
                observed_answers.add(key)

            elif status == "ANSWER_FOUND":

                # Dry-run evaluation completed.
                # No browser field was modified.

                history.record_outcome(key, "ANSWER_FOUND")

            elif status == "PRESERVED":

                history.record_outcome(key, "PRESERVED")
                observed_answers.add(key)

                history.block_field(
                    key,
                    "Existing answer protected"
                )

            elif status == "NO_ANSWER":

                history.record_outcome(key, "NO_ANSWER")
                flag_review(
                    field,
                    outcome["reason"],
                    "NO_ANSWER"
                )

            elif status == "SKIPPED":

                history.record_outcome(key, "SKIPPED")

            elif status == "FAILED":

                history.record_outcome(key, "FAILED")
                flag_review(
                    field,
                    outcome["reason"],
                    "FILL_FAILED"
                )

            else:

                history.record_outcome(key, "MANUAL_REVIEW")
                flag_review(field, outcome["reason"])

        return finish(
            "MAX_SCANS_REACHED",
            "Scanning limit reached"
        )

    except Exception as error:

        return finish(
            "ERROR",
            f"{type(error).__name__}: {error}"
        )

    finally:

        if scope_guard is not None:

            scope_guard.close()

        if navigation_guard is not None:

            navigation_guard.stop_monitoring()
