import React, { useState, useEffect } from "react";
import { Bookmark } from "lucide-react";
import { useNavigate } from "react-router";
import axios from "axios";
import ScoreBadge from "./ScoreBadge";
import ScoreBreakdown from "./ScoreBreakdown";

const ENTITY_TYPE_CLASS = {
  PERSON: "entity--person",
  ORG:    "entity--org",
  GPE:    "entity--gpe",
  DATE:   "entity--date",
};
const API_BASE = "http://localhost:5000";

/**
 * ArticleDetail is a component that displays either the article headline and content, with the option to
 * highlight sentences that contain emotion, sentiment and source entities (default), or the article's score
 * breakdown. 
 * 
 * @param {Object}   article              - Article data from the API
 * @param {boolean}  initialBookmarked    - Whether the article is already bookmarked
 * @param {Function} onBookmarkChange     - Callback fired when bookmark state changes
 */
const ArticleDetail = ({ article, initialBookmarked = false, onBookmarkChange }) => {
  const [bookmarked, setBookmarked] = useState(initialBookmarked);
  const [showBreakdown, setShowBreakdown] = React.useState(false);
  const [showHighlights, setShowHighlights] = React.useState(false);

  // fetch bookmark status from API on mount
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) return;
    axios.get(`${API_BASE}/user/bookmarks`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then((res) => {
      const ids = new Set(res.data.map((b) => b.id));
      setBookmarked(ids.has(article.id));
    }).catch(() => {});
  }, [article?.id]);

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

  // const entitiesData = article?.score?.evidence?.entities || {};
  // const entityList = Object.entries(entitiesData).flatMap(([type, arr]) =>
  //   Array.isArray(arr)
  //     ? arr.map((text) => ({
  //         text,
  //         typeClass: ENTITY_TYPE_CLASS[type] || "entity--other",
  //       }))
  //     : []
  // );
  // const entitiesData = article?.score?.evidence?.entities || [];
  // const entityList = entitiesData.map((text) => ({
  //   text,
  //   typeClass: "entity--other",
  // }));
  const entitiesData = article?.score?.evidence?.entities || {};
  const entityList = Object.entries(entitiesData).map(([text, sentences]) => ({
    text,
    typeClass: "entity--other",
    sentenceSet: new Set(
      (Array.isArray(sentences) ? sentences : Object.keys(sentences))
        .map((s) => s.trim().toLowerCase())
    ),
  }));

  const getSentenceClass = (sentence) => {
    if (!showHighlights) return "article-detail__sentence";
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

  // const splitByEntities = (sentence) => {
  //   if (!entityList.length) return [sentence];

  //   const sorted = [...entityList].sort((a, b) => b.text.length - a.text.length);
  //   const pattern = sorted
  //     .map((e) => e.text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
  //     .join("|");
  //   const regex = new RegExp(`(${pattern})`, "gi");
  //   const parts = sentence.split(regex);

  //   return parts.map((part) => {
  //     const match = sorted.find(
  //       (e) => e.text.toLowerCase() === part.toLowerCase()
  //     );
  //     return match ? { text: part, typeClass: match.typeClass } : part;
  //   });
  // };
  const splitByEntities = (sentence) => {
    if (!entityList.length) return [sentence];

    const sentenceKey = sentence.trim().toLowerCase();
    const relevantEntities = entityList.filter((e) => e.sentenceSet.has(sentenceKey));
    if (!relevantEntities.length) return [sentence];

    const sorted = [...relevantEntities].sort((a, b) => b.text.length - a.text.length);
    const pattern = sorted
      .map((e) => e.text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
      .join("|");
    const regex = new RegExp(`(${pattern})`, "gi");
    const parts = sentence.split(regex);

    return parts.map((part) => {
      const match = sorted.find((e) => e.text.toLowerCase() === part.toLowerCase());
      return match ? { text: part, typeClass: match.typeClass } : part;
    });
  };

  const handleBookmark = async (e) => {
    e.stopPropagation();
    const token = localStorage.getItem("token");
    const next = !bookmarked;
    try {
      await axios.put(`${API_BASE}/articles/${article.id}/bookmark`, null, {
        params: { on: next },
        headers: { Authorization: `Bearer ${token}` },
      });
      setBookmarked(next);
      onBookmarkChange?.(article.id, next);
    } catch (err) {
      console.error("Bookmark failed", err);
    }
  };

  // const renderContentWithHighlights = () => {
  //   if (!article?.content) return <em>No content available.</em>;
  //   const plainText = article.content;

  //   const parts = plainText.split(/([.!?]+\s+)/);
  //   const sentences = [];
  //   for (let i = 0; i < parts.length; i += 2) {
  //     if (parts[i]) sentences.push(parts[i] + (parts[i + 1] || ''));
  //   }

  //   return (sentences.length ? sentences : [plainText]).map((sentence, sIdx) => (
  //     <span key={`s-${sIdx}`} className={getSentenceClass(sentence)}>
  //       {splitByEntities(sentence).map((part, pIdx) =>
  //         typeof part === "string" ? (
  //           part
  //         ) : (
  //           <span key={`e-${sIdx}-${pIdx}`} className={showHighlights ? `article-detail__sentence--entity ${part.typeClass}` : undefined}>
  //             {part.text}
  //           </span>
  //         )
  //       )}
  //     </span>
  //   ));
  // };
  const renderContentWithHighlights = () => {
    const sentences = article?.score?.sentences_splitted;

    if (!sentences || !sentences.length) {
      return <em>No content available.</em>;
    }

    return sentences.map((sentence, sIdx) => (
      <span key={`s-${sIdx}`} className={getSentenceClass(sentence)}>
        {splitByEntities(sentence).map((part, pIdx) =>
          typeof part === "string" ? (
            part
          ) : (
            <span
              key={`e-${sIdx}-${pIdx}`}
              className={
                showHighlights
                  ? `article-detail__sentence--entity ${part.typeClass}`
                  : undefined
              }
            >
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
              <div className="article-detail__link-row">
                <a className="article-detail__link" href={article.url} target="_blank" rel="noreferrer">
                  Continue to article
                </a>
                {article.date && (
                  <span className="article-detail__date">
                    {new Date(article.date).toLocaleString()}
                  </span>
                )}
              </div>
            {showHighlights && (
              <div className="article-detail__meta_tags">
                <div className="article-detail__tag-row">
                  <p className="article-detail__sentence--positive">Overtly Positive</p>
                  <span className="article-detail__tag-note"> - (Top 2)</span>
                </div>
                <div className="article-detail__tag-row">
                  <p className="article-detail__sentence--negative">Overtly Negative</p>
                  <span className="article-detail__tag-note"> - (Top 2)</span>
                </div>
                <div className="article-detail__tag-row">
                  <p className="article-detail__sentence--emotion">Emotionally Charged</p>
                  <span className="article-detail__tag-note"> - (Top 2 per emotion)</span>
                </div>
                <div className="article-detail__tag-row">
                  <p className="article-detail__sentence--entity">Explicit Sources</p>
                  <span className="article-detail__tag-note"> - (All)</span>
                </div>
              </div>
            )}
          </div>
          <div className="article-detail__score">
            <ScoreBadge score={article.score.score} size="lg" />
            <button
              className={`bookmark-btn${bookmarked ? " bookmark-btn--active" : ""}`}
              onClick={handleBookmark}
              title={bookmarked ? "Remove bookmark" : "Save article"}
            >
              <Bookmark size={16} fill={bookmarked ? "currentColor" : "none"} />
            </button>
            <button
              className={`breakdown-toggle-btn ${showHighlights ? "breakdown-toggle-btn--active" : ""}`}
              onClick={() => setShowHighlights((v) => !v)}
            >
              {showHighlights ? "Hide Justification" : "Show Justification"}
            </button>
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

