import json

INPUT = "glassdoor_cookies.json"
OUTPUT = "glassdoor_cookies_cleaned.json"

VALID_SAMESITE = {"Strict", "Lax", "None"}

def fix_samesite(value):
    if value.lower() == "lax":
        return "Lax"
    elif value.lower() == "strict":
        return "Strict"
    else:
        return "None"  # fallback for no_restriction, unspecified, etc.

with open(INPUT, "r") as f:
    cookies = json.load(f)

for cookie in cookies:
    cookie["sameSite"] = fix_samesite(cookie.get("sameSite", "None"))

with open(OUTPUT, "w") as f:
    json.dump(cookies, f, indent=2)

print(f"[✓] Cleaned cookies saved to {OUTPUT}")
