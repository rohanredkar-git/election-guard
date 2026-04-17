import React, { useState, useEffect, useMemo } from "react";
import { Bookmark } from "lucide-react";
import axios from "axios";
import ScoreBadge from "./ScoreBadge";
import ScoreBreakdown from "./ScoreBreakdown";

const API_BASE = "http://localhost:5000";

// Strips markdown syntax and returns plain text.
// const stripMarkdown = (text) => {
//   return text

//     // Remove setext-style heading underlines (===== or -----)
//     .replace(/^[=\-]{2,}\s*$/gm, "")
//     // Remove ATX heading hashes, keep the heading text
//     .replace(/^#{1,6}\s+/gm, "")
//     // Remove horizontal rules
//     .replace(/^[-*_]{3,}\s*$/gm, "")
//     // Remove blockquote markers
//     .replace(/^\s*>\s?/gm, "")
//     // Remove unordered list markers
//     .replace(/^\s*[-*+]\s+/gm, "")
//     // Remove ordered list markers
//     .replace(/^\s*\d+\.\s+/gm, "")
//     // Remove images, keep alt text
//     .replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1")
//     // Remove links, keep link text
//     .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
//     // Remove bold+italic (*** or ___)
//     .replace(/\*{3}([^*]+)\*{3}/g, "$1")
//     .replace(/_{3}([^_]+)_{3}/g, "$1")
//     // Remove bold (** or __)
//     .replace(/\*{2}([^*]+)\*{2}/g, "$1")
//     .replace(/_{2}([^_]+)_{2}/g, "$1")
//     // Remove italic (* or _)
//     .replace(/\*([^*]+)\*/g, "$1")
//     .replace(/_([^_]+)_/g, "$1")
//     // Remove inline code backticks, keep content
//     .replace(/`([^`]+)`/g, "$1")
//     // Remove fenced code block markers, keep code content
//     .replace(/^```[^\n]*\n([\s\S]*?)```/gm, "$1")
//     // Remove strikethrough
//     .replace(/~~([^~]+)~~/g, "$1")
//     // Collapse 3+ newlines into 2
//     .replace(/\n{3,}/g, "\n\n")
//     .trim();
// };

const ArticleDetail = ({ article, initialBookmarked = false, onBookmarkChange }) => {
  const [bookmarked, setBookmarked] = useState(initialBookmarked);
  const [showBreakdown, setShowBreakdown] = React.useState(false);
  const [showHighlights, setShowHighlights] = React.useState(false);

  // Fetch bookmark status from API on mount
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

  // --- Sentence highlight sets (memoised to avoid recomputation on re-render) ---

  const highRiskData = article?.score?.linguistic?.high_risk_sentiment_sentences || {};

  const highRiskPositive = useMemo(() => new Set(
    Array.isArray(highRiskData.Positive)
      ? highRiskData.Positive.map((s) => s.trim().toLowerCase())
      : []
  ), [highRiskData.Positive]);

  const highRiskNegative = useMemo(() => new Set(
    Array.isArray(highRiskData.Negative)
      ? highRiskData.Negative.map((s) => s.trim().toLowerCase())
      : []
  ), [highRiskData.Negative]);

  const emotionSentenceSet = useMemo(() => new Set(
    Object.values(article?.score?.evidence?.emotions || {}).flatMap((value) => {
      if (!Array.isArray(value)) return [];
      const pairs = value[1];
      if (!Array.isArray(pairs)) return [];
      return pairs
        .filter((pair) => Array.isArray(pair) && pair[0])
        .map((pair) => pair[0].trim().toLowerCase());
    })
  ), [article?.score?.evidence?.emotions]);

  // --- Entity list (memoised) ---

  const entityList = useMemo(() => {
    const entitiesData = article?.score?.evidence?.entities || {};
    return Object.entries(entitiesData).map(([text, sentences]) => ({
      text,
      typeClass: "entity--other",
      sentenceSet: new Set(
        (Array.isArray(sentences) ? sentences : Object.keys(sentences))
          .map((s) => s.trim().toLowerCase())
      ),
    }));
  }, [article?.score?.evidence?.entities]);

  // --- Helpers ---

  // Return CSS class string for a sentence based on its sentiment/emotion flag.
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

  /**
   * Splits a sentence into an array of plain strings and entity objects.
   * Only entities whose associated sentence set contains this sentence is processed.
   * This prevents false matches in unrelated sentences
   * 
   * @param {string} sentence 
   * @returns {Array<string|{text: string, typeClass: string}>}
   */
  const splitByEntities = (sentence) => {
    if (!entityList.length) return [sentence];

    const sentenceKey = sentence.trim().toLowerCase();
    const relevantEntities = entityList.filter((e) => e.sentenceSet.has(sentenceKey));
    if (!relevantEntities.length) return [sentence];

    // Sort by longest first so that overlapping entity names favour the longer match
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

  // Toggle bookmark state and syncs with backend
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

  // Renders article content with sentence highlighting and entity underlining
  const renderContentWithHighlights = () => {
    if (!article?.content) return <em>No content available.</em>;
    const plainText = article.content;

    const parts = plainText.split(/([.!?]+\s+)/);
    const sentences = [];
    for (let i = 0; i < parts.length; i += 2) {
      if (parts[i]) sentences.push(parts[i] + (parts[i + 1] || ''));
    }

    return (sentences.length ? sentences : [plainText]).map((sentence, sIdx) => (
      <span key={`s-${sIdx}`} className={getSentenceClass(sentence)}>
        {splitByEntities(sentence).map((part, pIdx) =>
          typeof part === "string" ? (
            part
          ) : (
            <span key={`e-${sIdx}-${pIdx}`} className={showHighlights ? `article-detail__sentence--entity ${part.typeClass}` : undefined}>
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

            {/* Highlights legend - shown when "Show Justification" button is clicked */}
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