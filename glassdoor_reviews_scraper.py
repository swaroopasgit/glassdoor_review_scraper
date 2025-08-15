import asyncio
import json
import os
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

REVIEW_URLS_FILE = "review_urls_cleaned.json"
COOKIES_FILE = "glassdoor_cookies.json"
OUTPUT_FILE = "glassdoor_reviews.json"
DEBUG_HTML_DIR = "debug_html"
MAX_SCROLLS = 10
REVIEWS_PER_COMPANY = 4

os.makedirs(DEBUG_HTML_DIR, exist_ok=True)

async def load_cookies(context):
    try:
        with open(COOKIES_FILE, "r") as f:
            cookies = json.load(f)
        for c in cookies:
            c["sameSite"] = c.get("sameSite", "Lax").capitalize()
            if c["sameSite"] not in ("Lax", "Strict", "None"):
                c["sameSite"] = "Lax"
            if "expires" in c and isinstance(c["expires"], float):
                c["expires"] = int(c["expires"])
        await context.add_cookies(cookies)
        print(f"[✓] Loaded {len(cookies)} cookies")
    except Exception as e:
        print(f"[!] Failed to load cookies: {e}")

async def scroll_to_load_reviews(page):
    print("[•] Scrolling to load reviews...")
    previous_height = None
    for _ in range(MAX_SCROLLS):
        current_height = await page.evaluate("document.body.scrollHeight")
        if current_height == previous_height:
            break
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        previous_height = current_height
        await asyncio.sleep(2)

async def extract_reviews_json_ld(page):
    scripts = await page.query_selector_all("script[type='application/ld+json']")
    reviews, rating_summary = [], None
    for script in scripts:
        try:
            data = json.loads(await script.inner_text())
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("@type") == "Review":
                    reviews.append({
                        "title": item.get("title", ""),
                        "body": item.get("reviewBody", ""),
                        "rating": item.get("reviewRating", {}).get("ratingValue"),
                        "job_title": item.get("author", {}).get("name", "Unknown")
                    })
                elif item.get("@type") == "EmployerAggregateRating":
                    rating_summary = {
                        "ratingValue": item.get("ratingValue"),
                        "ratingCount": item.get("ratingCount"),
                        "bestRating": item.get("bestRating", "5"),
                        "worstRating": item.get("worstRating", "1"),
                    }
        except Exception:
            continue
    return reviews[:REVIEWS_PER_COMPANY], rating_summary

async def extract_reviews_from_dom(page, debug_name):
    print("[•] Extracting from DOM fallback...")
    reviews = []
    review_cards = await page.query_selector_all("li[data-test='review']")

    if not review_cards:
        print("[!] Review elements not found in DOM.")
        return reviews

    for i, card in enumerate(review_cards[:REVIEWS_PER_COMPANY]):
        try:
            # -------------------------------
            # ✅ Robust Title Extraction
            # -------------------------------
            title_el = await card.query_selector('a[data-test="review-details-title-link"] h3[data-test="review-details-title"] span') \
                or await card.query_selector('h3[data-test="review-details-title"] span') \
                or await card.query_selector('h3 span') \
                or await card.query_selector('h3') \
                or await card.query_selector('a[data-test="review-details-title-link"]') \
                or await card.query_selector('a[class*="reviewTitle"]')

            title = await title_el.inner_text() if title_el else ""

            # -------------------------------
            # ✅ Review Body
            # -------------------------------
            body_el = await card.query_selector("p[data-test='review-body']")
            body = await body_el.inner_text() if body_el else ""

            # -------------------------------
            # ✅ Rating (supports different rating class names)
            # -------------------------------
            rating_el = await card.query_selector("span.ratingNumber__Value") \
                or await card.query_selector("span[class*='ratingNumber']") \
                or await card.query_selector("span[class*='rating']")

            rating = await rating_el.inner_text() if rating_el else None

            # -------------------------------
            # ✅ Job Title (author details)
            # -------------------------------
            job_el = await card.query_selector("span.authorInfo__details span") \
                or await card.query_selector("span[data-test='review-author-job-title']")

            job_title = await job_el.inner_text() if job_el else "Unknown"

            # -------------------------------
            # ✅ Clean and Append
            # -------------------------------
            reviews.append({
                "title": title.strip(),
                "body": body.strip(),
                "rating": rating.strip() if rating else None,
                "job_title": job_title.strip()
            })

        except Exception as e:
            html = await card.inner_html()
            print(f"[!] Error extracting review {i} for {debug_name}: {e}")
            debug_path = os.path.join(DEBUG_HTML_DIR, f"{debug_name}_review_{i}.html")
            with open(debug_path, "w", encoding="utf-8") as f:
                f.write(html)
            continue

    return reviews


def load_existing_results():
    if Path(OUTPUT_FILE).exists():
        with open(OUTPUT_FILE, "r") as f:
            return json.load(f)
    return {}

def save_results(results):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"[✓] Saved results to {OUTPUT_FILE}")

async def scrape_company(playwright, name, url, existing):
    if name in existing:
        print(f"[•] Skipping already scraped: {name}")
        return

    browser = await playwright.chromium.launch(headless=False, slow_mo=100)
    context = await browser.new_context(viewport={"width": 1280, "height": 800})
    await load_cookies(context)
    page = await context.new_page()

    debug_name = name.replace(" ", "_")

    print(f"\n[•] Scraping: {name} → {url}")
    try:
        await page.goto(url, timeout=60000, wait_until="domcontentloaded")
    except PlaywrightTimeoutError:
        print(f"[!] Timeout on navigation for {name}, proceeding anyway.")

    try:
        await page.wait_for_selector('li[data-test="review"]', timeout=30000)
    except PlaywrightTimeoutError:
        print(f"[!] Reviews did not load for {name}, attempting fallback.")

    await scroll_to_load_reviews(page)

    # Save debug screenshot & html always to help diagnose
    screenshot_path = os.path.join(DEBUG_HTML_DIR, f"{debug_name}.png")
    html_path = os.path.join(DEBUG_HTML_DIR, f"{debug_name}.html")
    await page.screenshot(path=screenshot_path, full_page=True)
    print(f"[🖼️] Saved screenshot: {screenshot_path}")
    html_content = await page.content()
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"[📝] Saved HTML: {html_path}")

    reviews, summary = await extract_reviews_json_ld(page)
    if not reviews:
        reviews = await extract_reviews_from_dom(page, debug_name)

    if not reviews:
        print(f"[!] No reviews found for {name}")
        existing[name] = {"error": "No reviews found"}
    else:
        print(f"[✓] Scraped {len(reviews)} reviews for {name}")
        existing[name] = {
            "reviews": reviews,
            "rating_summary": summary or {}
        }

    save_results(existing)
    await context.close()
    await browser.close()

async def scrape_all():
    with open(REVIEW_URLS_FILE) as f:
        company_urls = json.load(f)

    existing = load_existing_results()

    async with async_playwright() as p:
        try:
            for name, url in company_urls.items():
                await scrape_company(p, name, url, existing)
        except KeyboardInterrupt:
            print("[!] Interrupted. Saving current progress...")
            save_results(existing)


if __name__ == "__main__":
    asyncio.run(scrape_all())
