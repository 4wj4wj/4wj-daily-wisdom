import json
import re
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator

url = "https://todayintheword.org"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}

res = requests.get(url, headers=headers, timeout=20)
res.raise_for_status()
soup = BeautifulSoup(res.text, "html.parser")

# 1. 抓取日期
date_str = "Daily Devotional"
for el in soup.find_all(["time", "span", "p", "div"]):
    txt = el.get_text(strip=True)
    if re.match(r"^(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}$", txt):
        date_str = txt
        break

# 2. 抓取標題 / 經文出處
title_el = soup.find("h1") or soup.find("h2")
scripture = title_el.get_text(strip=True) if title_el else "Today's Scripture"

# 3. 抓取內文段落（過濾掉過短的按鈕或選單文字）
raw_paragraphs = [
    p.get_text(" ", strip=True)
    for p in soup.find_all("p")
    if len(p.get_text(strip=True)) > 45 and "Today in the Word" not in p.get_text() and "Moody Bible Institute" not in p.get_text()
]

if len(raw_paragraphs) >= 3:
    body_en = raw_paragraphs[:-2]
    deeper_en = raw_paragraphs[-2]
    pray_en = raw_paragraphs[-1]
else:
    body_en = raw_paragraphs if raw_paragraphs else ["Unable to extract text today. Please visit todayintheword.org."]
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

print("Successfully updated data.json for:", date_str)
