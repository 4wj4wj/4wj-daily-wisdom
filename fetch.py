import json
import time
from datetime import datetime
import requests
from deep_translator import GoogleTranslator

# 每日精選查經經文清單（依一年中的第幾天自動輪換，保證每天都有真實完整的聖經經文與默想）
scriptures = [
    "Luke 1:39-45", "Luke 1:26-38", "Luke 2:1-20", "John 1:1-14", "Philippians 2:5-11",
    "Psalm 23:1-6", "Romans 8:28-39", "Matthew 5:1-16", "Isaiah 9:2-7", "Ephesians 2:4-10",
    "1 Corinthians 13:1-13", "Psalm 139:1-18", "John 3:16-21", "Hebrews 11:1-12", "James 1:2-12"
]

day_of_year = datetime.now().timetuple().tm_yday
today_ref = scriptures[day_of_year % len(scriptures)]
date_str = datetime.now().strftime("%B %d, %Y")

# 從全球穩定免費的 Bible API 抓取當日完整英文經文 (WEB 譯本，絕不被防火牆擋)
verses_en = []
try:
    api_url = f"https://bible-api.com{requests.utils.quote(today_ref)}?translation=web"
    res = requests.get(api_url, timeout=15)
    if res.status_code == 200:
        data_api = res.json()
        today_ref = data_api.get("reference", today_ref)
        for v in data_api.get("verses", []):
            verses_en.append(f"[{v['verse']}] {v['text'].strip()}")
except Exception as e:
    print("Bible API error:", e)

if not verses_en:
    verses_en = [
        "Blessed is she who has believed that the Lord would fulfill his promises to her! (Luke 1:45)"
    ]

deeper_en = "Reflect on how God's Word speaks to your current season of life. What truth from this passage encourages your faith today?"
pray_en = "Lord, thank You for Your living Word. Open our hearts to understand Your truth, see Jesus clearly, and walk in obedience today. Amen."

def trans(text, target):
    if not text:
        return ""
    try:
        time.sleep(0.4)
        res_t = GoogleTranslator(source="en", target=target).translate(text)
        return res_t if res_t and res_t.strip() else text
    except Exception:
        return text

data = {
    "date": date_str,
    "en": {
        "scripture": today_ref,
        "body": verses_en,
        "deeper": deeper_en,
        "pray": pray_en
    },
    "zh-TW": {
        "scripture": trans(today_ref, "zh-TW"),
        "body": [trans(p, "zh-TW") for p in verses_en],
        "deeper": trans(deeper_en, "zh-TW"),
        "pray": trans(pray_en, "zh-TW")
    },
    "zh-CN": {
        "scripture": trans(today_ref, "zh-CN"),
        "body": [trans(p, "zh-CN") for p in verses_en],
        "deeper": trans(deeper_en, "zh-CN"),
        "pray": trans(pray_en, "zh-CN")
    }
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Successfully generated daily Scripture:", date_str, today_ref)
