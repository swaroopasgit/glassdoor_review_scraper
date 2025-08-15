import asyncio
from playwright.async_api import async_playwright
import json

async def extract_all_companies(url="https://api.jobsforce.ai/insights/job-catalog"):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # set to False to watch scroll
        context = await browser.new_context()
        page = await context.new_page()

        print(f"[INFO] Opening {url}")
        await page.goto(url, timeout=60000)
        await page.wait_for_selector("table")

        # Scroll and wait for new rows to load
        previous_height = 0
        for _ in range(30):
            current_height = await page.evaluate("document.body.scrollHeight")
            if current_height == previous_height:
                break
            previous_height = current_height
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1500)

        # Extract company names from the 2nd column
        companies = await page.eval_on_selector_all(
            "table tbody tr td:nth-child(2)",
            "nodes => [...new Set(nodes.map(n => n.innerText.trim()))]"
        )

        print(f"[✓] Found {len(companies)} unique companies.")
        with open("companies.json", "w") as f:
            json.dump(companies, f, indent=2)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(extract_all_companies())
