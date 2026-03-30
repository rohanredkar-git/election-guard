import re
from collections import Counter
from pathlib import Path

import nltk
import pandas as pd
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


# =========================
# One-time NLTK resources
# =========================
def ensure_nltk_resources() -> None:
    
    resources = [
        ("tokenizers/punkt", "punkt"),
        ("corpora/stopwords", "stopwords"),
        ("corpora/wordnet", "wordnet"),
    ]
    for resource_path, resource_name in resources:
        try:
            nltk.data.find(resource_path)
        except LookupError:
            nltk.download(resource_name)


ensure_nltk_resources()

lemmatizer = WordNetLemmatizer()
stop_words = set(stopwords.words("english"))
vader_analyzer = SentimentIntensityAnalyzer()


# =========================
# Lexicons
# =========================
red_flag_lexicon = {
    "unverified_attribution": [
        "anonymous sources", "rumored", "rumoured", "unconfirmed reports",
        "sources say", "insiders claim", "reportedly", "allegedly",
        "it is said", "it is believed", "word has it", "according to rumors",
        "some say", "many say", "people are saying", "everyone knows", "whispers"
    ],
    "reuters_editorial_bias": [
        "claimed", "fears", "hopes", "rebut", "refute", "failed to comment",
        "according to"
    ],
    "clickbait_sensational": [
        "dramatic", "chaos", "crucial", "inferno", "blaze", "miraculous", "clash",
        "boost", "blunder", "shocking", "horrendous", "bombshell", "explosive",
        "stunning", "jaw-dropping", "mind-blowing", "unbelievable", "breaking",
        "urgent", "exposed", "revealed", "secret", "hidden truth",
        "what they don't want you to know", "the truth about",
        "mainstream media won't tell you", "cover-up", "censored"
    ],
    "conspiracy_framing": [
        "deep state", "globalist", "cabal", "puppet", "controlled",
        "rigged", "stolen", "fraud", "hoax", "false flag",
        "they want you to", "wake up sheeple", "do your research"
    ],
    "journalese": [
        "axe", "probe", "pledge", "plea", "oust", "quit", "vowed",
        "death toll", "emerged", "launched", "literally", "key",
        "row", "scheme", "set to", "vital", "sparked outrage",
        "critics say", "raised questions about", "in a dramatic turn of events"
    ],
    "emotional_manipulation": [
        "terrifying", "outrageous", "disgusting", "horrifying", "sickening",
        "enraging", "infuriating", "devastating", "catastrophic", "apocalyptic",
        "destroy", "annihilate", "obliterate", "wipe out", "shaken"
    ],
}

credibility_lexicon = {
    "official_attribution": [
        "confirmed by", "said in a statement", "told reporters", "announced",
        "stated", "declared", "published", "released", "in a press release",
        "official statement", "spokesperson said", "in a report by", "data from",
        "study by", "research by", "government said", "minister said", "official said"
    ],
    "appropriate_hedging": [
        "appears to", "seems to", "evidence suggests", "data indicates",
        "preliminary results", "early reports suggest", "according to available evidence",
        "has not been independently verified", "could not be confirmed",
        "pending confirmation", "subject to change", "as of writing"
    ],
    "verification_language": [
        "corroborated by", "multiple sources confirm", "cross-referenced",
        "on the record", "independently confirmed", "fact-checked",
        "verified", "documented", "on record", "evidence shows", "records show",
        "official data", "published figures", "audited", "peer-reviewed"
    ],
    "election_neutral": [
        "voted", "elected", "poll", "polling", "ballot", "constituency",
        "candidate", "manifesto", "campaign", "turnout", "margin",
        "result", "count", "recount", "conceded", "declared winner",
        "electoral commission", "returning officer", "exit poll"
    ],
    "data_citation": [
        "per cent", "percent", "statistics show", "according to data",
        "figures from", "report shows", "survey found", "poll found",
        "census data", "official statistics", "compared to", "increased by",
        "decreased by", "year-on-year"
    ],
}


# Optional NRC lexicon file path
DEFAULT_NRC_PATH = Path("electionguard_lexicon/raw/nrc_lexicon.txt")


def load_nrc_lexicon(nrc_path: Path = DEFAULT_NRC_PATH) -> pd.DataFrame:
    if not nrc_path.exists():
        return pd.DataFrame(columns=["word", "emotion"])

    records = []
    with open(nrc_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) == 3:
                word, emotion, value = parts
                if int(value) == 1:
                    records.append({"word": word, "emotion": emotion})

    return pd.DataFrame(records)


NRC_DF = load_nrc_lexicon()


