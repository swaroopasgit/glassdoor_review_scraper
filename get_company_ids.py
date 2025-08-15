import asyncio
import random
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
import json
import sys

INPUT_FILE = "companies.json"
OUTPUT_FILE = "review_urls.json"

async def get_review_url(page, company):
    query = f"glassdoor {company} site:glassdoor.com"
    search_url = f"https://www.bing.com/search?q={query.replace(' ', '+')}"
    try:
        await page.goto(search_url, wait_until="load", timeout=15000)
        await page.wait_for_selector("li.b_algo h2 a", timeout=10000)
        first_result = await page.locator("li.b_algo h2 a").first.get_attribute("href")
        return first_result
    except PlaywrightTimeoutError:
        return f"Error: Timeout loading Bing search for {company}"
    except Exception as e:
        return f"Error: {str(e)}"

async def main():
    try:
        with open(INPUT_FILE, "r") as f:
            companies = json.load(f)
    except Exception as e:
        print(f"[✗] Failed to read {INPUT_FILE}: {e}")
        sys.exit(1)

    results = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # headful for debugging
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            timezone_id="America/New_York",
            viewport={"width": 1280, "height": 720},
        )
        page = await context.new_page()

        for idx, company in enumerate(companies, 1):
            print(f"[{idx}/{len(companies)}] Searching for: {company}")
            url = await get_review_url(page, company)
            print(f"  -> Result: {url}")
            results[company] = url

            # Wait a bit to reduce bot detection
            await asyncio.sleep(random.uniform(3, 6))

            if idx % 20 == 0:
                with open(OUTPUT_FILE, "w") as f:
                    json.dump(results, f, indent=2)
                print(f"[✓] Progress saved to {OUTPUT_FILE}")

        await browser.close()

    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=2)

    print(f"[✓] Completed! Saved all URLs to {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())
