
from playwright.sync_api import sync_playwright, TimeoutError

# Change this after inspecting Cricbuzz
SCORE_SELECTOR = 'span[class*="font-medium"][class*="truncate"]'

def capture_cricket_score():

    with sync_playwright() as p:

        # Headed mode: browser will be visible
        browser = p.chromium.launch(headless=False)

        page = browser.new_page()

        try:
            print("Opening Cricbuzz...")

            page.goto(
                "https://www.cricbuzz.com/",
                wait_until="domcontentloaded",
                timeout=60000
            )

            print("Waiting for live cricket score...")

            # Wait until the score element becomes visible
            score_element = page.locator(SCORE_SELECTOR).first

            score_element.wait_for(
                state="visible",
                timeout=20000
            )

            # Extract score text
            score = score_element.inner_text()

            print("\n========== LIVE CRICKET SCORE ==========")
            print(score)
            print("========================================")

            # Save screenshot
            page.screenshot(
                path="score.png",
                full_page=True
            )

            print("\nScreenshot saved as score.png")

        except TimeoutError:
            print("No live score found within the waiting period.")
            page.screenshot(path="score.png", full_page=True)
            print("Page screenshot saved as score.png")

        except Exception as error:
            print(f"An unexpected error occurred: {error}")

        finally:
            browser.close()


if __name__ == "__main__":
    capture_cricket_score()