# =========================
# Helpers
# =========================
def preprocess_text(text: str) -> list[str]:
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text)
    tokens = word_tokenize(text)
    tokens = [
        lemmatizer.lemmatize(t)
        for t in tokens
        if t not in stop_words and len(t) > 2
    ]
    return tokens
def split_into_sentences(text):
    if not text or not text.strip():
        return []

    sentences = sent_tokenize(text)
    cleaned_sentences = []

    for sentence in sentences:
        sentence = sentence.strip()
        if sentence:
            cleaned_sentences.append(sentence)

    return cleaned_sentences


def extract_problematic_terms_from_sentence(sentence, lexicon):
    sent_lower = sentence.lower()
    sent_tokens = preprocess_text(sentence)

    found_terms = []

    for category, words in lexicon.items():
        for word in words:
            matched = False

            if " " in word:
                if word in sent_lower:
                    matched = True
            else:
                if word in sent_tokens:
                    matched = True

            if matched:
                found_terms.append({
                    "term": word,
                    "category": category
                })

    unique_terms = []
    seen = set()

    for item in found_terms:
        key = (item["term"], item["category"])
        if key not in seen:
            seen.add(key)
            unique_terms.append(item)

    return unique_terms


def score_sentence_risk(sentence):
    sentence_tokens = preprocess_text(sentence)
    total_tokens = len(sentence_tokens)

    if total_tokens == 0:
        return {
            "sentence": sentence,
            "risk_score": 0.0,
            "risk_level": "Low",
            "red_flag_hits": 0,
            "credibility_hits": 0,
            "problematic_terms": [],
            "red_flag_breakdown": {},
            "credibility_breakdown": {},
            "vader": {
                "compound": 0.0,
                "negative": 0.0
            }
        }

    red_flag_result, red_flag_hits = _match_lexicon(sentence, sentence_tokens, red_flag_lexicon)
    credibility_result, credibility_hits = _match_lexicon(sentence, sentence_tokens, credibility_lexicon)
    vader_raw = get_vader_scores(sentence)

    problematic_terms = extract_problematic_terms_from_sentence(sentence, red_flag_lexicon)

    risk_score = (
        red_flag_hits * 18
        + max(0.0, vader_raw["neg"] * 40)
        + max(0.0, abs(min(vader_raw["compound"], 0)) * 20)
        - credibility_hits * 8
    )

    if risk_score < 0:
        risk_score = 0.0
    if risk_score > 100:
        risk_score = 100.0

    risk_score = round(risk_score, 2)

    if risk_score > 70:
        risk_level = "High"
    elif risk_score > 40:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    return {
        "sentence": sentence,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "red_flag_hits": red_flag_hits,
        "credibility_hits": credibility_hits,
        "problematic_terms": problematic_terms,
        "red_flag_breakdown": red_flag_result,
        "credibility_breakdown": credibility_result,
        "vader": {
            "compound": vader_raw["compound"],
            "negative": vader_raw["neg"]
        }
    }


def get_high_risk_sentences(text, top_k=3, min_score=20.0):
    sentences = split_into_sentences(text)
    scored_sentences = []

    for sentence in sentences:
        result = score_sentence_risk(sentence)
        if result["risk_score"] >= min_score:
            scored_sentences.append(result)

    scored_sentences.sort(key=lambda x: x["risk_score"], reverse=True)

    return scored_sentences[:top_k]

def get_vader_scores(text: str) -> dict:
    scores = vader_analyzer.polarity_scores(text)
    compound_abs = abs(scores["compound"])

    if compound_abs >= 0.5:
        subjectivity = "strongly_subjective"
    elif compound_abs >= 0.2:
        subjectivity = "weakly_subjective"
    else:
        subjectivity = "objective"

    scores["subjectivity"] = subjectivity
    return scores


def _match_lexicon(text: str, tokens: list[str], lexicon: dict) -> tuple[dict, int]:
    results = {}
    total_hits = 0
    text_lower = text.lower()

    for category, words in lexicon.items():
        hits = []
        for word in words:
            if " " in word:
                if word in text_lower:
                    hits.append(word)
            else:
                if word in tokens:
                    hits.append(word)

        count = len(hits)
        total_hits += count
        results[category] = {
            "count": count,
            "hits": hits,
        }

    return results, total_hits


def _emotion_scores(tokens: list[str], nrc_df: pd.DataFrame) -> dict:
    if nrc_df.empty:
        return {}

    emotions = [
        "anger", "fear", "disgust", "sadness", "joy",
        "trust", "anticipation", "surprise", "positive", "negative"
    ]

    result = {}
    for emotion in emotions:
        emotion_words = set(nrc_df[nrc_df["emotion"] == emotion]["word"].tolist())
        hits = [t for t in tokens if t in emotion_words]
        result[emotion] = {
            "count": len(hits),
            "percentage": round((len(hits) / len(tokens) * 100), 2) if tokens else 0.0,
        }
    return result


