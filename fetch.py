import json
import re
import time
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

home_url = "https://www.todayintheword.org/"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    page.goto(home_url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(2000)

    # 直接尋找並點擊首頁上的 "Read Today's Devotional" 或 "Today's Devotional" 連結
    target_link = page.locator("a:has-text(\"Today's Devotional\")").first
    if target_link.count() > 0:
        href = target_link.get_attribute("href")
        if href:
            if not href.startswith("http"):
                href = "https://www.todayintheword.org" + href
            print("Opening Today's Devotional:", href)
            page.goto(href, wait_until="networkidle", timeout=60000)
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

# 2. 抓取標題與經文出處
h1 = soup.find("h1")
title_txt = h1.get_text(" ", strip=True) if h1 else ""
scripture_txt = ""
for el in soup.find_all(["h2", "h3", "p", "span", "div"]):
    txt = el.get_text(" ", strip=True)
    if re.search(r"^[1-3]?\s?[A-Za-z]+\s+\d+:\d+", txt) and len(txt) < 45:
        scripture_txt = txt
        break

header_display = f"{title_txt} ({scripture_txt})" if title_txt and scripture_txt else (scripture_txt or title_txt or "Today's Devotional")

# 3. 過濾網站頁尾雜訊，抓取靈修內文段落
ignore_keywords = [
    "Moody exists to Proclaim", "Moody Bible Institute", "Subscribe",
    "Privacy Policy", "Terms of Use", "Download Our Daily Devotional App",
    "Join nearly a million readers", "All rights reserved", "cookie",
    "820 N. LaSalle", "Chicago, IL", "Donations", "Give Now",
    "What gifts has God given you that could never fit"
]

raw_paragraphs = []
for p in soup.find_all("p"):
    txt = p.get_text(" ", strip=True)
    if len(txt) > 35 and not any(k.lower() in txt.lower() for k in ignore_keywords):
        if txt not in raw_paragraphs:
            raw_paragraphs.append(txt)

if len(raw_paragraphs) >= 3:
    pray_en = raw_paragraphs[-1]
    deeper_en = raw_paragraphs[-2]
    body_en = raw_paragraphs[:-2]
elif raw_paragraphs:
    body_en = raw_paragraphs
    deeper_en = ""
    pray_en = ""
else:
    body_en = ["Today's devotional text could not be extracted automatically. Please read directly at todayintheword.org."]
    deeper_en = ""
    pray_en = ""

# 4. 使用原生 HTTP 請求呼叫 Google Translate 免費端點（避免套件被阻擋）
def trans(text, target):
    if not text:
        return ""
    try:
        time.sleep(0.5)
        encoded = urllib.parse.quote(text)
        url = f"https://googleapis.com{target}&dt=t&q={encoded}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
            translated = "".join([item[0] for item in result[0] if item[0]])
            return translated if translated else text
    except Exception as e:
        print("Translate error:", e)
        return text

data = {
    "date": date_str,
    "en": {
        "scripture": header_display,
        "body": body_en,
        "deeper": deeper_en,
        "pray": pray_en
    },
    "zh-TW": {
        "scripture": trans(header_display, "zh-TW"),
        "body": [trans(p, "zh-TW") for p in body_en],
        "deeper": trans(deeper_en, "zh-TW"),
        "pray": trans(pray_en, "zh-TW")
    },
    "zh-CN": {
        "scripture": trans(header_display, "zh-CN"),
        "body": [trans(p, "zh-CN") for p in body_en],
        "deeper": trans(deeper_en, "zh-CN"),
        "pray": trans(pray_en, "zh-CN")
    }
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Done:", date_str, "| Paragraphs:", len(body_en))
