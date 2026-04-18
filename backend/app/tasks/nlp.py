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
from celery import shared_task
from app import db
from app.models import Article, ModelOutput

warnings.filterwarnings("ignore")

logging.info("Loading NLP models...")

# Load Models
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
    function_to_apply="none",
)

_topic_mod = pipeline("zero-shot-classification", model="MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli", 
            hypothesis_template="This text {}.")
_nlp = spacy.load("en_core_web_sm")
_emotion_analyzer = pipeline(
    "text-classification", model="SamLowe/roberta-base-go_emotions", top_k=None
)

logging.info("NLP models loaded.")

# All patterns to assess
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

_RISKY_LABELS = [
    ("invents or fabricates political information rather than drawing on real events or facts", 1.0),
    ("selectively uses real political facts to construct a misleading or distorted impression", 0.9),
]
_SAFE_LABELS = [
    "accurately represents real political events and facts without distortion or invention",
]

_LABEL_CONVERSION = {
    "invents or fabricates political information rather than drawing on real events or facts": "Fabricated",
    "selectively uses real political facts to construct a misleading or distorted impression": "Deceptive Framing",
    "accurately represents real political events and facts without distortion or invention":   "Factual",
}

_ALL_LABELS     = [phrase for phrase, _ in _RISKY_LABELS] + _SAFE_LABELS
_RISKY_PHRASES  = {phrase for phrase, _ in _RISKY_LABELS}
_RISKY_WEIGHTS  = {phrase: weight for phrase, weight in _RISKY_LABELS}
_TOTAL_WEIGHT   = sum(w for _, w in _RISKY_LABELS)

# Topic model input: title + first 200 + last 150 words to stay within the 512-token limit
_TOPIC_HEAD_WORDS = 200
_TOPIC_TAIL_WORDS = 150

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
_MIN_QUOTE_WORDS = 4


def topic_vulnerability_score(scores_by_phrase: dict) -> float:
    """
    Convert zero-shot topic classification scores into a 0-100 vulnerability score.

    Computes a weighted average of risky label scores, then dampens it by the
    average of safe label scores. The continuous dampening replaces the old binary
    heuristic (+10 if risky > safe), preventing cliff-edge scoring.

    Formula:
        weighted_risky = Σ(score_i x weight_i) / Σ(weight_i)
        safe_avg       = mean(safe label scores)
        raw            = weighted_risky - (0.5 x safe_avg)
        score          = clamp(0, 100, raw x 150)

    Args:
        scores_by_phrase: dict mapping full label phrase to classifier score (0-1).

    Returns:
        float clamped to [0, 100].
    """
    weighted_risky = sum(
        scores_by_phrase[phrase] * weight
        for phrase, weight in _RISKY_LABELS
    ) / _TOTAL_WEIGHT

    safe_avg = sum(scores_by_phrase[phrase] for phrase in _SAFE_LABELS) / len(_SAFE_LABELS)

    return max(0.0, min(100.0, weighted_risky * 200))

def _has_real_quote(sent_text: str) -> bool:
    """
    Return True if the sentence contains a direct quote of at least _MIN_QUOTE_WORDS words.

    Matches text enclosed in straight or curly double-quote characters.
    Short quoted fragments (e.g. single words) are ignored to avoid false positives.
    """
    for match in _QUOTE_PATTERN.finditer(sent_text):
        quoted = match.group(1).strip()
        if len(quoted.split()) >= _MIN_QUOTE_WORDS:
            return True
    return False

def _clean_text(text):
    """
    Strip boilerplate noise patterns from article text and collapse whitespace.

    Removes common scraper artefacts (ABC acknowledgements, photo captions, topic
    tags, etc.) defined in _NOISE_PATTERNS before NLP processing.
    """
    for pattern in _NOISE_PATTERNS:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()

def sentence_splitting(text):
    doc = _nlp(text)
    return [sent.text_with_ws for sent in doc.sents]

def normalize_score(score: float) -> dict:
    """
    Convert a raw parlasent regressor score (0-5) to a direction and intensity.

    The model's neutral midpoint is 2.5. Distance from that midpoint is mapped to
    a 0-100 intensity value.

    Args:
        score: Raw model output in [0, 5].

    Returns:
        dict with keys:
            "intensity" (float 0-100) — how far from neutral.
            "direction" ("Positive" | "Negative") — sentiment polarity.
    """
    score = max(0.0, min(5.0, score))  # clamp to valid range
    intensity = abs(score - 2.5) / 2.5 * 100
    direction = "Positive" if score >= 2.5 else "Negative"
    return {"intensity": round(intensity, 1), "direction": direction}

