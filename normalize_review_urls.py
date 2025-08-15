import json
import re

INPUT_FILE = "review_urls.json"
OUTPUT_FILE = "review_urls_cleaned.json"

def convert_overview_to_reviews(url):
    """
    Converts:
    https://www.glassdoor.com/Overview/Working-at-UPMC-EI_IE14679.11,15.htm
    to:
    https://www.glassdoor.com/Reviews/UPMC-Reviews-E14679.htm
    """
    match = re.search(r"Overview/Working-at-(.*?)-EI_IE(\d+)", url)
    if not match:
        return url  # leave untouched if not matching the format

    company_slug = match.group(1).replace('-', ' ').replace(' ', '-')
    company_id = match.group(2)
    return f"https://www.glassdoor.com/Reviews/{company_slug}-Reviews-E{company_id}.htm"

def normalize_urls():
    with open(INPUT_FILE, "r") as f:
        data = json.load(f)

    cleaned = {}
    for company, url in data.items():
        cleaned_url = convert_overview_to_reviews(url)
        cleaned[company] = cleaned_url
        if cleaned_url != url:
            print(f"[✓] Updated URL for {company}")

    with open(OUTPUT_FILE, "w") as f:
        json.dump(cleaned, f, indent=2)

    print(f"[✓] Saved cleaned URLs to {OUTPUT_FILE}")

if __name__ == "__main__":
    normalize_urls()
