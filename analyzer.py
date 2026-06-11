from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob
import spacy

nlp = spacy.load("en_core_web_sm")
vader = SentimentIntensityAnalyzer()

def get_vader_score(text):
    if not text:
        return 0.0
    return vader.polarity_scores(text)["compound"]

def get_subjectivity(text):
    if not text:
        return 0.0
    return TextBlob(text).sentiment.subjectivity

def get_entities(text):
    if not text:
        return ""
    doc = nlp(text[:5000])
    entities = [(ent.text, ent.label_) for ent in doc.ents]
    return str(entities)

def compute_bias_score(headline_sentiment, body_sentiment, subjectivity):
    divergence = abs(headline_sentiment - body_sentiment)
    bias = (divergence * 0.6) + (subjectivity * 0.4)
    return round(min(bias, 1.0), 4)

def analyze_article(headline, body):
    headline_sentiment = get_vader_score(headline)
    body_sentiment     = get_vader_score(body)
    subjectivity       = get_subjectivity(body)
    bias_score         = compute_bias_score(headline_sentiment, body_sentiment, subjectivity)
    entities           = get_entities(body)
    return {
        "headline_sentiment": headline_sentiment,
        "body_sentiment":     body_sentiment,
        "subjectivity":       subjectivity,
        "bias_score":         bias_score,
        "entities":           entities
    }
