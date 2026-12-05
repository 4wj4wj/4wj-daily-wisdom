import json
import re
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

url = "https://www.todayintheword.org/daily-devotional/"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    page.goto(url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(3000)
    html = page.content()
    browser.close()

soup = BeautifulSoup(html, "html.parser")

# 1. 抓取日期
date_str = "Daily Devotional"
full_text = soup.get_text("\n", strip=True)
date_match = re.search(
    r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}",
    full_text
)
if date_match:
    date_str = date_match.group(0)

# 2. 抓取經文出處或標題
scripture = "Today's Scripture"
for h in soup.find_all(["h1", "h2", "h3"]):
    txt = h.get_text(" ", strip=True)
    if re.search(r"\d+:\d+", txt) or (5 < len(txt) < 60 and "Today in the Word" not in txt and "Daily Devotional" not in txt):
        scripture = txt
        break

# 3. 抓取所有內文段落並過濾頁尾雜訊
ignore_keywords = [
    "Moody Bible Institute", "Subscribe", "Privacy Policy", "Terms of Use",
    "Download Our Daily Devotional App", "Join nearly a million readers",
    "Today in the Word", "cookie", "All rights reserved"
]

raw_paragraphs = []
for p in soup.find_all("p"):
    txt = p.get_text(" ", strip=True)
    if len(txt) > 35 and not any(k.lower() in txt.lower() for k in ignore_keywords):
        if txt not in raw_paragraphs:
            raw_paragraphs.append(txt)

# 4. 分離內文、Go Deeper 與 Pray with Us
if len(raw_paragraphs) >= 3:
    pray_en = raw_paragraphs[-1]
    deeper_en = raw_paragraphs[-2]
    body_en = raw_paragraphs[:-2]
elif raw_paragraphs:
    body_en = raw_paragraphs
    deeper_en = ""
    pray_en = ""
else:
    body_en = ["Unable to load content automatically today. Please check todayintheword.org."]
    deeper_en = ""
    pray_en = ""

def trans(text, target):
    if not text:
        return ""
    try:
        return GoogleTranslator(source="en", target=target).translate(text)
    except Exception:
        return text

data = {
    "date": date_str,
    "en": {
        "scripture": scripture,
        "body": body_en,
        "deeper": deeper_en,
        "pray": pray_en
    },
    "zh-TW": {
        "scripture": trans(scripture, "zh-TW"),
        "body": [trans(p, "zh-TW") for p in body_en],
        "deeper": trans(deeper_en, "zh-TW"),
        "pray": trans(pray_en, "zh-TW")
    },
    "zh-CN": {
        "scripture": trans(scripture, "zh-CN"),
        "body": [trans(p, "zh-CN") for p in body_en],
        "deeper": trans(deeper_en, "zh-CN"),
        "pray": trans(pray_en, "zh-CN")
    }
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Successfully fetched:", date_str, "|", scripture, "| Paragraphs:", len(body_en))
