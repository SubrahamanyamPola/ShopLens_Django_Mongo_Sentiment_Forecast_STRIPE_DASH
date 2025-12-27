import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

_vader = None

def get_vader():
    global _vader
    if _vader is None:
        try:
            nltk.data.find("sentiment/vader_lexicon.zip")
        except LookupError:
            nltk.download("vader_lexicon")
        _vader = SentimentIntensityAnalyzer()
    return _vader

def score_text(text: str):
    sia = get_vader()
    scores = sia.polarity_scores(text or "")
    c = scores.get("compound", 0.0)
    if c >= 0.05:
        label = "positive"
    elif c <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return {**scores, "label": label}