def verdict_to_score(verdict: str, red_flag_pct: float, credibility_pct: float, vader_scores: dict) -> float:
    base_map = {
        "Likely Real (low red flag)": 20.0,
        "Adjusted Real (red flag present but high credibility)": 35.0,
        "Suspicious": 60.0,
        "Likely Fake": 80.0,
        "Likely Fake (VADER confirmed)": 90.0,
    }
    base = base_map.get(verdict, 50.0)

    # mild numeric refinement
    adjusted = base + min(red_flag_pct, 15) * 0.8 - min(credibility_pct, 15) * 0.5
    if vader_scores["compound"] <= -0.5 and vader_scores["negative"] >= 0.15:
        adjusted += 5

    return round(max(0.0, min(100.0, adjusted)), 2)


def score_to_risk(score: float) -> str:
    if score > 70:
        return "High"
    if score > 40:
        return "Medium"
    return "Low"


# =========================
# Main model-B function
# =========================
def run_model_b(title: str, content: str) -> dict:
    text = f"{title}. {content}".strip()
    tokens = preprocess_text(text)
    high_risk_sentences = get_high_risk_sentences(text, top_k=3, min_score=20.0)

    vulnerability_words = []
    for item in high_risk_sentences:
        for term_info in item["problematic_terms"]:
            vulnerability_words.append(term_info)

    dedup_vulnerability_words = []
    seen_terms = set()

    for item in vulnerability_words:
        key = (item["term"], item["category"])
        if key not in seen_terms:
            seen_terms.add(key)
            dedup_vulnerability_words.append(item)
    total_tokens = len(tokens)

    if total_tokens == 0:
        return {
            "score": "0.0%",
            "risk": "Low",
            "breakdown": {
                "red_flag_pct": 0.0,
                "credibility_pct": 0.0,
                "vader_negative": 0.0,
                "vader_compound_abs": 0.0,
            },
            "evidence": {
                "red_flag": {},
                "credibility": {},
                "emotion_scores": {},
                "vader": {},
            },
            "signals": [],
            "verdict": "Empty",
        }

    red_flag_result, red_flag_hits = _match_lexicon(text, tokens, red_flag_lexicon)
    credibility_result, credibility_hits = _match_lexicon(text, tokens, credibility_lexicon)
    emotion_result = _emotion_scores(tokens, NRC_DF)
    vader_raw = get_vader_scores(text)

    red_flag_pct = round(red_flag_hits / total_tokens * 100, 2)
    credibility_pct = round(credibility_hits / total_tokens * 100, 2)

    if red_flag_pct < 3:
        verdict = "Likely Real (low red flag)"
    elif red_flag_pct < 15:
        if credibility_pct >= 30:
            verdict = "Adjusted Real (red flag present but high credibility)"
        else:
            verdict = "Suspicious"
    else:
        verdict = "Likely Fake"

    if verdict == "Suspicious":
        if vader_raw["compound"] <= -0.5 and vader_raw["neg"] >= 0.15:
            verdict = "Likely Fake (VADER confirmed)"

    lexicon_score = verdict_to_score(
        verdict=verdict,
        red_flag_pct=red_flag_pct,
        credibility_pct=credibility_pct,
        vader_scores={
            "compound": vader_raw["compound"],
            "negative": vader_raw["neg"],
        },
    )

    signals = []
    if red_flag_pct >= 15:
        signals.append("High red-flag density")
    if vader_raw["compound"] <= -0.5 and vader_raw["neg"] >= 0.15:
        signals.append("Strong negative emotional framing")
    if credibility_pct >= 20:
        signals.append("Credibility markers present")

    return {
        "score": f"{lexicon_score}%",
        "risk": score_to_risk(lexicon_score),
        "breakdown": {
            "red_flag_pct": red_flag_pct,
            "credibility_pct": credibility_pct,
            "vader_negative": round(vader_raw["neg"] * 100, 2),
            "vader_compound_abs": round(abs(vader_raw["compound"]) * 100, 2),
        },
            "evidence": {
            "red_flag": red_flag_result,
            "credibility": credibility_result,
            "emotion_scores": emotion_result,
            "vader": {
                "compound": vader_raw["compound"],
                "positive": vader_raw["pos"],
                "negative": vader_raw["neg"],
                "neutral": vader_raw["neu"],
                "subjectivity": vader_raw["subjectivity"]
            },
            "high_risk_sentences": high_risk_sentences,
            "vulnerability_words": dedup_vulnerability_words
        },
        "signals": signals,
        "verdict": verdict,
    }