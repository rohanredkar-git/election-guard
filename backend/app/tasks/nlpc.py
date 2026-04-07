import re
import logging
import warnings
import spacy
from collections import defaultdict
from transformers import (
    pipeline,
    AutoModelForSequenceClassification,
    AutoTokenizer,
    AutoConfig,
    TextClassificationPipeline,
)
# from celery import shared_task
# from app import db
# from app.models import Article, ModelOutput

import json
# import os

warnings.filterwarnings("ignore")

# logging.info("Loading NLP models...")

MODEL = "classla/xlm-r-parlasent"
tokenizer = AutoTokenizer.from_pretrained(MODEL)
config = AutoConfig.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(MODEL)

pipe = TextClassificationPipeline(
    model=model,
    tokenizer=tokenizer,
    return_all_scores=True,
    task="sentiment_analysis",
    device=-1,
    function_to_apply="none"
)

_topic_mod = pipeline(
        "zero-shot-classification", 
        model="facebook/bart-large-mnli"
)
_nlp = spacy.load("en_core_web_sm")

_emotion_analyzer = pipeline(
    "text-classification", 
    model="SamLowe/roberta-base-go_emotions", 
    top_k=None
)

# logging.info("NLP models loaded.")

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

_ATTRIBUTION_VERBS = {
    "say", "tell", "claim", "state", "confirm", "explain",
    "argue", "note", "add", "report", "announce", "write",
    "warn", "suggest", "indicate", "stress", "emphasise",
    "deny", "allege", "reveal", "disclose"
}

_ATTRIBUTION_PHRASE = re.compile(
    r'\baccording to\b|\bper\b(?=\s+[A-Z])|\bcited by\b',
    re.IGNORECASE
)

_SOURCE_ENTITY_TYPES = {"PERSON", "ORG"}

_QUOTE_PATTERN = re.compile(r'["\u201c](.+?)["\u201d]')
_MIN_QUOTE_WORDS = 4  # tune this against your corpus

def _has_real_quote(sent_text: str) -> bool:
    for match in _QUOTE_PATTERN.finditer(sent_text):
        quoted = match.group(1).strip()
        if len(quoted.split()) >= _MIN_QUOTE_WORDS:
            return True
    return False

def _clean_text(text):
    for pattern in _NOISE_PATTERNS:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()

def normalize_score(score: float) -> dict:
    score = max(0.0, min(5.0, score))  # clamp to valid range
    intensity = abs(score - 2.5) / 2.5 * 100
    direction = "Positive" if score >= 2.5 else "Negative"
    return {"intensity": round(intensity, 1), "direction": direction}

def analyze_emotions(sentences: list[str], top_n_emotions: int = 3):
    results = _emotion_analyzer(sentences)
    emotion_totals = defaultdict(float)
    for scores in results:
        for e in scores:
            if e["label"] == "neutral":
                continue
            emotion_totals[e["label"]] += e["score"]

    top_emotions = sorted(emotion_totals, key=emotion_totals.get, reverse=True)[
        :top_n_emotions
    ]
    output = {}
    for emotion in top_emotions:
        sentence_scores = []
        for sentence, scores in zip(sentences, results):
            score = next(e["score"] for e in scores if e["label"] == emotion)
            sentence_scores.append((sentence, score))

        sentence_scores.sort(key=lambda x: x[1], reverse=True)
        output[emotion] = (
            int((emotion_totals[emotion] / len(sentences)) * 100),
            sentence_scores[:2],
        )

    return output

