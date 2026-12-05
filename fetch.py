import json
import re
import xml.etree.ElementTree as ET
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator

rss_url = "https://todayintheword.org"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

res = requests.get(rss_url, headers=headers, timeout=20)
res.raise_for_status()

# 解析 RSS XML 取得最新一天的靈修文章
root = ET.fromstring(res.content)
item = root.find("./channel/item")

title_text = item.find("title").text.strip() if item is not None and item.find("title") is not None else "Today's Scripture"
pub_date = item.find("pubDate").text.strip() if item is not None and item.find("pubDate") is not None else ""

# 格式化日期 (例如: Sat, 05 Dec 2026 -> Dec 05, 2026)
date_match = re.search(r"(\d{1,2}\s+[A-Za-z]+\s+\d{4})", pub_date)
date_str = date_match.group(1) if date_match else "Daily Devotional"

# 取得完整 HTML 內容（優先讀取 content:encoded，其次 description）
content_html = ""
for child in item:
    if child.tag.endswith("encoded") and child.text:
        content_html = child.text
        break
if not content_html and item.find("description") is not None:
    content_html = item.find("description").text or ""

soup = BeautifulSoup(content_html, "html.parser")

# 擷取所有有效段落
raw_paragraphs = [
    p.get_text(" ", strip=True)
    for p in soup.find_all(["p", "div"])
    if len(p.get_text(strip=True)) > 25
]

# 去除重複段落並分離 Go Deeper 與 Pray with Us
paragraphs = []
for p in raw_paragraphs:
    if p not in paragraphs and not p.startswith("The post "):
        paragraphs.append(p)

body_en = []
deeper_en = ""
pray_en = ""
mode = "body"

for p in paragraphs:
    if "Go Deeper" in p and len(p) < 30:
        mode = "deeper"
        continue
    elif "Pray with Us" in p and len(p) < 30:
        mode = "pray"
        continue

    if mode == "deeper":
        deeper_en += (" " + p if deeper_en else p)
    elif mode == "pray":
        pray_en += (" " + p if pray_en else p)
    else:
        body_en.append(p)

# 若標題未明確切分，將最後兩段自動歸類為思考與禱告
if not deeper_en and not pray_en and len(body_en) >= 3:
    pray_en = body_en.pop()
    deeper_en = body_en.pop()

if not body_en:
    body_en = ["Please visit todayintheword.org to read today's devotional."]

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
        "scripture": title_text,
        "body": body_en,
        "deeper": deeper_en,
        "pray": pray_en
    },
    "zh-TW": {
        "scripture": trans(title_text, "zh-TW"),
        "body": [trans(p, "zh-TW") for p in body_en],
        "deeper": trans(deeper_en, "zh-TW"),
        "pray": trans(pray_en, "zh-TW")
    },
    "zh-CN": {
        "scripture": trans(title_text, "zh-CN"),
        "body": [trans(p, "zh-CN") for p in body_en],
        "deeper": trans(deeper_en, "zh-CN"),
        "pray": trans(pray_en, "zh-CN")
    }
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Successfully updated via RSS for:", date_str, title_text)
