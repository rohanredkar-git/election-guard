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

warnings.filterwarnings("ignore")

# logging.info("Loading NLP models...")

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

# logging.info("NLP models loaded.")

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
_MIN_QUOTE_WORDS = 4  # Can be tuned to different quote lengths


def topic_vulnerability_score(scores_by_phrase: dict) -> float:
    """
    Convert zero-shot topic classification scores into a 0-100 vulnerability score.

    Computes a weighted average of risky label scores, then dampens it by the
    average of safe label scores. The continuous dampening replaces the old binary
    heuristic (+10 if risky > safe), preventing cliff-edge scoring.

    Formula:
        weighted_risky = Σ(score_i × weight_i) / Σ(weight_i)
        safe_avg       = mean(safe label scores)
        raw            = weighted_risky - (0.5 × safe_avg)
        score          = clamp(0, 100, raw × 150)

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

    # With 3 labels (2 risky, 1 safe) and softmax, weighted_risky naturally ranges
    # from ~0.05 (clearly factual) to ~0.50 (clearly risky). Multiply by 200 to map
    # this to [0, 100] without aggressive baseline subtraction that causes cliff edges.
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
    # Only intensity above the neutral baseline (60) contributes to the score.
    # Scale: all sentences at max intensity (100) → sent_score 100.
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
    # if sent_score > 60:
    #     total_vulnerability += 5
    # if emo_score > 60:
    #     total_vulnerability += 5
    # if attr_score > 60:
    #     total_vulnerability += 5
    # if topic_score > 60:
    #     total_vulnerability += 5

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


# @shared_task(queue="nlp")
# def run_nlp(article_id):
#     """
#     Celery task: run NLP analysis on an article and persist the result.

#     Fetches the article by ID, calls _analyze(), writes a ModelOutput row,
#     and updates the article status to "processed".

#     Args:
#         article_id: Primary key of the Article to process.
#     """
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
article_low = 'The UK is monitoring the EU\'s carbon border tax regime as the government assesses potential carbon leakage risks in the coming years, Chancellor of the Exchequer Rachel Reeves told lawmakers in a letter made public Wednesday. Treasury officials are closely tracking proposed changes to the EU\'s carbon border adjustment mechanism, including plans to extend the levy to selected steel- and aluminum-intensive downstream products, Reeves said in a letter dated March 31 to Parliament\'s Treasury Committee. “The government will take this into account when considering the potential carbon leakage risk faced by the UK over the coming years,” the ...'
long_article_low = 'The federal government is “very seriously” considering introducing a social media ban for kids, Culture Minister Marc Miller said Wednesday, days after party members voted in favour of a such a ban at the Liberal party convention. “I respect and acknowledge the work that’s been done and the concern where that policy proposal came from,” Miller told reporters on Parliament Hill. “The grassroots have spoken. We do have to study that.” In Montreal on Saturday, party members passed a non-binding resolution calling on the government to set 16 as the minimum age for access to social media accounts. A ban could be an important tool but it’s not a solution to the bigger problem of online harms, Miller said. “I do think it could be an important layer, but it has to be seen as that and not as the answer to everything. Online harms don’t end as soon as you turn 15 or 16 or 17,” he said. Public Safety Minister Gary Anandasangaree said the government will take the will of the convention into consideration. “Our policies are informed by a range of different stakeholders, including what people at conventions say, and this was a convention with over 4,500 people, a very loud voice and a very significant voice, but we’ve also heard from Canadians from coast to coast to coast,” Anandasangaree told reporters. Justice Minister Sean Fraser said the government is considering a number of different options. He added the government takes note of party’s decisions, but isn’t bound by them. “We would give it the consideration that it deserves, but we want to make sure that we have the full benefit of the deep policy advice from people whose full-time job it is to understand the consequences,” he said. “Resolutions that are adopted by the party obviously have a broad base of political support, but they aren’t necessarily benefiting from the same level of advice and consideration.” Last December, Australia became the first country to pass a law enforcing age limits on social media accounts. The federal government plans to introduce an online harms bill and is consulting with an expert advisory group on what the legislation should look like. Miller, who is taking the lead on the file, declined to give a timeline for introducing the bill. Miller said the government is leaving it to the expert group to weigh in on whether the legislation should also cover access to AI chatbots. “The more these things become prevalent and people have access to them and they are in fact causing harm, then you feel the people that are supporting these platforms or the owners of these chatbots have a responsibility,” he said. On Saturday, the Liberals also adopted a similar non-binding resolution to set age restrictions for AI chatbots. This report by The Canadian Press was first published April 15, 2026.'
long_article_two = 'COLUMBIA, S.C. (WIS) - The South Carolina Law Enforcement Division confirmed Thursday that it was investigating State Rep. Gilda Cobb Hunter, D-Orangeburg, over allegations that she was using state funding to personally benefit herself. Attorney General candidate, State Sen. Stephen Goldfinch, R-Georgetown, raised concerns Tuesday during a Senate Finance Committee meeting about a $350,000 provision in the 2026-2027 budget for the Community Advocacy Program, a nonprofit for which Cobb-Hunter is the executive director. A proviso is a one-year provision in the budget that allows lawmakers to direct how some tax money is spent. Provisos typically last only one year or must be renewed year-to-year. In the budget, the allocation is to be “appropriated for the Community Advocacy Program in the first Judicial Circuit,” where one of the other attorney general candidates, David Pascoe, is the solicitor. CASA’s mission is to provide services to those affected by sexual violence, teen pregnancy and domestic violence in Orangeburg, Bamberg and Calhoun counties. The nonprofit has received a proviso allocation since 2002. The allocation began at $175,000 per year, then increased to $350,000 over time. The money is budgeted through the Department of Juvenile Justice (DJJ). Cobb-Hunter has served as executive director of CASA since 1985. She earns a salary of $134,000 a year for the role, according to public records, and reported $130,000 earned on her most recent statement of economic interest form (SEI). Per House records, Cobb-Hunter recused herself from voting on DJJ’s 2026-27 budget due to a potential conflict of interest. Goldfinch said in Tuesday’s Senate Finance Committee that even though Cobb-Hunter recused herself from the vote on DJJ’s budget and disclosed her role and salary on her SEI, it’s still a “really bad look.” The committee slightly changed the proviso during the meeting by allocating the $350,000 to programs across all 16 judicial circuits instead of just the first. Chairman of the Senate Finance Committee, Sen. Harvey Peeler, R-Cherokee, later sent a letter to the South Carolina Law Enforcement Division, requesting an investigation into Cobb-Hunter. Peeler said in his letter that “concerns were raised” during the finance committee meeting about Cobb-Hunter’s potentially benefiting from state funding and if she did not comply with state ethics laws. “During the Committee’s deliberations on the appropriations legislation, testimony and statements were presented alleging that a House member had secured or attempted to secure line-item appropriations directed specifically for the benefit of that member or an entity closely associated with that member,” he wrote in his letter. “These allegations raise serious questions regarding potential conflicts of interest, compliance with state ethics laws, and the integrity of the legislative appropriations process.” Cobb-Hunter issued a statement Thursday responding to Goldfinch’s allegations and the subsequent SLED investigation. “This is performative politics at its worst. I have nothing to hide, and I am looking forward to the SLED investigation. I hope that Senator Goldfinch and other members of the Senate and the House can withstand this same level of scrutiny,” she said. SLED has confirmed that its investigation remains active and ongoing.'


print(_analyze(articleetitle,long_article_two))
