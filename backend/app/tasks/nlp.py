import re
import logging
import warnings
import spacy
from transformers import pipeline
from celery import shared_task
from app import db
from app.models import Article, ModelOutput

warnings.filterwarnings("ignore")

logging.info("Loading NLP models...")
_sentiment_mod = pipeline(
    "sentiment-analysis", model="ProsusAI/finbert"
)
_topic_mod = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
_nlp = spacy.load("en_core_web_sm")
_emotion_analyzer = pipeline(
    "text-classification", model="SamLowe/roberta-base-go_emotions", top_k=None
)
logging.info("NLP models loaded.")

_NOISE_PATTERNS = [
    r"Personalise the news.*let us know",
    r"Find any issues using dark mode\?.*know",
    r"Sign up to get the latest.*ABC",
    r"This service may include material from.*reproduced",
    r"We acknowledge Aboriginal and Torres Strait Islander.*work",
    r"Topic:[A-Za-z\s&]+",
    r"Analysis by [A-Za-z\s]+",
    r"\(ABC News: [A-Za-z\s]+\)",
    r"\(Reuters: [A-Za-z\s]+\)",
    r"\(AAP: [A-Za-z\s]+\)",
]

_LINGUISTIC_MARKERS = {
    "Sensationalist": [
        "embarrassing",
        "disturbing",
        "shocking",
        "unbelievable",
        "despicable",
        "infantile",
        "demonic",
    ],
    "Bias/Hostile": ["enemies", "haters", "dishonest", "fake", "angry", "poisonous"],
    "Exaggeration": ["just", "every", "never", "always", "huge", "worst"],
}

_TOPIC_LABELS = [
    "legitimate reporting",
    "conspiracy theory",
    "political satire",
    "unverified rumor",
]
_ENTITY_BLACKLIST = {"content", "reuters", "media", "abc news", "aap"}


def _clean_text(text):
    for pattern in _NOISE_PATTERNS:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def _analyze_linguistic_markers(text):
    text_lower = text.lower()
    found = {}
    for category, words in _LINGUISTIC_MARKERS.items():
        matched = [w for w in words if w in text_lower]
        if matched:
            found[category] = matched
    markers = _LINGUISTIC_MARKERS

    sentences = re.split(r'(?<=[.!?])\s+', text)
    sentence_results = []
    all_terms = []

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        sentence_lower = sentence.lower()
        found_terms = []

        for category, words in markers.items():
            for word in words:
                if word in sentence_lower:
                    found_terms.append({
                        "term": word,
                        "category": category
                    })

        if found_terms:
            risk_score = len(found_terms) * 20
            if risk_score > 100:
                risk_score = 100

            if risk_score > 70:
                risk_level = "High"
            elif risk_score > 40:
                risk_level = "Medium"
            else:
                risk_level = "Low"

            sentence_results.append({
                "sentence": sentence,
                "risk_score": risk_score,
                "risk_level": risk_level,
                "problematic_terms": found_terms
            })

            for item in found_terms:
                all_terms.append(item)

    dedup_terms = []
    seen = set()
    for item in all_terms:
        key = (item["term"], item["category"])
        if key not in seen:
            seen.add(key)
            dedup_terms.append(item)

    sentence_results.sort(key=lambda x: x["risk_score"], reverse=True)

    return {
        "sentence_results": sentence_results[:3],
        "vulnerability_words": found
    }


