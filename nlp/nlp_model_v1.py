import spacy
from transformers import pipeline
import warnings
import re
import json
import os

warnings.filterwarnings("ignore")

print("Initializing Integrated 4-Dimensional Analysis Engine (Batch Mode)")

# Load Models 
sentiment_mod = pipeline("sentiment-analysis", model="ProsusAI/finbert")
topic_mod = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
nlp = spacy.load("en_core_web_sm")
emotion_analyzer = pipeline("text-classification", model="SamLowe/roberta-base-go_emotions", top_k=None)

# Data Cleaning & Analysis Logic 
def analyze_linguistic_markers(text):
    markers = {
        "Sensationalist": ["embarrassing", "disturbing", "shocking", "unbelievable", "despicable", "infantile", "demonic"],
        "Bias/Hostile": ["enemies", "haters", "dishonest", "fake", "angry", "poisonous"],
        "Exaggeration": ["just", "every", "never", "always", "huge", "worst"]
    }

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
        "vulnerability_words": dedup_terms
    }

def clean_news_text(text):
    noise_patterns = [
        r"Personalise the news.*let us know",
        r"Find any issues using dark mode\?.*know",
        r"Sign up to get the latest.*ABC",
        r"This service may include material from.*reproduced",
        r"We acknowledge Aboriginal and Torres Strait Islander.*work",
        r"Topic:[A-Za-z\s&]+", 
        r"Analysis by [A-Za-z\s]+", 
        r"\(ABC News: [A-Za-z\s]+\)",
        r"\(Reuters: [A-Za-z\s]+\)",
        r"\(AAP: [A-Za-z\s]+\)"
    ]
    clean_text = text
    for pattern in noise_patterns:
        clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
    return clean_text

def get_full_analysis(title, content):
    clean_content = clean_news_text(content)
    model_input = clean_content[:512] 
    detected_features = []
    
    #  Emotional Evidence (EIN Concept)
    sent_res = sentiment_mod(model_input)[0]
    emotions = emotion_analyzer(model_input)[0]
    top_3_emotions = sorted(emotions, key=lambda x: x['score'], reverse=True)[:3]
    emo_evidence = {e['label']: f"{round(e['score']*100)}%" for e in top_3_emotions}
    
    emo_dict = {e['label']: e['score'] for e in emotions}
    sent_score = 15
    if emo_dict.get('surprise', 0) > 0.3:
        sent_score = 100
        detected_features.append("EIN Signal: Clickbait pattern (High Surprise)")
    elif emo_dict.get('fear', 0) > 0.2:
        sent_score = 90
        detected_features.append("EIN Signal: Propaganda pattern (High Fear)")
    elif emo_dict.get('disgust', 0) > 0.3:
        sent_score = 70
        detected_features.append("EIN Signal: Satire pattern (High Disgust)")
    elif sent_res['label'] == 'negative':
        sent_score = sent_res['score'] * 80
        detected_features.append(f"Negative tone: {round(sent_res['score']*100)}%")
    # Source Integrity Evidence (Entities)
    doc = nlp(clean_content[:1000])
    entity_evidence = {"PERSON": [], "ORG": [], "GPE": [], "DATE": []}
    blacklist = ["content", "reuters", "media", "abc news", "aap"]
    for ent in doc.ents:
        if ent.label_ in entity_evidence and ent.text.lower() not in blacklist and len(ent.text) > 2:
            entity_evidence[ent.label_].append(ent.text)
    for k in entity_evidence: entity_evidence[k] = list(set(entity_evidence[k]))
    all_ents = [item for sublist in entity_evidence.values() for item in sublist]
    word_count = len(clean_content.split())
    density = (len(set(all_ents)) / word_count) * 100 if word_count > 0 else 0
    attr_score = max(0, 100 - (density * 15))

    # Topic Intent Evidence
    candidate_labels = ["legitimate reporting", "conspiracy theory", "political satire", "unverified rumor"]
    topic_res = topic_mod(model_input, candidate_labels)
    topic_evidence = {l: f"{round(s*100)}%" for l, s in zip(topic_res['labels'], topic_res['scores'])}
    top_label = topic_res['labels'][0]
    topic_score = topic_res['scores'][0] * 100 if top_label in ["conspiracy theory", "unverified rumor"] else 20

    # Linguistic Style Evidence 
    linguistic_result = analyze_linguistic_markers(clean_content)
    high_risk_sentences = linguistic_result["sentence_results"]
    vulnerability_words = linguistic_result["vulnerability_words"]
    print(high_risk_sentences)
    num_problems = len(vulnerability_words)
    style_score = min(100, num_problems * 15)

    if "?" in title or ";" in title:
        style_score += 20
        if style_score > 100:
            style_score = 100

    # Final Weighting
    total_vulnerability = (sent_score * 0.35) + (attr_score * 0.35) + (topic_score * 0.20) + (style_score * 0.10)
    
    return {
        "score": f"{round(total_vulnerability, 2)}%",
        "risk": "High" if total_vulnerability > 70 else "Medium" if total_vulnerability > 40 else "Low",
        "breakdown": {
            "emotional": round(sent_score, 2),
            "integrity": round(attr_score, 2),
            "intent": round(topic_score, 2),
            "style": round(style_score, 2)
        },
        "evidence": {
        "emotions": emo_evidence,
        "topics": topic_evidence,
        "entities": entity_evidence,
        "linguistic": {
            "high_risk_sentences": high_risk_sentences,
            "vulnerability_words": vulnerability_words
            }
        },
        "signals": list(set(detected_features)),
        "cleaned_preview": clean_content[:150] + "..."
    }