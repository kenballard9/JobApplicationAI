import re
import sys
import time
import subprocess

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


TEST_SUITES = [

    ("Applicant Knowledge", "test_knowledge.py"),

    ("Skill Detection", "test_question_matcher.py"),

    ("Question Classification", "test_question_classifier.py"),

    ("Experience Retrieval", "test_experience_retrieval.py"),

    ("Qualification Retrieval", "test_qualification_retrieval.py"),

    ("Ambiguity Handling", "test_ambiguity_handler.py"),

    ("Screening Form Fill", "test_screening_fill.py"),

    ("Answer Engine Integration", "test_answer_engine_integration.py"),
    ("Knowledge-Based Form Fill", "test_knowledge_screening_fill.py"),
    ("Contextual Question Matching", "test_contextual_matcher.py"),
    ("Contextual Answer Integration", "test_contextual_integration.py"),
    ("Contextual Browser Autofill", "test_contextual_browser.py"),
    ("Compensation Handler", "test_compensation_handler.py"),
    ("Compensation Intent", "test_compensation_intent.py"),
    ("Compensation Integration", "test_compensation_integration.py"),
    ("Compensation Browser Autofill", "test_compensation_browser.py"),
    ("Travel Handler", "test_travel_handler.py"),
    ("Travel Intent", "test_travel_intent.py"),
    ("Travel Integration", "test_travel_integration.py"),
    ("Travel Browser Autofill", "test_travel_browser.py"),
    ("Job Context", "test_job_context.py"),
    ("Source Intent", "test_source_intent.py"),
    ("Source Option Matcher", "test_source_option_matcher.py"),
    ("Source Integration", "test_source_integration.py"),
    ("Source Browser Autofill", "test_source_browser.py"),
    ("Form State Detection", "test_form_state.py"),
    ("Conditional Handler", "test_conditional_handler.py"),
    ("Screening Orchestrator", "test_screening_orchestrator.py"),
    ("Processing History", "test_processing_history.py"),
    ("Radio Group Protection", "test_radio_group_handler.py"),
    ("Radio Group Browser", "test_radio_group_browser.py"),
    ("Radio Group Safety", "test_radio_group_safety.py"),
    ("Session Identity Protection", "test_session_identity.py"),
    ("Conditional Intent", "test_conditional_intent.py"),
    ("Parent Question Identification", "test_parent_question_handler.py"),
    ("Parent Answer Verification", "test_parent_answer_verifier.py"),
    ("Conditional Dependency Integration", "test_conditional_dependency.py"),
    ("Targeted Native Autofill", "test_targeted_native.py"),
    ("Targeted Radio Autofill", "test_targeted_radio.py"),
    ("Targeted Custom Dropdown Autofill", "test_targeted_dropdown.py"),
    ("React-Style Dropdown State", "test_dropdown_state.py"),
    ("Unified Screening Executor", "test_screening_executor.py"),
    ("Dynamic Screening Executor", "test_dynamic_executor.py"),
    ("Historical Answer Protection", "test_executor_protection.py"),
    ("Answer Retention Reporting", "test_answer_retention.py"),
    ("Manual Review Reporting", "test_manual_review_reporting.py"),
    ("Manual Review Edge Cases", "test_manual_review_edge_cases.py"),
    ("Processing Limit Boundaries", "test_processing_limits.py"),
    ("Dynamic Processing Limits", "test_dynamic_processing_limits.py"),
    ("Primary Field Classification", "test_primary_field_handler.py"),
    ("Primary Field Browser Exclusion", "test_primary_exclusion.py"),
    ("Trusted Domain Validation", "test_trusted_domains.py"),
    ("Browser Domain Guard", "test_browser_domain_guard.py"),
    ("Navigation Guard", "test_navigation_guard.py"),
    ("Browser Security", "test_browser_security.py"),
    ("Application Scope Identification", "test_application_scope.py"),
    ("Persistent Form Identity", "test_form_identity_guard.py"),
    ("Dynamic Application Scope", "test_dynamic_scope_guard.py"),
    ("Browser Application Scope", "test_browser_scope.py")

]