def _analyze(title, content):
    clean_content = _clean_text(content)
    model_input = clean_content[:512]
    detected_features = []

    # Emotional / sentiment
    sent_res = _sentiment_mod(model_input)[0]
    emotions = _emotion_analyzer(model_input)[0]
    top_3_emotions = sorted(emotions, key=lambda x: x["score"], reverse=True)[:3]
    emo_evidence = {e["label"]: int(round(e["score"] * 100)) for e in top_3_emotions}

    emo_dict = {e["label"]: e["score"] for e in emotions}
    sent_score = 15
    if emo_dict.get("surprise", 0) > 0.3:
        sent_score = 100
        detected_features.append("EIN Signal: Clickbait pattern (High Surprise)")
    elif emo_dict.get("fear", 0) > 0.2:
        sent_score = 90
        detected_features.append("EIN Signal: Propaganda pattern (High Fear)")
    elif emo_dict.get("disgust", 0) > 0.3:
        sent_score = 70
        detected_features.append("EIN Signal: Satire pattern (High Disgust)")
    elif sent_res["label"] == "LABEL_0":
        sent_score = sent_res["score"] * 80
        detected_features.append(f"Negative tone: {round(sent_res['score']*100)}%")

    # Source integrity (entity density)
    doc = _nlp(clean_content[:1000])
    entity_evidence = {"PERSON": [], "ORG": [], "GPE": [], "DATE": []}
    for ent in doc.ents:
        if (
            ent.label_ in entity_evidence
            and ent.text.lower() not in _ENTITY_BLACKLIST
            and len(ent.text) > 2
        ):
            entity_evidence[ent.label_].append(ent.text)
    for k in entity_evidence:
        entity_evidence[k] = list(set(entity_evidence[k]))
    all_ents = [item for sublist in entity_evidence.values() for item in sublist]
    word_count = len(clean_content.split())
    density = (len(set(all_ents)) / word_count) * 100 if word_count > 0 else 0
    attr_score = max(0, 100 - (density * 15))

    # Topic intent
    topic_res = _topic_mod(model_input, _TOPIC_LABELS)
    topic_evidence = {
        l: round(s * 100) for l, s in zip(topic_res["labels"], topic_res["scores"])
    }
    top_label = topic_res["labels"][0]
    topic_score = (
        topic_res["scores"][0] * 100
        if top_label in ["conspiracy theory", "unverified rumor"]
        else 20
    )

    # Linguistic style
    problematic_lexicon = _analyze_linguistic_markers(clean_content)
    high_risk_sentences = problematic_lexicon["sentence_results"]
    vulnerability_words = problematic_lexicon["vulnerability_words"]
    num_problems = sum(len(v) for v in vulnerability_words.values())
    style_score = min(100, num_problems * 15)
    if "?" in title or ";" in title:
        style_score += 20
    if style_score > 100:
        style_score = 100
    # num_problems = len(vulnerability_words)
    # style_score = min(100, num_problems * 15)

    # if "?" in title or ";" in title:
    #     style_score += 20
    #     if style_score > 100:
    #         style_score = 100

    # Final weighted score
    total_vulnerability = (
        (sent_score * 0.35)
        + (attr_score * 0.35)
        + (topic_score * 0.20)
        + (style_score * 0.10)
    )

    return {
        "score": round(total_vulnerability, 2),
        "risk": (
            "High"
            if total_vulnerability > 70
            else "Medium" if total_vulnerability > 40 else "Low"
        ),
        "breakdown": {
            "emotional": int(round(sent_score, 0)),
            "integrity": int(round(attr_score, 0)),
            "intent": int(round(topic_score, 0)),
            "style": int(round(style_score, 0)),
        },
        "evidence": {
            "emotions": emo_evidence,
            "topics": topic_evidence,
            "entities": entity_evidence,
            "linguistic": vulnerability_words,
        },
        "linguistic": {
            "high_risk_sentences": high_risk_sentences
        },
        "signals": list(set(detected_features)),
        "cleaned_preview": clean_content[:150] + "...",
    }


@shared_task(queue="nlp")
def run_nlp(article_id):
    logging.info(f"Received NLP processing request for article ID: {article_id}")
    article = Article.query.filter_by(id=article_id).first()
    logging.info(f"Article title: {article.title}")

    result = _analyze(article.title, article.content)

    model_output = ModelOutput(
        article=article_id, model_slug="nlp-model-v1", outputs=result
    )
    db.session.add(model_output)
    Article.query.filter_by(id=article_id).update({"status": "processed"})
    db.session.commit()

    logging.info(
        f"Completed NLP processing for article ID: {article_id} | score: {result['score']} | risk: {result['risk']}"
    )
