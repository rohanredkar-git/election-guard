from nlp_model_v1 import get_full_analysis
from new_analysis_nlp import run_model_b


def parse_score(score):
    if isinstance(score, str):
        return float(score.replace("%", "").strip())
    return float(score)


def score_to_risk(score):
    if score > 70:
        return "High"
    elif score > 40:
        return "Medium"
    return "Low"


def get_merged_analysis(title, content):
    result_a = get_full_analysis(title, content)   # transformer-based
    result_b = run_model_b(title, content)         # lexicon-based

    score_a = parse_score(result_a["score"])
    score_b = parse_score(result_b["score"])

    # 在项目里，建议先给 model 1更高权重
    # 因为 1有上下文理解，2 更像可解释性辅助模型
    final_score = round((0.7 * score_a) + (0.3 * score_b), 2)

    merged_signals = list(set(
        result_a.get("signals", []) + result_b.get("signals", [])
    ))

    return {
        "score": f"{final_score}%",
        "risk": score_to_risk(final_score),
        "breakdown": {
            "model_a_score": score_a,
            "model_b_score": score_b,
            "merged_score": final_score,
            "model_a_breakdown": result_a.get("breakdown", {}),
            "model_b_breakdown": result_b.get("breakdown", {})
        },
        "evidence": {
            "model_a": result_a.get("evidence", {}),
            "model_b": result_b.get("evidence", {})
        },
        "signals": merged_signals,
        "high_risk_sentences": result_b.get("evidence", {}).get("high_risk_sentences", []),
        "vulnerability_words": result_b.get("evidence", {}).get("vulnerability_words", []),
        "model_a_output": result_a,
        "model_b_output": result_b
    }
if __name__ == "__main__":
    samples = [
        (
            "Neutral report",
            "The electoral commission released official figures and confirmed the final turnout."
        ),
        (
            "Suspicious claim",
            "Shocking truth! They don't want you to know the election was rigged and exposed by insiders."
        )
    ]

    import json

    for title, content in samples:
        print("=" * 80)
        print("TITLE:", title)
        result = get_merged_analysis(title, content)
        print(json.dumps(result, indent=2))