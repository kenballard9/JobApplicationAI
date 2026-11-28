
import json

from pathlib import Path
from playwright.sync_api import sync_playwright
from playwright.sync_api import Error as PlaywrightError
from screening_handler import detect_screening_questions


profile_path = (
    Path(__file__).resolve().parent
    / "config"
    / "applicant_profile.json"
)

with open(profile_path, "r", encoding="utf-8") as file:
    profile = json.load(file)


def get_active_page(context):
    """
    Retrieve the most recently opened page
    that has not been closed.
    """

    active_pages = [
        page for page in context.pages
        if not page.is_closed()
    ]

    if not active_pages:
        return None

    return active_pages[-1]


def main():

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=False
        )

        context = browser.new_context()
        page = context.new_page()

        try:

            url = input(
                "Enter application URL: "
            ).strip()

            print("\nOpening application website...")

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            print(f"Page title: {page.title()}")
            print(f"Page URL: {page.url}")

            input(
                "\nClick Apply in the browser."
                "\nWait until the application form appears."
                "\nKeep the browser open."
                "\nReturn to this terminal and press Enter..."
            )

            # Verify that the browser is still connected
            if not browser.is_connected():

                print("ERROR: Browser has been closed.")
                return

            # Retrieve the currently available pages
            print("\nChecking browser pages...")

            active_pages = [
                p for p in context.pages
                if not p.is_closed()
            ]

            print(f"Open pages: {len(active_pages)}")

            for index, active_page in enumerate(active_pages):

                print(
                    f"Page {index + 1}: "
                    f"{active_page.url}"
                )

            page = get_active_page(context)

            if page is None:

                print("ERROR: No active application page found.")
                return

            page.bring_to_front()

            page.wait_for_load_state(
                "domcontentloaded"
            )

            print("\nACTIVE PAGE VERIFICATION")
            print(f"Title: {page.title()}")
            print(f"URL: {page.url}")
            print(f"Page closed: {page.is_closed()}")
            print(f"Browser connected: {browser.is_connected()}")

            # Wait for application controls
            page.locator(
                'select, [role="combobox"], '
                'input[type="radio"], '
                'input[type="checkbox"]'
            ).first.wait_for(
                state="attached",
                timeout=15000
            )

            print("\nStarting screening detection...")

            enable_auto_fill = input(
                "\nAutomatically fill verified screening answers? (y/n): "
            ).strip().lower() == "y"

            questions = detect_screening_questions(
                page,
                profile,
                auto_fill=enable_auto_fill
            )

            print("\nScreening detection complete.")

            print(
                f"Total detected controls: "
                f"{len(questions)}"
            )

            input(
                "\nPress Enter to close the browser..."
            )

        except PlaywrightError as error:

            print("\nPLAYWRIGHT ERROR")
            print(error)

            print(
                f"Browser connected: "
                f"{browser.is_connected()}"
            )

            input("\nPress Enter to exit...")

        finally:

            if browser.is_connected():
                browser.close()


if __name__ == "__main__":
    main()
