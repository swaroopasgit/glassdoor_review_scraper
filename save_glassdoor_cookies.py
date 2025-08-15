from playwright.sync_api import sync_playwright
import json

def save_cookies():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # Open a company review page on Glassdoor
        page.goto("https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm")

        print("🚪 Please log in manually in the opened browser window.")
        input("Press Enter here once logged in and reviews are visible...")

        cookies = context.cookies()
        print(f"[✓] Saving {len(cookies)} cookies to glassdoor_cookies.json")
        with open("glassdoor_cookies.json", "w") as f:
            json.dump(cookies, f, indent=2)

        browser.close()

if __name__ == "__main__":
    save_cookies()
