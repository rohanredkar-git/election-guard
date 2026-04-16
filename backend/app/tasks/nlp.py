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

import json
import os

warnings.filterwarnings("ignore")

logging.info("Loading NLP models...")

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

def sentence_splitting(text):
    doc = _nlp(text)
    return [sent.text_with_ws for sent in doc.sents]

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
        sent_text = sent.text_with_ws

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

    sentences = sentence_splitting(text)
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
    sentences = sentence_splitting(clean_content)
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
        "sentences_splitted" : sentences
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


# articleetitle = 'Youth Wave Topples Veteran Politician in Historic Nepalese Election'
# fakeart = 'Wake up, you\'re being lied to'

# aeticleecont = 'The Slovenian government has alleged that Israeli intelligence firm Black Cube met with opposition politicians in a “direct attack” on the country’s sovereignty ahead of a parliamentary election next Sunday. The opposition party has rejected the accusations. Slovenia\'s prime minister Robert Golob has accused "foreign services" of interfering in the country\'s upcoming parliamentary elections after reports emerged that officials from Israeli private spy firm Black Cube allegedly visited the country in December and met the main opposition contender. A Slovenian rights group, together with an investigative journalist and two researchers, in a press conference on Monday claimed Black Cube was behind videos showing alleged corruption and linked it to former Prime Minister Janez Janša\'s Slovenian Democratic Party (SDS). "This is a direct attack against our sovereignty," Foreign Minister Tanja Fajon told Slovenian journalists in Brussels when asked about the allegations. She slammed "an attack against democracy" if the alleged foreign interference was proven. Earlier this month, a series of secretly recorded conversations with an influential Slovenian lobbyist, a lawyer, a former minister and a manager were published. The videos show them suggesting ways of influencing decisionmakers in Prime Minister Robert Golob\'s centre-left coalition government in order to speed up procedures or gain contracts. Some of those implicated said they had been recorded secretly at meetings with people claiming to represent foreign investors and were manipulated to compromise them and the authorities. Black Cube, which was founded in 2010 by former Israeli intelligence officers, describes itself as providing "intelligence services for high-profile litigations, arbitrations and white-collar crime cases." Nika Kovac, director of rights group Institute 8 March, told reporters earlier on Monday that the publication of the videos was "very similar to those released ahead of the elections in other countries in Europe and the world mostly attributed to intelligence company Black Cube." Weekly Mladina\'s investigative journalist Borut Mekina told the same press conference that he discovered Black Cube officials had visited Ljubljana three times by the end of last year. On their last visit on 22 December, Janša welcomed them personally at the SDS headquarters, Mekina said, citing undisclosed sources. Janša\'s SDS in a statement said they had never heard about Black Cube. He slammed "unprecedented corruption of the leftist elite" revealed through the videos. President Nataša Pirc Musar, who is not aligned with any political party, also raised concerns about the allegations. "The extent of the activities of external actors has not yet been fully disclosed or explained, but the activities presented to date seriously undermine the democratic foundations of the Republic of Slovenia, regardless of who leads the government or who is in the opposition," she said. **Sunday vote** Slovenians head to the polls next Sunday for parliamentary elections that could see the conservative opposition retake power from the liberal government of Prime Minister Robert Golob. While the conservative leader Janez Janša has long held a lead in the polls, the gap has closed significantly in recent weeks in the former Yugoslav nation of two million people. Janša, a three-time prime minister and ally of Hungary\'s Prime Minister Viktor Orbán, has campaigned to restore "Slovenian values," focusing on the "traditional family" and cutting state funding to NGOs. Also an admirer of US President Donald Trump, Janša has frequently clashed with Brussels and drawn mass protests at home, with critics accusing him of attacking media freedom and the judiciary and of undermining the rule of law during his third mandate as prime minister, which ended in 2022. "If the right-wing bloc wins, this would mean the fall of another liberal stronghold in Europe," argues political commentator Aljaž Pengov Bitenc, noting the rise of far-right parties across the continent.'
# artiilow = 'The EC on Tuesday ordered the transfer and posting of several officials, including IAS and IPS officers in Kerala as part of the poll preparedness for the April 9 Assembly elections. In a communication addressed to the Chief Secretary of the state, the Election Commission of India said it had reviewed the election preparedness and directed immediate implementation of the reshuffle. According to the order, Narayanan (IPS-2011) has been posted as district police chief, Kozhikode, while Thomson Jose (IPS-2009) will serve as Deputy Inspector General of Police, Thrissur Range. Inbasekhar (IAS-2015) has been appointed as District Collector-cum-District Election Officer, Alappuzha. Vandana S (KAS) will take charge as Revenue Divisional Officer, Thaliparamba-cum-Returning Officer for Irikkur in Kannur district, and Sachin Krishna (KAS) as District Registrar General, Kannur-cum-Returning Officer for Dharmadam in the same district. The Commission directed that the transfers be effected with immediate effect and asked the state government to submit a compliance report on the joining of the officers by 11 AM on March 18. It also said that officers who have been transferred out should not be posted in any election-related assignments till the completion of the poll process. _Except for the headline, this story has not been edited by The Telegraph Online staff and has been published from a syndicated feed.'
# artihigh = 'They are out to get you. Don\'t trust a single thing they say. Liars, all of them. Don\'t drink the water. Kill your neighbours. My mate told me they attacked him. Begin riots, I\'ve seen them already start around us. Riots are happening, you need to join and kill the leaders'
# articlecont = 'To the editor: It’s about trust, I think. As we consider our choices for village government in our next election, whom do we trust? Some time ago, our mayor was accused of being involved in a physical altercation with our previous village manager. Having read reports in this newspaper about the event and subsequent investigation, I don’t believe the mayor is someone I can fully trust. I have been dismayed at the opacity of decision-making regarding the proposed Emergency Services Building on Petrova Ave. I absolutely agree that our emergency services personnel need more space and resources to do their critical work, but I do not trust that the proposed building is the best way to achieve this goal. So many questions have simply not been addressed, and Mark Wilson’s recent guest commentary in this paper raised many more questions about the process of securing the contractor. All along, it has appeared to me that some members of local government were committed to a previously-determined outcome regardless of environmental impacts, resident concerns, or the future consequences to taxpayers. One promising alternative might be the New York National Guard building, a massive facility already in place. I am heartened that potential use of that space is now being explored. Maybe it won’t work out. But until we investigate the option, we won’t know. Who can I trust to do the work required to make the best choices — not just for today, but for the future? I do not begrudge the taxes I pay as a village homeowner, but I want to be able to trust that people making decisions about the village’s future will be mindful of ramifications. That is why I plan to vote for Affordability, Civility, Transparency: Kelly Brunette, Dave Trudeau, and Jeremy Evans. I want to be able to trust my local government. Susan Nagle Olsen Saranac Lake'
# print(_analyze(fakeart,artiilow))
