import asyncio
from playwright.async_api import async_playwright

URL = "https://www.glassdoor.com/Reviews/Adobe-Reviews-E1090.htm"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        await page.goto(URL, timeout=60000, wait_until="domcontentloaded")
        await page.wait_for_selector("[data-test='review-details-container']", timeout=15000)

        review_cards = await page.query_selector_all("[data-test='review-details-container']")
        for card in review_cards[:3]:
            title_el = await card.query_selector("a[data-test='review-details-title-link']")
            title = await title_el.inner_text() if title_el else "❌ Not found"
            print("Title:", title)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
