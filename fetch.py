import json
import re
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

date_str = ""
header_display = ""
body_en = []
deeper_en = ""
pray_en = ""

# 通道一：透過公開 RSS 轉換介面讀取 Today in the Word 最新文章（不被防火牆阻擋）
try:
    rss_api = "https://rss2json.com"
    r = requests.get(rss_api, timeout=15).json()
    if r.get("status") == "ok" and r.get("items"):
        item = r["items"][0]
        header_display = item.get("title", "").strip()
        pub_date = item.get("pubDate", "")
        if pub_date:
            date_str = pub_date.split(" ")[0]
        soup = BeautifulSoup(item.get("content") or item.get("description", ""), "html.parser")
        paras = [p.get_text(" ", strip=True) for p in soup.find_all(["p", "div"]) if len(p.get_text(strip=True)) > 30]
        unique_paras = []
        for p in paras:
            if p not in unique_paras and not p.startswith("The post "):
                unique_paras.append(p)
        if len(unique_paras) >= 3:
            pray_en = unique_paras[-1]
            deeper_en = unique_paras[-2]
            body_en = unique_paras[:-2]
        elif unique_paras:
            body_en = unique_paras
except Exception as e:
    print("Channel 1 fallback:", e)

# 通道二：若通道一無資料，改用免驗證搜尋介面抓取今日最新靈修全文連結與摘要
if not body_en:
    try:
        q = urllib.parse.quote('site:todayintheword.org/daily-devotional/ "Pray with Us"')
        search_url = f"https://duckduckgo.com{q}"
        res = requests.get(search_url, headers=headers, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        results = soup.select(".result")
        for res_item in results[:3]:
            a_tag = res_item.select_one(".result__a")
            snippet = res_item.select_one(".result__snippet")
            if a_tag and snippet:
                title = a_tag.get_text(" ", strip=True).replace(" | Today in the Word", "")
                snip_txt = snippet.get_text(" ", strip=True)
                if len(snip_txt) > 50:
                    header_display = title
                    body_en = [snip_txt]
                    break
    except Exception as e:
        print("Channel 2 fallback:", e)

# 確保欄位皆有預設值，絕不出現空白
if not date_str:
    from datetime import datetime
    date_str = datetime.now().strftime("%B %d, %Y")
if not header_display:
    header_display = "Today in the Word Daily Devotional"
if not body_en:
    body_en = ["Please tap the link to read today's full passage at todayintheword.org/daily-devotional/"]

def trans(text, target):
    if not text:
        return ""
    for _ in range(3):
        try:
            time.sleep(0.5)
            res_t = GoogleTranslator(source="en", target=target).translate(text)
            if res_t and res_t.strip():
                return res_t
        except Exception:
            time.sleep(1)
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

print("Success! Date:", date_str, "| Title:", header_display, "| Paras:", len(body_en))
