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
    device=-1,  # use -1 for CPU, 0 for first GPU
    function_to_apply="none",  # important: skips softmax since this is a regressor
)

_topic_mod = pipeline("zero-shot-classification", model="MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli", 
            hypothesis_template="This text {}.")
_nlp = spacy.load("en_core_web_sm")
_emotion_analyzer = pipeline(
    "text-classification", model="SamLowe/roberta-base-go_emotions", top_k=None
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

_TOPIC_HYPOTHESES = {
    "factual news reporting":     "reports verifiable facts with sources",
    "opinion piece":              "expresses the author's personal opinion",
    "satire":                     "is humor or satire not meant to be taken literally",
    "misleading reporting":       "presents facts in a misleading way",
    "fabricated content":         "contains invented or false information",
    "conspiracy content":         "promotes a conspiracy theory",
}

# Pass the phrases as labels, then map scores back to display names
_HYPOTHESIS_PHRASES = list(_TOPIC_HYPOTHESES.values())
_PHRASE_TO_NAME = {v: k for k, v in _TOPIC_HYPOTHESES.items()}

_RISKY = {"misleading reporting", "fabricated content", "conspiracy content"}
_SAFE  = {"factual news reporting", "opinion piece", "satire"}
_WEIGHTS = {
    "misleading reporting": 0.8,
    "fabricated content":   0.8,
    "conspiracy content":   1.0,
}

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


def topic_vulnerability_score(scores_by_name):
    risky_max = max(scores_by_name[l] for l in _RISKY)
    safe_max  = max(scores_by_name[l] for l in _SAFE)
    weighted  = max(scores_by_name[l] * _WEIGHTS[l] for l in _RISKY)

    heuristic = 10 if risky_max > safe_max else 0
    return min(100, weighted * 100 + heuristic)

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
    clean_content = _clean_text(content)
    high_risk_sentences_sent = {"Positive": [], "Negative": []}
    sentences = re.split(r"(?<=[.!?])\s+", clean_content)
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

    # Topic intent
    topic_result = _topic_mod(
    clean_content,
    candidate_labels=_HYPOTHESIS_PHRASES,   # full phrases, not short names
    multi_label=True,
    )

    scores_by_name = {
        _PHRASE_TO_NAME[phrase]: score
        for phrase, score in zip(topic_result["labels"], topic_result["scores"])
    }

    topic_evidence = {name: round(s * 100) for name, s in scores_by_name.items()}
    topic_score    = topic_vulnerability_score(scores_by_name)

    # Linguistic style
    style_score = 0
    if "?" in title:
        style_score += 5

    # Final weighted score
    total_vulnerability = (
        (sent_score * 0.30)
        + (emo_score * 0.10)
        + (attr_score * 0.30)
        + (topic_score * 0.30)
        + (style_score)
    )
    if sent_score > 60:
        total_vulnerability += 5
    if emo_score > 60:
        total_vulnerability += 5
    if attr_score > 60:
        total_vulnerability += 5
    if topic_score > 60:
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
        },
        "linguistic": {
            "high_risk_sentiment_sentences": high_risk_sentences_sent,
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




articleetitle = 'Youth Wave Topples Veteran Politician in Historic Nepalese Election'
fakeart = 'Wake up, you\'re being lied to'

aeticleecont = 'The Slovenian government has alleged that Israeli intelligence firm Black Cube met with opposition politicians in a “direct attack” on the country’s sovereignty ahead of a parliamentary election next Sunday. The opposition party has rejected the accusations. Slovenia\'s prime minister Robert Golob has accused "foreign services" of interfering in the country\'s upcoming parliamentary elections after reports emerged that officials from Israeli private spy firm Black Cube allegedly visited the country in December and met the main opposition contender. A Slovenian rights group, together with an investigative journalist and two researchers, in a press conference on Monday claimed Black Cube was behind videos showing alleged corruption and linked it to former Prime Minister Janez Janša\'s Slovenian Democratic Party (SDS). "This is a direct attack against our sovereignty," Foreign Minister Tanja Fajon told Slovenian journalists in Brussels when asked about the allegations. She slammed "an attack against democracy" if the alleged foreign interference was proven. Earlier this month, a series of secretly recorded conversations with an influential Slovenian lobbyist, a lawyer, a former minister and a manager were published. The videos show them suggesting ways of influencing decisionmakers in Prime Minister Robert Golob\'s centre-left coalition government in order to speed up procedures or gain contracts. Some of those implicated said they had been recorded secretly at meetings with people claiming to represent foreign investors and were manipulated to compromise them and the authorities. Black Cube, which was founded in 2010 by former Israeli intelligence officers, describes itself as providing "intelligence services for high-profile litigations, arbitrations and white-collar crime cases." Nika Kovac, director of rights group Institute 8 March, told reporters earlier on Monday that the publication of the videos was "very similar to those released ahead of the elections in other countries in Europe and the world mostly attributed to intelligence company Black Cube." Weekly Mladina\'s investigative journalist Borut Mekina told the same press conference that he discovered Black Cube officials had visited Ljubljana three times by the end of last year. On their last visit on 22 December, Janša welcomed them personally at the SDS headquarters, Mekina said, citing undisclosed sources. Janša\'s SDS in a statement said they had never heard about Black Cube. He slammed "unprecedented corruption of the leftist elite" revealed through the videos. President Nataša Pirc Musar, who is not aligned with any political party, also raised concerns about the allegations. "The extent of the activities of external actors has not yet been fully disclosed or explained, but the activities presented to date seriously undermine the democratic foundations of the Republic of Slovenia, regardless of who leads the government or who is in the opposition," she said. **Sunday vote** Slovenians head to the polls next Sunday for parliamentary elections that could see the conservative opposition retake power from the liberal government of Prime Minister Robert Golob. While the conservative leader Janez Janša has long held a lead in the polls, the gap has closed significantly in recent weeks in the former Yugoslav nation of two million people. Janša, a three-time prime minister and ally of Hungary\'s Prime Minister Viktor Orbán, has campaigned to restore "Slovenian values," focusing on the "traditional family" and cutting state funding to NGOs. Also an admirer of US President Donald Trump, Janša has frequently clashed with Brussels and drawn mass protests at home, with critics accusing him of attacking media freedom and the judiciary and of undermining the rule of law during his third mandate as prime minister, which ended in 2022. "If the right-wing bloc wins, this would mean the fall of another liberal stronghold in Europe," argues political commentator Aljaž Pengov Bitenc, noting the rise of far-right parties across the continent.'
artiilow = 'The EC on Tuesday ordered the transfer and posting of several officials, including IAS and IPS officers in Kerala as part of the poll preparedness for the April 9 Assembly elections. In a communication addressed to the Chief Secretary of the state, the Election Commission of India said it had reviewed the election preparedness and directed immediate implementation of the reshuffle. According to the order, Narayanan (IPS-2011) has been posted as district police chief, Kozhikode, while Thomson Jose (IPS-2009) will serve as Deputy Inspector General of Police, Thrissur Range. Inbasekhar (IAS-2015) has been appointed as District Collector-cum-District Election Officer, Alappuzha. Vandana S (KAS) will take charge as Revenue Divisional Officer, Thaliparamba-cum-Returning Officer for Irikkur in Kannur district, and Sachin Krishna (KAS) as District Registrar General, Kannur-cum-Returning Officer for Dharmadam in the same district. The Commission directed that the transfers be effected with immediate effect and asked the state government to submit a compliance report on the joining of the officers by 11 AM on March 18. It also said that officers who have been transferred out should not be posted in any election-related assignments till the completion of the poll process. _Except for the headline, this story has not been edited by The Telegraph Online staff and has been published from a syndicated feed.'
artihigh = 'They are out to get you. Don\'t trust a single thing they say. Liars, all of them. Don\'t drink the water. Kill your neighbours. My mate told me they attacked him. Begin riots, I\'ve seen them already start around us. Riots are happening, you need to join and kill the leaders'
articlecont = 'To the editor: It’s about trust, I think. As we consider our choices for village government in our next election, whom do we trust? Some time ago, our mayor was accused of being involved in a physical altercation with our previous village manager. Having read reports in this newspaper about the event and subsequent investigation, I don’t believe the mayor is someone I can fully trust. I have been dismayed at the opacity of decision-making regarding the proposed Emergency Services Building on Petrova Ave. I absolutely agree that our emergency services personnel need more space and resources to do their critical work, but I do not trust that the proposed building is the best way to achieve this goal. So many questions have simply not been addressed, and Mark Wilson’s recent guest commentary in this paper raised many more questions about the process of securing the contractor. All along, it has appeared to me that some members of local government were committed to a previously-determined outcome regardless of environmental impacts, resident concerns, or the future consequences to taxpayers. One promising alternative might be the New York National Guard building, a massive facility already in place. I am heartened that potential use of that space is now being explored. Maybe it won’t work out. But until we investigate the option, we won’t know. Who can I trust to do the work required to make the best choices — not just for today, but for the future? I do not begrudge the taxes I pay as a village homeowner, but I want to be able to trust that people making decisions about the village’s future will be mindful of ramifications. That is why I plan to vote for Affordability, Civility, Transparency: Kelly Brunette, Dave Trudeau, and Jeremy Evans. I want to be able to trust my local government. Susan Nagle Olsen Saranac Lake'
print(_analyze(articleetitle,artihigh))
