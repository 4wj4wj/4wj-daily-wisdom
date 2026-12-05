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

    # 尋找當日最新文章的專屬連結（通常包含 /issues/ 或日期路徑）
    article_url = None
    links = page.locator("a").all()
    for link in links:
        href = link.get_attribute("href") or ""
        txt = link.inner_text().strip()
        if ("/issues/" in href or "/daily-devotional/" in href) and href != base_url and len(txt) > 3:
            if not href.startswith("http"):
                href = "https://www.todayintheword.org" + href
            # 排除分類總覽頁，鎖定具體單篇靈修文
            if href.count("/") >= 5:
                article_url = href
                break

    # 若找到具體單篇網址，跳轉進入該頁面讀取完整經文與內文
    if article_url:
        print("Navigating to article:", article_url)
        page.goto(article_url, wait_until="networkidle", timeout=60000)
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

# 2. 抓取經文出處或文章標題
scripture = "Today's Scripture"
for h in soup.find_all(["h1", "h2", "h3"]):
    txt = h.get_text(" ", strip=True)
    if re.search(r"\d+:\d+", txt):
        scripture = txt
        break
if scripture == "Today's Scripture":
    h1 = soup.find("h1")
    if h1:
        scripture = h1.get_text(" ", strip=True)

# 3. 精準過濾網站頁尾與廣告文字，只保留靈修內文
ignore_keywords = [
    "Moody Bible Institute", "Moody exists to Proclaim", "Subscribe",
    "Privacy Policy", "Terms of Use", "Download Our Daily Devotional App",
    "Join nearly a million readers", "All rights reserved", "cookie",
    "820 N. LaSalle", "Chicago, IL", "Donations", "Give Now"
]

raw_paragraphs = []
# 優先從主要文章容器內抓取段落
main_area = soup.find("article") or soup.find("main") or soup
for p in main_area.find_all("p"):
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
    body_en = ["Content is being updated. Please check back shortly or visit todayintheword.org."]
    deeper_en = ""
    pray_en = ""

# 5. 強化三語翻譯函式（加入重試與清洗特殊引號，避免翻譯失敗）
def trans(text, target):
    if not text:
        return ""
    clean_text = text.replace("“", '"').replace("”", '"').replace("’", "'").replace("—", "-")
    for attempt in range(3):
        try:
            time.sleep(0.5)
            result = GoogleTranslator(source="en", target=target).translate(clean_text)
            if result:
                return result
        except Exception as e:
            print(f"Translation retry {attempt+1} error:", e)
            time.sleep(1)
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

print("Done! Date:", date_str, "| Scripture:", scripture, "| Body count:", len(body_en))
