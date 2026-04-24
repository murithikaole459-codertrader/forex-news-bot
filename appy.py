import os
import cloudscraper
import time
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "https://www.forexfactory.com"
NEWS_URL = "https://www.forexfactory.com/news"

# 🔐 FROM RENDER ENV VARIABLES
TOKEN = os.getenv("8617620553:AAFMmFQtkwm7MYH-SEjFY99TKRdvZ8pHWK0")
CHAT_ID = os.getenv("858620129")

# ⚡ SETTINGS
CHECK_INTERVAL = 2
MAX_THREADS = 5

# 🎯 SMART FILTER KEYWORDS
KEYWORDS = [
    "iran", "israel", "war", "attack", "missile", "military",
    "fed", "federal reserve", "ecb", "boj",
    "rate", "interest rate", "inflation", "cpi", "nfp",
    "crisis", "emergency", "sanction"
]

seen_links = set()
scraper = cloudscraper.create_scraper()

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    scraper.post(url, data={"chat_id": CHAT_ID, "text": msg})

def is_high_impact(url):
    try:
        r = scraper.get(url, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")
        text = soup.get_text(" ", strip=True).lower()

        if "high impact breaking" in text:
            return True

        if "high impact" in text and "breaking" in text:
            return True

        return False

    except Exception as e:
        print("Error:", e)
        return False

def is_pre_high(title):
    t = title.lower()
    return any(k in t for k in KEYWORDS)

def process_article(title, link):
    if link in seen_links:
        return

    seen_links.add(link)

    print("Checking:", title)

    # 1️⃣ Official FF label
    if is_high_impact(link):
        print("🚨 HIGH IMPACT:", title)
        send_telegram(f"🚨 HIGH IMPACT\n{title}\n{link}")
        return

    # 2️⃣ Early warning
    if is_pre_high(title):
        print("⚠️ EARLY ALERT:", title)
        send_telegram(f"⚠️ POSSIBLE HIGH IMPACT\n{title}\n{link}")

def check_news():
    print("Checking news...")

    r = scraper.get(NEWS_URL)
    soup = BeautifulSoup(r.text, "html.parser")

    links = soup.find_all("a", href=True)
    articles = []

    for a in links:
        href = a["href"]
        title = a.get_text(strip=True)

        if "/news/" in href and len(title) > 20:
            full_link = BASE_URL + href if href.startswith("/") else href
            articles.append((title, full_link))

    print("Found:", len(articles), "articles")

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        for title, link in articles:
            executor.submit(process_article, title, link)

# 🔁 RUN FOREVER (for Render Worker)
while True:
    check_news()
    time.sleep(CHECK_INTERVAL)
