import React, { useState } from "react";
import { Bookmark } from "lucide-react";
import { useNavigate } from "react-router";
import axios from "axios";
import ScoreBadge from "./ScoreBadge";

const API_BASE = "http://localhost:5000";

/**
 * ArticleCard is a Card component that displays the article headline, a * brief summary of the article along with its overall vulnerability 
 * score and bookmark toggle.
 * 
 * @param {Object}   article              - Article data from the API
 * @param {boolean}  initialBookmarked    - Whether the article is already bookmarked
 * @param {Function} onBookmarkChange     - Callback fired when bookmark state changes
 */

const ArticleCard = ({ article, initialBookmarked = false, onBookmarkChange }) => {
  const navigate = useNavigate();
  const [bookmarked, setBookmarked] = useState(initialBookmarked);
  const [bookmarkLoading, setBookmarkLoading] = useState(false); // prevent double-clicks

  const handleCardClick = () => navigate(`/articles/${article.id}`)

  const handleBookmark = async (e) => {
    e.stopPropagation(); // prevent default card navigation
    if (bookmarkLoading) return;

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
    } finally {
      setBookmarkLoading(false);
    }
  };

  const preview = article?.content?.slice(0, 200) ?? "";

  return (
    <article className="article-card" onClick={handleCardClick}>
      <div className="article-card__content">
        <h2 className="article-card__headline">{article.title}</h2>
        <p className="article-card__preview">{preview}..</p>
        <h2 className="article-card__provider">{article.nProvider}</h2>
      </div>

      <div className="article-card__score">
        <ScoreBadge score={article.score.score} />
        {article.date && (
          <span className="article-card__date">
            {new Date(article.date).toLocaleString()}
          </span>
        )}
        <button
          className={`bookmark-btn${bookmarked ? " bookmark-btn--active" : ""}`}
          onClick={handleBookmark}
          disabled={bookmarkLoading}
          aria-label={bookmarked ? "Remove bookmark" : "Save article"}
          title={bookmarked ? "Remove bookmark" : "Save article"}
        >
          <Bookmark size={16} fill={bookmarked ? "currentColor" : "none"} />
        </button>
      </div>
    </article>
  );
};

export default ArticleCard;
