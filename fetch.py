import json
import re
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

date_str = datetime.now().strftime("%B %d, %Y")
header_display = "Today in the Word Daily Devotional"
body_en = []
deeper_en = ""
pray_en = ""

# 通道一：嘗試讀取 WordPress REST API (todayintheword.org 底層為 WordPress，此介面最穩定且免被防火牆擋)
api_endpoints = [
    "https://todayintheword.org",
    "https://todayintheword.org",
    "https://todayintheword.org"
]

for ep in api_endpoints:
    try:
        r = requests.get(ep, headers=headers, timeout=10)
        if r.status_code == 200 and isinstance(r.json(), list) and len(r.json()) > 0:
            post = r.json()[0]
            raw_title = BeautifulSoup(post.get("title", {}).get("rendered", ""), "html.parser").get_text(strip=True)
            if raw_title:
                header_display = raw_title
            raw_date = post.get("date", "")
            if raw_date:
                dt = datetime.strptime(raw_date[:10], "%Y-%m-%d")
                date_str = dt.strftime("%B %d, %Y")
            content_html = post.get("content", {}).get("rendered", "")
            soup = BeautifulSoup(content_html, "html.parser")
            paras = [p.get_text(" ", strip=True) for p in soup.find_all("p") if len(p.get_text(strip=True)) > 30]
            if paras:
                if len(paras) >= 3:
                    pray_en = paras[-1]
                    deeper_en = paras[-2]
                    body_en = paras[:-2]
                else:
                    body_en = paras
                break
    except Exception:
        continue

# 通道二：若 API 未開放，透過 Jina Reader 免費純文字代理讀取今日靈修網頁（免裝瀏覽器、不卡頓）
if not body_en:
    try:
        jina_url = "https://jina.ai"
        r = requests.get(jina_url, headers=headers, timeout=15)
        if r.status_code == 200 and len(r.text) > 300:
            lines = [line.strip() for line in r.text.split("\n") if len(line.strip()) > 45]
            ignore = ["Moody Bible", "Subscribe", "Privacy Policy", "Terms of Use", "Cookie", "http", "![", "###", "All rights reserved"]
            clean_lines = [l for l in lines if not any(k.lower() in l.lower() for k in ignore)]
            if clean_lines:
                if len(clean_lines) >= 3:
                    pray_en = clean_lines[-1]
                    deeper_en = clean_lines[-2]
                    body_en = clean_lines[:-2][:8]
                else:
                    body_en = clean_lines[:6]
    except Exception:
        pass

if not body_en:
    body_en = [
        "Today's devotional passage is ready on the official website. Tap the 'Read on Official Site' button below to view today's full Scripture and commentary, and use the 4WJ reflection boxes below to record your notes."
    ]

def trans(text, target):
    if not text:
        return ""
    try:
        time.sleep(0.3)
        res = GoogleTranslator(source="en", target=target).translate(text[:4500])
        return res if res and res.strip() else text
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

print("Finished cleanly! Date:", date_str, "| Paragraphs:", len(body_en))