def measure_source_density(clean_content: str) -> dict:
    doc = _nlp(clean_content)
    sentences = list(doc.sents)
    n_sentences = len(sentences)

    if n_sentences == 0:
        return {"score": 0, "signals": {}}
    attribution_evidence = {}
    attributed_sources: set[str] = set()
    sentences_with_quotes: int = 0
    sentences_with_attribution: int = 0

    for sent in sentences:
        sent_text = sent.text

        has_attribution = False

        # Signal 1: dependency-based — entity is subject of an attribution verb
        for token in sent:
            if token.lemma_.lower() in _ATTRIBUTION_VERBS:
                for child in token.children:
                    if child.dep_ in ("nsubj", "nsubjpass"):
                        for ent in sent.ents:
                            if (
                                ent.label_ in _SOURCE_ENTITY_TYPES
                                and ent.start <= child.i < ent.end
                            ):
                                attributed_sources.add(ent.text.lower())
                                if ent.text.lower() not in attribution_evidence:
                                    attribution_evidence[ent.text.lower()] = {sent_text}
                                else:
                                    attribution_evidence[ent.text.lower()].add(sent_text)
                                has_attribution = True

        # Signal 2: phrase-based — "according to [entity]"
        for match in _ATTRIBUTION_PHRASE.finditer(sent_text):
            phrase_end_char = sent.start_char + match.end()
            for ent in sent.ents:
                if (
                    ent.label_ in _SOURCE_ENTITY_TYPES
                    and 0 <= (ent.start_char - phrase_end_char) < 60
                ):
                    attributed_sources.add(ent.text.lower())
                    if ent.text.lower() not in attribution_evidence:
                        attribution_evidence[ent.text.lower()] = {sent_text}
                    else:
                        attribution_evidence[ent.text.lower()].add(sent_text)
                    has_attribution = True

        if has_attribution:
            sentences_with_attribution += 1

        # Signal 3: sentence contains a direct quote
            # if any(c in sent_text for c in ('"', '\u201c', '\u201d')):
            #     sentences_with_quotes += 1
        if _has_real_quote(sent_text):
            sentences_with_quotes += 1

    n_unique_sources = len(attributed_sources)
    attribution_rate = min(1,((sentences_with_attribution / n_sentences) / 0.25))
    quote_rate = min(1,((sentences_with_quotes / n_sentences) / 0.1))
    for key in attribution_evidence.keys():
        attribution_evidence[key] = list(attribution_evidence[key])
    # Keep signals separate
    signals = {
        "unique_attributed_sources": n_unique_sources,
        "attribution_rate": round(attribution_rate, 3),   # % sentences with a detected source
        "quote_rate": round(quote_rate, 3),               # % sentences with a direct quote
        "n_sentences": n_sentences,
        "sources": attribution_evidence,
    }

    raw = (attribution_rate * 0.6) + (quote_rate * 0.3) + (
        min(n_unique_sources, 5) / 5 * 0.1  # cap unique source bonus at 5
    )
    signals["score"] = 100 - round(min(raw * 100, 100), 1)

    return signals


def _analyze_linguistic_markers(text):
    text_lower = text.lower()
    found = {}
    for category, words in _LINGUISTIC_MARKERS.items():
        matched = [w for w in words if w in text_lower]
        if matched:
            found[category] = matched
    markers = _LINGUISTIC_MARKERS

    sentences = re.split(r"(?<=[.!?])\s+", text)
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
                    found_terms.append({"term": word, "category": category})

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

            sentence_results.append(
                {
                    "sentence": sentence,
                    "risk_score": risk_score,
                    "risk_level": risk_level,
                    "problematic_terms": found_terms,
                }
            )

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

    return {"sentence_results": sentence_results[:3], "vulnerability_words": found}