def analyze_emotions(sentences: list[str], top_n_emotions: int = 3):
    """
    Identify the dominant emotions across a list of sentences and the sentences
    that best exemplify each emotion.

    Runs the go_emotions classifier over all sentences, aggregates per-emotion
    scores, and returns the top N emotions (excluding neutral).

    Args:
        sentences: List of sentence strings to analyse.
        top_n_emotions: Number of top emotions to return (default 3).

    Returns:
        dict mapping emotion label to a tuple of:
            (aggregate_score_pct: int, top_sentences: list[tuple[str, float]])
        where top_sentences contains the two sentences with the highest score
        for that emotion.
    """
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
    """
    Measure how well-sourced an article is using attribution and quote signals.

    Uses two detection strategies:
        1. Dependency parsing — named entities (PERSON/ORG) that are the subject
           of an attribution verb (e.g. "said", "claimed", "confirmed").
        2. Phrase matching — named entities following phrases like "according to".

    A higher score means poorer sourcing (more vulnerable), since the final score
    is inverted: score = 100 - raw_sourcing_quality * 100.

    Args:
        clean_content: Article text after noise removal.

    Returns:
        dict with keys:
            "score" (float 0-100) — vulnerability score (higher = less sourced).
            "unique_attributed_sources" (int) — number of distinct named sources.
            "attribution_rate" (float) — normalised rate of attributed sentences.
            "quote_rate" (float) — normalised rate of sentences with direct quotes.
            "n_sentences" (int) — total sentence count.
            "sources" (dict) — map of source name → list of sentences citing it.
    """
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
        min(n_unique_sources, 5) / 5 * 0.1
    )
    signals["score"] = 100 - round(min(raw * 100, 100), 1)

    return signals


def _analyze(title, content):
    """
    Run the full fake-news vulnerability pipeline on a single article.

    Computes five sub-scores and combines them into a weighted total:
        - Sentiment (30%): mean sentence intensity above a neutral baseline.
        - Emotional (10%): presence of high-arousal emotions.
        - Integrity (30%): inverse of source attribution density.
        - Intent (30%): zero-shot topic classification toward risky categories.
        - Style (bonus): simple linguistic red flags (e.g. question-mark headline).

    Args:
        title: Article headline string.
        content: Full article body string (uncleaned).

    Returns:
        dict with keys:
            "score" (float 0-100) — overall vulnerability score.
            "risk" ("Low" | "Medium" | "High") — bucketed risk label.
            "breakdown" (dict) — individual sub-scores keyed by signal name.
            "evidence" (dict) — supporting data for each signal (sentences, entities, etc.).
            "linguistic" (dict) — high-risk sentiment sentences for frontend highlighting.
    """
    clean_content = _clean_text(content)
    high_risk_sentences_sent = {"Positive": [], "Negative": []}
    sentences = sentence_splitting(clean_content)
    sent_results = pipe(sentences)
    scored = []
    for idx, result in enumerate(sent_results):
        score = result["score"]
        norm = normalize_score(score)
        scored.append((sentences[idx], score, norm['intensity'], norm['direction']))

    positives = sorted(
        [s for s in scored if s[3] == 'Positive' and s[2]>80],
        key=lambda x: x[2],
        reverse=True
    )
    negatives = sorted(
        [s for s in scored if s[3] == 'Negative' and s[2]>80],
        key=lambda x: x[2],
        reverse=True
    )

    soft_threshold = 60
    sent_score = int(min(100, sum(max(0, s[2] - soft_threshold) for s in scored) / len(scored) * 2.5))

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
        else:
            emo_score += 0.5 * emotions[emoti][0] * 0.33

    # Source Attribution
    attr_details = measure_source_density(clean_content)
    attr_score = attr_details["score"]

    # Topic intent — title + first 200 + last 150 words to capture lede and conclusion
    words = clean_content.split()
    head = words[:_TOPIC_HEAD_WORDS]
    tail = words[-_TOPIC_TAIL_WORDS:] if len(words) > _TOPIC_HEAD_WORDS + _TOPIC_TAIL_WORDS else []
    topic_input = title + " " + " ".join(head + tail)
    topic_result = _topic_mod(
        topic_input,
        candidate_labels=_ALL_LABELS,
        multi_label=False,
    )

    scores_by_phrase = dict(zip(topic_result["labels"], topic_result["scores"]))
    topic_evidence   = {_LABEL_CONVERSION.get(phrase, phrase): round(s * 100) for phrase, s in scores_by_phrase.items()}
    topic_score      = topic_vulnerability_score(scores_by_phrase)

    # Linguistic style
    style_score = 0
    if "?" in title:
        style_score += 5

    # Final weighted score
    total_vulnerability = (
        (sent_score * 0.30)
        + (emo_score * 0.10)
        + (attr_score * 0.40)
        + (topic_score * 0.20)
        + (style_score)
    )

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
        },
        "linguistic": {
            "high_risk_sentiment_sentences": high_risk_sentences_sent,
        },
        "sentences_splitted" : sentences,
    }


@shared_task(queue="nlp")
def run_nlp(article_id):
    """
    Celery task: run NLP analysis on an article and persist the result.

    Fetches the article by ID, calls _analyze(), writes a ModelOutput row,
    and updates the article status to "processed".

    Args:
        article_id: Primary key of the Article to process.
    """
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