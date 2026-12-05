import json
import re
import time
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9"
}

home_url = "https://todayintheword.org"
res = requests.get(home_url, headers=headers, timeout=15)
soup = BeautifulSoup(res.text, "html.parser")

# 尋找今日靈修連結
article_url = "https://todayintheword.org"
for a in soup.find_all("a", href=True):
    txt = a.get_text(" ", strip=True)
    if "Today's Devotional" in txt or "Read Today" in txt:
        href = a["href"]
        article_url = href if href.startswith("http") else "https://todayintheword.org" + href
        break

print("Fetching:", article_url)
res2 = requests.get(article_url, headers=headers, timeout=15)
soup2 = BeautifulSoup(res2.text, "html.parser")

# 1. 抓取日期
date_str = "Daily Devotional"
full_text = soup2.get_text("\n", strip=True)
date_match = re.search(
    r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}",
    full_text
)
if date_match:
    date_str = date_match.group(0)

# 2. 抓取標題與經文出處
h1 = soup2.find("h1")
title_txt = h1.get_text(" ", strip=True) if h1 else ""
scripture_txt = ""
for el in soup2.find_all(["h2", "h3", "p", "span"]):
    txt = el.get_text(" ", strip=True)
    if re.search(r"^[1-3]?\s?[A-Za-z]+\s+\d+:\d+", txt) and len(txt) < 45:
        scripture_txt = txt
        break

header_display = f"{title_txt} ({scripture_txt})" if title_txt and scripture_txt else (scripture_txt or title_txt or "Today's Devotional")

# 3. 抓取內文段落
ignore_keywords = [
    "Moody exists to Proclaim", "Moody Bible Institute", "Subscribe",
    "Privacy Policy", "Terms of Use", "Download Our Daily Devotional App",
    "Join nearly a million readers", "All rights reserved", "cookie",
    "820 N. LaSalle", "Chicago, IL", "Donations", "Give Now",
    "What gifts has God given you that could never fit"
]

raw_paragraphs = []
for p in soup2.find_all("p"):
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
    body_en = ["Please visit todayintheword.org to read today's full devotional."]
    deeper_en = ""
    pray_en = ""

# 4. 翻譯成繁體與簡體中文
def trans(text, target):
    if not text:
        return ""
    try:
        time.sleep(0.4)
        res_t = GoogleTranslator(source="en", target=target).translate(text)
        return res_t if res_t else text
    except Exception:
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

print("Completed in seconds! Date:", date_str, "| Paragraphs:", len(body_en))
