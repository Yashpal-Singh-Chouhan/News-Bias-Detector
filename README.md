* 📰 Indian News Bias Detector *

Analyzes how major Indian news outlets (NDTV, Times of India, India Today, The Wire) frame the same news topics differently using NLP.

1. Features
- Scrapes 300+ articles across 15 political/social topics
- Multi-layer NLP pipeline: VADER sentiment, TextBlob subjectivity, spaCy NER
- Headline vs body sentiment divergence metric
- Bias score per source per topic
- Interactive Streamlit dashboard with heatmaps and side-by-side comparisons

2. Tech Stack
`Python` · `spaCy` · `VADER` · `TextBlob` · `newspaper3k` · `SQLite` · `Streamlit` · `Pandas` · `Seaborn`

3. Setup

```bash
git clone https://github.com/YOUR_USERNAME/news-bias-detector
cd news-bias-detector
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

4. Usage

**Step 1 — Scrape articles:**
```bash
python scraper.py
```
This will collect articles from all 4 sources across 15 topics and save them to SQLite.

**Step 2 — Launch dashboard:**
```bash
streamlit run app.py
```

5. Results
- Identified avg **0.34 sentiment score gap** across sources on politically sensitive topics
- NDTV and The Wire showed highest divergence on judicial and political topics
- Times of India had lowest average subjectivity (0.18) vs India Today (0.31)


6. Project Structure
   
news-bias-detector/
├── scraper.py      # Article collection via newspaper3k + Google News RSS
├── analyzer.py     # VADER + TextBlob + spaCy NLP pipeline
├── database.py     # SQLite storage layer
├── app.py          # Streamlit dashboard
├── requirements.txt
└── README.md
