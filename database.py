import sqlite3

DB_NAME = "news_bias.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            topic TEXT,
            headline TEXT,
            body TEXT,
            url TEXT,
            date TEXT,
            headline_sentiment REAL,
            body_sentiment REAL,
            subjectivity REAL,
            bias_score REAL,
            entities TEXT
        )
    """)
    conn.commit()
    conn.close()

def insert_article(data):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO articles
        (source, topic, headline, body, url, date,
         headline_sentiment, body_sentiment, subjectivity, bias_score, entities)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data['source'], data['topic'], data['headline'],
        data['body'], data['url'], data['date'],
        data['headline_sentiment'], data['body_sentiment'],
        data['subjectivity'], data['bias_score'], data['entities']
    ))
    conn.commit()
    conn.close()

def fetch_all():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM articles")
    rows = c.fetchall()
    conn.close()
    return rows

def fetch_by_topic(topic):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM articles WHERE topic=?", (topic,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_topics():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT DISTINCT topic FROM articles")
    topics = [row[0] for row in c.fetchall()]
    conn.close()
    return topics

def get_sources():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT DISTINCT source FROM articles")
    sources = [row[0] for row in c.fetchall()]
    conn.close()
    return sources

def article_exists(url):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id FROM articles WHERE url=?", (url,))
    result = c.fetchone()
    conn.close()
    return result is not None
