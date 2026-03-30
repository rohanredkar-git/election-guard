import json
import os
from merged_model import get_merged_analysis

input_file = 'politics_23_dataset.json'
output_file = 'audit_report_detailed.json'

if os.path.exists(input_file):
    with open(input_file, 'r', encoding='utf-8') as f:
        articles = json.load(f)

    print(f"\n[Batch Mode] Found {len(articles)} articles. Starting Analysis...\n")
    batch_results = []

    for idx, article in enumerate(articles, 1):
        title = article.get('title', 'No Title')
        content = article.get('content', '')
        result = get_merged_analysis(title, content)
        batch_results.append(result)

        model_a = result.get("model_a_output", {})
        model_a_evidence = model_a.get("evidence", {})

        print("-" * 60)
        print(f"ARTICLE {idx}/{len(articles)}: {title[:60]}...")
        print(f"URL: {article.get('url', '')[:60]}")
        print(f"FINAL VULNERABILITY SCORE: {result['score']} | RISK: {result['risk']}")
        print("-" * 60)

        print(f"[CLEANED TEXT]: {model_a.get('cleaned_preview', '')}")

        print("\n[1] Emotional Model (EIN Path):")
        for emo, prob in model_a_evidence.get("emotions", {}).items():
            print(f" - {emo:<15}: {prob}")

        print("\n[2] Topic Model (Intent Check):")
        for t, p in model_a_evidence.get("topics", {}).items():
            print(f" - {t:<20}: {p}")

        print("\n[3] Entity Model (Source Density):")
        for etype, names in model_a_evidence.get("entities", {}).items():
            if names:
                print(f" - {etype:<10}: {', '.join(names)}")

        print("\n[4] High Risk Sentences and Vulnerability Words:")
        high_risk_sentences = result.get("high_risk_sentences", [])
        vulnerability_words = result.get("vulnerability_words", [])

        if high_risk_sentences:
            for index, item in enumerate(high_risk_sentences, 1):
                print(f" - Sentence {index}: {item['sentence']}")
                print(f"   Risk Score: {item['risk_score']}")
                print(f"   Risk Level: {item['risk_level']}")

                terms = item.get("problematic_terms", [])
                if terms:
                    print("   Vulnerability Words:")
                    for term in terms:
                        print(f"     * {term['term']} ({term['category']})")
                else:
                    print("   Vulnerability Words: None")
                print()
        else:
            print(" - No high risk sentences found.")

        if vulnerability_words:
            print("   All Vulnerability Words:")
            for item in vulnerability_words:
                print(f"     * {item['term']} ({item['category']})")

        if result['signals']:
            print("\n[5] Detected Signals:")
            for sig in result['signals']:
                print(f" * {sig}")

        print("\n" + "=" * 60 + "\n")

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(batch_results, f, ensure_ascii=False, indent=4)

    print(f"Audit Complete! Detailed report saved to {output_file}")
else:
    print(f"Error: {input_file} not found. Please run the scraper first.")