import React from "react";
import ScoreBadge from "./ScoreBadge";

const ArticleCard = ({ article, onSelect }) => (
  <article className="article-card" onClick={() => onSelect(article)}>
    <div className="article-card__content">
      <h2 className="article-card__headline">{article.title}</h2>
      <p className="article-card__preview">{`${article.content.slice(0, 200)}..`}</p>
      <h2 className="article-card__provider">{article.nProvider}</h2>
    </div>
    <div className="article-card__score">
      <ScoreBadge score={article.score.score} />
    </div>
  </article>
);

export default ArticleCard;