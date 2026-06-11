import requests
from newspaper import Article
from datetime import datetime
from database import init_db, insert_article, article_exists
from analyzer import analyze_article
import time
import feedparser

# Direct RSS feeds from each source — no Google redirect needed
SOURCE_FEEDS = {
    "NDTV": [
        "https://feeds.feedburner.com/ndtvnews-india-news",
        "https://feeds.feedburner.com/ndtvnews-top-stories",
        "https://feeds.feedburner.com/ndtvnews-latest",
    ],
    "IndiaToday": [
        "https://www.indiatoday.in/rss/1206514",
        "https://www.indiatoday.in/rss/1206513",
    ],
    "TheWire": [
        "https://thewire.in/feed",
    ],
    "TimesOfIndia": [
        "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
        "https://timesofindia.indiatimes.com/rssfeeds/1221656.cms",
    ]
}

KEYWORDS = [
    "election", "economy", "farmer", "china", "pakistan",
    "kashmir", "education", "judiciary", "inflation",
    "reservation", "religion", "parliament", "climate",
    "unemployment", "foreign policy"
]

TOPIC_MAP = {
    "election": "India elections",
    "economy": "India economy",
    "farmer": "Farmers protest India",
    "china": "India China relations",
    "pakistan": "India Pakistan",
    "kashmir": "Kashmir",
    "education": "India education policy",
    "judiciary": "Indian judiciary",
    "inflation": "India inflation",
    "reservation": "Caste reservation India",
    "religion": "India religion news",
    "parliament": "Indian parliament",
    "climate": "India climate change",
    "unemployment": "India unemployment",
    "foreign policy": "India foreign policy"
}

def get_topic(title, summary):
    text = (title + " " + summary).lower()
    for keyword, topic in TOPIC_MAP.items():
        if keyword in text:
            return topic
    return "General"

def scrape_article(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        article = Article(url, language="en", headers=headers)
        article.download()
        article.parse()
        if len(article.text) < 100:
            return None
        return {
            "headline": article.title,
            "body":     article.text,
            "url":      url,
            "date":     datetime.now().strftime("%Y-%m-%d")
        }
    except Exception as e:
        print(f"    Scrape failed: {e}")
        return None

def run_scraper():
    init_db()
    total = 0

    for source_name, feed_urls in SOURCE_FEEDS.items():
        print(f"\n Source: {source_name}")
        for feed_url in feed_urls:
            try:
                feed = feedparser.parse(feed_url)
                print(f"  Feed: {feed_url} -> {len(feed.entries)} entries")
                for entry in feed.entries[:20]:
                    url     = entry.get("link", "")
                    title   = entry.get("title", "")
                    summary = entry.get("summary", "")
                    if not url or article_exists(url):
                        continue
                    topic = get_topic(title, summary)
                    article_data = scrape_article(url)
                    if not article_data:
                        continue
                    analysis = analyze_article(article_data["headline"], article_data["body"])
                    record   = {"source": source_name, "topic": topic, **article_data, **analysis}
                    insert_article(record)
                    total += 1
                    print(f"    [saved] {title[:60]}...")
                    time.sleep(1)
            except Exception as e:
                print(f"  Feed error: {e}")

    print(f"\nDone. {total} articles saved.")

if __name__ == "__main__":
    run_scraper()
