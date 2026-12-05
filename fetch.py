import json
import re
import time
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from playwright.sync_api import sync_playwright

base_url = "https://www.todayintheword.org/daily-devotional/"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    page.goto(base_url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(3000)

    # 1. 尋找當日單篇靈修文的兩層子路徑 (例如 /daily-devotional/gifts-of-the-gospels/文章名稱/)
    article_url = None
    for link in page.locator("a").all():
        href = link.get_attribute("href") or ""
        if "/daily-devotional/" in href:
            clean_href = href.split("?")[0].rstrip("/")
            if not clean_href.startswith("http"):
                clean_href = "https://www.todayintheword.org" + clean_href
            # 網址分段數 >= 6 代表已進入具體單篇靈修文章，而非月份總覽頁
            if len(clean_href.split("/")) >= 6:
                article_url = clean_href + "/"
                break

    if article_url:
        print("Found daily article URL:", article_url)
        page.goto(article_url, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(3000)
    else:
        print("Warning: Could not find sub-article URL, staying on base_url.")

    html = page.content()
    browser.close()

soup = BeautifulSoup(html, "html.parser")

# 2. 抓取日期
date_str = "Daily Devotional"
full_text = soup.get_text("\n", strip=True)
date_match = re.search(
    r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}",
    full_text
)
if date_match:
    date_str = date_match.group(0)

# 3. 抓取文章標題與經文出處
h1_el = soup.find("h1")
title_txt = h1_el.get_text(" ", strip=True) if h1_el else ""
scripture_txt = ""
for el in soup.find_all(["h2", "h3", "p", "span"]):
    txt = el.get_text(" ", strip=True)
    if re.search(r"^[1-3]?\s?[A-Za-z]+\s+\d+:\d+", txt) and len(txt) < 50:
        scripture_txt = txt
        break

header_display = f"{title_txt} ({scripture_txt})" if title_txt and scripture_txt else (scripture_txt or title_txt or "Today's Devotional")

# 4. 精準過濾機構介紹與頁尾雜訊，擷取靈修文章段落
ignore_keywords = [
    "Moody exists to Proclaim", "Moody Bible Institute", "Subscribe",
    "Privacy Policy", "Terms of Use", "Download Our Daily Devotional App",
    "Join nearly a million readers", "All rights reserved", "cookie",
    "820 N. LaSalle", "Chicago, IL", "Donations", "Give Now",
    "What gifts has God given you that could never fit"
]

raw_paragraphs = []
content_container = soup.find("article") or soup.find("main") or soup
for p in content_container.find_all("p"):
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
    body_en = ["Unable to load today's full text automatically. Please check todayintheword.org."]
    deeper_en = ""
    pray_en = ""

# 5. 三語翻譯功能（支援長段落切分與錯誤重試）
def trans(text, target):
    if not text:
        return ""
    clean_text = text.replace("“", '"').replace("”", '"').replace("’", "'").replace("—", "-")
    for attempt in range(3):
        try:
            time.sleep(0.6)
            res = GoogleTranslator(source="en", target=target).translate(clean_text)
            if res and res.strip():
                return res
        except Exception as e:
            print(f"Translate retry {attempt+1} failed:", e)
            time.sleep(1.5)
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

print("Updated successfully:", date_str, "|", header_display, "| Paragraphs:", len(body_en))
