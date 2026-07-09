import os
from groq import Groq
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import sqlite3
import pickle
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
model  = SentenceTransformer("all-MiniLM-L6-v2")

DB_NAME    = "news_bias.db"
INDEX_FILE = "faiss_index.pkl"

def load_articles():
    conn = sqlite3.connect(DB_NAME)
    c    = conn.cursor()
    c.execute("SELECT source, topic, headline, body, url, bias_score FROM articles")
    rows = c.fetchall()
    conn.close()
    return rows

def build_index(articles):
    texts = [f"{row[0]} | {row[1]} | {row[2]} | {row[3][:500]}" for row in articles]
    embeddings = model.encode(texts, show_progress_bar=True)
    embeddings = np.array(embeddings).astype("float32")
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    with open(INDEX_FILE, "wb") as f:
        pickle.dump({"index": index, "articles": articles, "texts": texts}, f)
    print(f"Index built with {len(texts)} articles!")
    return index, articles, texts

def load_index():
    if not os.path.exists(INDEX_FILE):
        print("Building index for first time...")
        articles = load_articles()
        return build_index(articles)
    with open(INDEX_FILE, "rb") as f:
        data = pickle.load(f)
    return data["index"], data["articles"], data["texts"]

def search(query, index, articles, texts, top_k=5):
    query_vec = model.encode([query]).astype("float32")
    distances, indices = index.search(query_vec, top_k)
    results = []
    for i, idx in enumerate(indices[0]):
        if idx < len(articles):
            row = articles[idx]
            results.append({
                "source":     row[0],
                "topic":      row[1],
                "headline":   row[2],
                "body":       row[3][:1000],
                "url":        row[4],
                "bias_score": row[5],
                "score":      float(distances[0][i])
            })
    return results

def ask(query, index, articles, texts):
    relevant = search(query, index, articles, texts)
    context  = ""
    for i, r in enumerate(relevant):
        context += f"""
Article {i+1}:
Source: {r['source']}
Topic: {r['topic']}
Headline: {r['headline']}
Content: {r['body']}
Bias Score: {r['bias_score']}
---"""

    prompt = f"""You are an expert media analyst specializing in Indian news bias analysis.

Based on the following news articles from Indian media sources, answer the user question.
Always mention which sources you are referring to and compare their perspectives.
Be specific about sentiment differences and bias patterns you notice.

ARTICLES:
{context}

USER QUESTION: {query}

Provide a detailed, analytical answer comparing how different sources cover this topic."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=1024
    )
    return response.choices[0].message.content, relevant
