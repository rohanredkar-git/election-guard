import React, { useEffect, useState } from "react";
import { Bookmark } from "lucide-react";
import { useNavigate } from "react-router";
import axios from "axios";
import ScoreBadge from "./ScoreBadge";

const API_BASE = "http://localhost:5000";

const ArticleCard = ({ article, initialBookmarked, onBookmarkChange }) => {
  const navigate = useNavigate();
  const [bookmarked, setBookmarked] = useState(initialBookmarked);
  useEffect(() => {
    setBookmarked(initialBookmarked);
  }, [initialBookmarked]);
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

  return (
    <article className="article-card" onClick={() => navigate(`/articles/${article.id}`)}>
      <div className="article-card__content">
        <h2 className="article-card__headline">{article.title}</h2>
        <p className="article-card__preview">{`${article?.content?.slice(0, 200)}..`}</p>
        <h2 className="article-card__provider">{article.nProvider}</h2>
      </div>
      <div className="article-card__score">
        <ScoreBadge score={article.score.score} />
        <button
          className={`bookmark-btn${bookmarked ? " bookmark-btn--active" : ""}`}
          onClick={handleBookmark}
          title={bookmarked ? "Remove bookmark" : "Save article"}
        >
          <Bookmark size={16} fill={bookmarked ? "currentColor" : "none"} />
        </button>
      </div>
    </article>
  );
};

export default ArticleCard;
