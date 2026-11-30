
import json

from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright
from playwright.sync_api import Error as PlaywrightError

from application_navigator import open_application
from form_filler import fill_fields
from screening_handler import detect_screening_questions


BASE_DIR = Path(__file__).resolve().parent


TRUSTED_DOMAINS = {
    "job-boards.greenhouse.io",
    "boards.greenhouse.io",
    "jobs.lever.co",
    "jobs.ashbyhq.com"
}


def is_trusted_url(url):

    try:

        parsed = urlparse(url)

        return (
            parsed.scheme == "https"
            and parsed.hostname in TRUSTED_DOMAINS
            and parsed.username is None
            and parsed.password is None
        )

    except ValueError:

        return False


def load_profile():

    profile_path = (
        BASE_DIR
        / "config"
        / "applicant_profile.json"
    )

    with open(profile_path, "r", encoding="utf-8") as file:

        profile = json.load(file)

    resume_path = Path(profile["resume_path"])

    if not resume_path.is_absolute():

        resume_path = BASE_DIR / resume_path

    profile["resume_path"] = str(resume_path.resolve())

    return profile


def print_header(title):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def verify_fields(detected_fields):

    verified_fields = []

    for item in detected_fields:

        try:

            element = item["element"]

            field_url = element.evaluate(
                "(element) => element.ownerDocument.location.href"
            )

            if is_trusted_url(field_url):

                verified_fields.append(item)

            else:

                print("Skipped field from untrusted document.")

        except PlaywrightError:

            print("Skipped unavailable field.")

    return verified_fields


def main():

    profile = load_profile()

    print_header("JOB APPLICATION AI - COMPLETE AUTOFILL TEST")

    url = input(
        "\nEnter application URL: "
    ).strip()

    if not is_trusted_url(url):

        print("ERROR: Unsupported application URL.")
        return

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=False,
            slow_mo=200
        )

        context = browser.new_context()
        page = context.new_page()

        try:

            # STEP 1: OPEN WEBSITE

            print_header("STEP 1 - OPENING WEBSITE")

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            if not is_trusted_url(page.url):

                print("ERROR: Unexpected website redirect.")
                return

            print(f"Page title: {page.title()}")
            print(f"Page URL: {page.url}")

            # STEP 2: FIND APPLICATION FORM

            print_header("STEP 2 - OPENING APPLICATION FORM")

            active_page, detected_fields = (
                open_application(page)
            )

            if active_page is None:

                print("ERROR: Application form not found.")
                return

            if not detected_fields:

                print("ERROR: No application fields detected.")
                return

            if not is_trusted_url(active_page.url):

                print("ERROR: Untrusted application destination.")
                return

            active_page.bring_to_front()

            print(f"Application URL: {active_page.url}")

            print(
                f"Application fields detected: "
                f"{len(detected_fields)}"
            )

            # STEP 3: VERIFY APPLICATION FIELDS

            print_header("STEP 3 - VERIFYING APPLICATION FIELDS")

            verified_fields = verify_fields(
                detected_fields
            )

            if not verified_fields:

                print("ERROR: No verified application fields.")
                return

            print(
                f"Verified application fields: "
                f"{len(verified_fields)}"
            )

            # STEP 4: FILL PRIMARY APPLICATION FIELDS

            print_header("STEP 4 - FILLING PRIMARY FIELDS")

            if not is_trusted_url(active_page.url):

                print("ERROR: Application URL changed.")
                return

            primary_filled, primary_skipped = fill_fields(
                verified_fields,
                profile
            )

            print("\nPRIMARY FIELD RESULTS")

            print(
                f"Primary fields filled:  "
                f"{primary_filled}"
            )

            print(
                f"Primary fields skipped: "
                f"{primary_skipped}"
            )

            # STEP 5: FILL SCREENING QUESTIONS

            print_header("STEP 5 - FILLING SCREENING QUESTIONS")

            if not is_trusted_url(active_page.url):

                print("ERROR: Application URL changed.")
                return

            questions = detect_screening_questions(
                active_page,
                profile,
                auto_fill=True
            )

            screening_detected = len(questions)

            screening_answered = sum(
                question.get("answer") is not None
                for question in questions
            )

            screening_filled = sum(
                question.get("selection_successful") is True
                for question in questions
            )

            screening_manual = (
                screening_detected - screening_filled
            )

            # STEP 6: PRINT MANUAL REVIEW QUESTIONS

            print_header("STEP 6 - MANUAL REVIEW QUESTIONS")

            for question in questions:

                if question.get(
                    "selection_successful"
                ) is not True:

                    print(
                        f"Question: "
                        f"{question.get('question', 'Unknown')}"
                    )

                    print(
                        f"Control: "
                        f"{question.get('control_type', 'Unknown')}"
                    )

                    print(
                        f"Answer: "
                        f"{question.get('answer')}"
                    )

                    print(
                        f"Options: "
                        f"{question.get('options', [])}"
                    )

                    print("-" * 60)

            # STEP 7: FINAL RESULTS

            print_header("FINAL APPLICATION SUMMARY")

            print("\nPRIMARY APPLICATION FIELDS")

            print(
                f"Fields filled:      "
                f"{primary_filled}"
            )

            print(
                f"Fields skipped:     "
                f"{primary_skipped}"
            )

            print("\nSCREENING QUESTIONS")

            print(
                f"Questions detected: "
                f"{screening_detected}"
            )

            print(
                f"Answers available:  "
                f"{screening_answered}"
            )

            print(
                f"Successfully filled: "
                f"{screening_filled}"
            )

            print(
                f"Manual review:      "
                f"{screening_manual}"
            )

            print("\nOVERALL RESULTS")

            print(
                f"Total fields filled: "
                f"{primary_filled + screening_filled}"
            )

            print("\nApplication has NOT been submitted.")

            print("=" * 60)

            input(
                "\nPress Enter to close the browser..."
            )

        except PlaywrightError as error:

            print_header("PLAYWRIGHT ERROR")

            print(error)

            input("\nPress Enter to exit...")

        except Exception as error:

            print_header("APPLICATION ERROR")

            print(
                f"{type(error).__name__}: {error}"
            )

            input("\nPress Enter to exit...")

        finally:

            if browser.is_connected():

                browser.close()


if __name__ == "__main__":

    main()