def extract_count(output, label):

    matches = re.findall(
        rf"{re.escape(label)}\s*:\s*(\d+)",
        output,
        re.IGNORECASE
    )

    if matches:
        return int(matches[-1])

    return None


def run_test_suite(name, filename):

    path = BASE_DIR / filename

    start_time = time.perf_counter()

    if not path.exists():

        return {
            "name": name,
            "filename": filename,
            "status": "MISSING",
            "performed": None,
            "passed": None,
            "failed": None,
            "duration": 0,
            "output": "Test file not found"
        }

    try:

        process = subprocess.run(
            [sys.executable, str(path)],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120
        )

        output = process.stdout + "\n" + process.stderr

        performed = extract_count(
            output,
            "Tests performed"
        )

        passed = extract_count(
            output,
            "Tests passed"
        )

        failed = extract_count(
            output,
            "Tests failed"
        )

        if process.returncode != 0 or (
            failed is not None and failed > 0
        ):

            status = "FAILED"

        elif (
            performed is None
            or passed is None
            or failed is None
        ):

            status = "UNVERIFIED"

        elif performed == passed + failed and performed > 0:

            status = "PASSED"

        else:

            status = "UNVERIFIED"

        return {
            "name": name,
            "filename": filename,
            "status": status,
            "performed": performed,
            "passed": passed,
            "failed": failed,
            "duration": time.perf_counter() - start_time,
            "output": output
        }

    except subprocess.TimeoutExpired:

        return {
            "name": name,
            "filename": filename,
            "status": "TIMEOUT",
            "performed": None,
            "passed": None,
            "failed": None,
            "duration": time.perf_counter() - start_time,
            "output": "Test exceeded 120 seconds"
        }


def main():

    start_time = time.perf_counter()

    results = []

    print("=" * 75)
    print("JOB APPLICATION AI - COMPREHENSIVE TEST RUNNER")
    print("=" * 75)

    for name, filename in TEST_SUITES:

        print(f"\nRunning: {name}", flush=True)

        result = run_test_suite(
            name,
            filename
        )

        results.append(result)

        print(f"Status: {result['status']}")
        print(f"Duration: {result['duration']:.2f} seconds")

        if result["status"] != "PASSED":

            print(result["output"])

    print("\n" + "=" * 75)
    print("TEST SUITE SUMMARY")
    print("=" * 75)

    for result in results:

        print(
            f"{result['name']:<32}"
            f"{result['status']:<14}"
            f"{result['duration']:>8.2f}s"
        )

    suites_passed = sum(
        result["status"] == "PASSED"
        for result in results
    )

    suites_not_passed = len(results) - suites_passed

    tests_performed = sum(
        result["performed"] or 0
        for result in results
    )

    tests_passed = sum(
        result["passed"] or 0
        for result in results
    )

    tests_failed = sum(
        result["failed"] or 0
        for result in results
    )

    duration = time.perf_counter() - start_time

    print("\n" + "=" * 75)
    print("FINAL COMPREHENSIVE TEST SUMMARY")
    print("=" * 75)

    print(f"Test suites performed:  {len(results)}")
    print(f"Test suites passed:     {suites_passed}")
    print(f"Test suites not passed: {suites_not_passed}")

    print()

    print(f"Reported tests performed: {tests_performed}")
    print(f"Reported tests passed:    {tests_passed}")
    print(f"Reported tests failed:    {tests_failed}")

    print(f"Total execution time:     {duration:.2f} seconds")

    print("=" * 75)

    if suites_not_passed:

        print("RESULT: REVIEW REQUIRED")

        raise SystemExit(1)

    print("RESULT: ALL TEST SUITES PASSED")


if __name__ == "__main__":

    main()
