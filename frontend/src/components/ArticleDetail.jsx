import React from "react";
import ScoreBadge from "./ScoreBadge";
import ScoreBreakdown from "./ScoreBreakdown";

const ENTITY_TYPE_CLASS = {
  PERSON: "entity--person",
  ORG:    "entity--org",
  GPE:    "entity--gpe",
  DATE:   "entity--date",
};

const ArticleDetail = ({ article }) => {
  const [showBreakdown, setShowBreakdown] = React.useState(false);

  const highRiskData = article?.score?.linguistic?.high_risk_sentiment_sentences || {};
  const highRiskPositive = new Set(
    Array.isArray(highRiskData.Positive)
      ? highRiskData.Positive.map((s) => s.trim().toLowerCase())
      : []
  );
  const highRiskNegative = new Set(
    Array.isArray(highRiskData.Negative)
      ? highRiskData.Negative.map((s) => s.trim().toLowerCase())
      : []
  );

  const emotionsData = article?.score?.evidence?.emotions || {};
  const emotionSentenceSet = new Set(
    Object.values(emotionsData).flatMap((value) => {
      if (!Array.isArray(value)) return [];
      const pairs = value[1];
      if (!Array.isArray(pairs)) return [];
      return pairs
        .filter((pair) => Array.isArray(pair) && pair[0])
        .map((pair) => pair[0].trim().toLowerCase());
    })
  );

  // Build a flat list of { text, typeClass } for all entities across all types
  const entitiesData = article?.score?.evidence?.entities || {};
  const entityList = Object.entries(entitiesData).flatMap(([type, arr]) =>
    Array.isArray(arr)
      ? arr.map((text) => ({
          text,
          typeClass: ENTITY_TYPE_CLASS[type] || "entity--other",
        }))
      : []
  );

  const getSentenceClass = (sentence) => {
    const key = sentence.trim().toLowerCase();
    const classes = ["article-detail__sentence"];
    if (highRiskPositive.has(key)) {
      classes.push("article-detail__sentence--positive");
    } else if (highRiskNegative.has(key)) {
      classes.push("article-detail__sentence--negative");
    } else if (emotionSentenceSet.has(key)) {
      classes.push("article-detail__sentence--emotion");
    }
    return classes.join(" ");
  };

  // Splits a sentence string around entity matches, returning an array of
  // plain strings and { text, typeClass } objects.
  const splitByEntities = (sentence) => {
    if (!entityList.length) return [sentence];

    // Sort longest first so overlapping matches favour the longer entity
    const sorted = [...entityList].sort((a, b) => b.text.length - a.text.length);

    // Build a single regex that matches any entity (case-insensitive)
    const pattern = sorted
      .map((e) => e.text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
      .join("|");
    const regex = new RegExp(`(${pattern})`, "gi");

    const parts = sentence.split(regex);

    return parts.map((part) => {
      const match = sorted.find(
        (e) => e.text.toLowerCase() === part.toLowerCase()
      );
      return match ? { text: part, typeClass: match.typeClass } : part;
    });
  };

  const renderContentWithHighlights = () => {
    if (!article?.content) return <em>No content available.</em>;

    const sentenceRegex = /[^.!?]+[.!?]+|[^.!?]+$/g;
    const sentences = article.content.match(sentenceRegex) || [article.content];

    return sentences.map((sentence, sIdx) => (
      <span key={`s-${sIdx}`} className={getSentenceClass(sentence)}>
        {splitByEntities(sentence).map((part, pIdx) =>
          typeof part === "string" ? (
            part
          ) : (
            <span key={`e-${sIdx}-${pIdx}`} className={`article-detail__sentence--entity ${part.typeClass}`}>
              {part.text}
            </span>
          )
        )}
      </span>
    ));
  };

  return (
    <div className="article-detail">
      <article className="article-detail__card">
        <div className="article-detail__header">
          <div className="article-detail__meta">
            <h1 className="article-detail__headline">{article.title}</h1>
            <a className="article-detail__link" href={article.url} target="_blank" rel="noreferrer">
              Continue to article
            </a>
          </div>
          <div className="article-detail__score">
            <ScoreBadge score={article.score.score} size="lg" />
            <button
              className={`breakdown-toggle-btn ${showBreakdown ? "breakdown-toggle-btn--active" : ""}`}
              onClick={() => setShowBreakdown((v) => !v)}
            >
              {showBreakdown ? "Show Article" : "Show Breakdown"}
            </button>
          </div>
        </div>

        {showBreakdown ? (
          <ScoreBreakdown outputs={article.score} />
        ) : (
          <p className="article-detail__body">{renderContentWithHighlights()}</p>
        )}
      </article>
    </div>
  );
};

export default ArticleDetail;