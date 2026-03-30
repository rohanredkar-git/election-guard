import React from "react";
import ScoreBadge from "./ScoreBadge";
import ScoreBreakdown from "./ScoreBreakdown";

const ArticleDetail = ({ article }) => {
  const [showBreakdown, setShowBreakdown] = React.useState(false);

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
          <p className="article-detail__body">{article.content}</p>
        )}
      </article>
    </div>
  );
};

export default ArticleDetail;