def _analyze(title, content):
    clean_content = _clean_text(content)
    high_risk_sentences_sent = {"Positive": [], "Negative": []}
    sentences = re.split(r"(?<=[.!?])\s+", clean_content)
    sent_results = pipe(sentences)
    # for idx, result in enumerate(sent_results):
    #     score = result["score"]
    #     norm = normalize_score(score)
    #     if norm["intensity"] >= 85:
    #         high_risk_sentences_sent[norm["direction"]].append(sentences[idx])
    # sent_score = int(
    #     (
    #         (
    #             min(
    #                 100,
    #                 1.25 * len(high_risk_sentences_sent["Positive"])
    #                 + len(high_risk_sentences_sent["Negative"]),
    #             )
    #         )
    #         / len(sentences)
    #     )
    #     * 100
    # )
    scored = []
    for idx, result in enumerate(sent_results):
        score = result["score"]
        norm = normalize_score(score)
        scored.append((sentences[idx], score, norm['intensity'], norm['direction']))

    # Sort and pick top 2 per direction
    # Positive → highest raw score; Negative → lowest raw score
    positives = sorted(
        [s for s in scored if s[3] == 'Positive' and s[2]>80],
        key=lambda x: x[2],
        reverse=True
    )
    negatives = sorted(
        [s for s in scored if s[3] == 'Negative' and s[2]>80],
        key=lambda x: x[2], 
        reverse=True   # ascending: lowest score = most negative
    )
    sent_score = int(min(1,1.25*(len(positives)+len(negatives))/len(sentences))*100)

    high_risk_sentences_sent = {
        'Positive': [s[0] for s in positives[:2]],
        'Negative': [s[0] for s in negatives[:2]],
    }
    # Emotional / sentiment
    emotions = analyze_emotions(sentences)
    emo_score = 0
    for emoti in emotions.keys():
        if emoti in {
            "surprise",
            "realization",
            "love",
            "disgust",
            "fear",
            "admiration",
            "anger",
            "admiration",
            "nervousness",
            "grief",
        }:
            emo_score += 1 * emotions[emoti][0] * 0.33
        # elif emoti in {'annoyance','approval','confusion','desire','disappointment','disapproval','embarassment','excitement'}:
        else:
            emo_score += 0.5 * emotions[emoti][0] * 0.33

    # doc = _nlp(clean_content)
    # entity_evidence = {"PERSON": [], "ORG": [], "GPE": [], "DATE": []}
    # for ent in doc.ents:
    #     if (
    #         ent.label_ in entity_evidence
    #         and ent.text.lower() not in _ENTITY_BLACKLIST
    #         and len(ent.text) > 2
    #     ):
    #         entity_evidence[ent.label_].append(ent.text)
    # for k in entity_evidence:
    #     entity_evidence[k] = list(set(entity_evidence[k]))
    # all_ents = [item for sublist in entity_evidence.values() for item in sublist]
    # word_count = len(clean_content.split())
    # density = (len(set(all_ents)) / word_count) * 100 if word_count > 0 else 0
    # attr_score = max(0, 100 - (density * 15))

    attr_details = measure_source_density(clean_content)
    attr_score = attr_details["score"]

    # Topic intent
    topic_res = _topic_mod(clean_content, _TOPIC_LABELS)
    topic_evidence = {
        l: round(s * 100) for l, s in zip(topic_res["labels"], topic_res["scores"])
    }
    # top_label = topic_res["labels"][0]
    topic_score = 0
    if topic_res["labels"][0] in ["conspiracy theory", "unverified rumor"]:
        topic_score += 15
    topic_score += topic_evidence["conspiracy theory"]
    topic_score += topic_evidence["unverified rumor"]

    topic_score = min(100, topic_score)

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

    # Final weighted score
    total_vulnerability = (
        (sent_score * 0.30)
        + (emo_score * 0.10)
        + (attr_score * 0.30)
        + (topic_score * 0.25)
        + (style_score * 0.05)
    )
    if sent_score > 60:
        total_vulnerability += 5
    if emo_score > 60:
        total_vulnerability += 5
    if attr_score > 60:
        total_vulnerability += 5
    if topic_score > 60:
        total_vulnerability += 5
    if style_score > 60:
        total_vulnerability += 5

    total_vulnerability = min(100, total_vulnerability)
    

    return {
        "score": round(total_vulnerability, 2),
        "risk": (
            "High"
            if total_vulnerability > 70
            else "Medium" if total_vulnerability > 40 else "Low"
        ),
        "breakdown": {
            "sentiment": int(round(sent_score, 0)),
            "emotional": int(round(emo_score, 0)),
            "integrity": int(round(attr_score, 0)),
            "intent": int(round(topic_score, 0)),
            "style": int(round(style_score, 0)),
        },
        "evidence": {
            "sentiment": sent_results,
            "emotions": emotions,
            "topics": topic_evidence,
            "entities": attr_details["sources"],
            "linguistic": vulnerability_words,
        },
        "linguistic": {
            "high_risk_sentiment_sentences": high_risk_sentences_sent,
            "high_risk_sentences": high_risk_sentences,
        },
    }


# @shared_task(queue="nlp")
# def run_nlp(article_id):
#     logging.info(f"Received NLP processing request for article ID: {article_id}")
#     article = Article.query.filter_by(id=article_id).first()
#     logging.info(f"Article title: {article.title}")

#     result = _analyze(article.title, article.content)

#     model_output = ModelOutput(
#         article=article_id, model_slug="nlp-model-v1", outputs=result
#     )
#     db.session.add(model_output)
#     Article.query.filter_by(id=article_id).update({"status": "processed"})
#     db.session.commit()

#     logging.info(
#         f"Completed NLP processing for article ID: {article_id} | score: {result['score']} | risk: {result['risk']}"
#     )

with open('election_articles_dataset(1).json', 'r') as f:
    my_arts = json.load(f)

total_diff = 0

for art in my_arts:
    resuu = _analyze(art["title"],art["content"])
    print(f"Article: {art["id"]}")
    print(f"Calculated Score: {resuu["score"]}")
    print(f"Real score: {art["vulnerability_score"]}")
    print(f"Diff: {abs(resuu["score"] - art["vulnerability_score"])}")
    total_diff += abs(resuu["score"] - art["vulnerability_score"])
    print(f"\nLoading Next...\n\n")

print(f"Overall average diff: {total_diff/len(my_arts)}")