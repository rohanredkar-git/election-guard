import React, { useState, useMemo, useEffect } from "react";
import { Search, ArrowLeft, ShieldAlert } from "lucide-react";
import axios from "axios";
import "./App.css";

// ─── Data ────────────────────────────────────────────────────────────────────

// ─── Helpers ─────────────────────────────────────────────────────────────────

const scoreColor = (score) => {
  if (score >= 80) return "#22c55e";
  if (score >= 60) return "#eab308";
  if (score >= 40) return "#f97316";
  return "#ef4444";
};

const scoreLabel = (score) => {
  if (score >= 80) return "LOW";
  if (score >= 60) return "MEDIUM";
  if (score >= 40) return "HIGH";
  return "CRITICAL";
};

// ─── Custom Hook ─────────────────────────────────────────────────────────────

const useArticles = () => {
  const [inputValue, setInputValue] = useState('');
  const [query, setQuery] = useState("");
//   const [country, setCountry] = useState("all");
//   const [scoreRange, setScoreRange] = useState([0, 100]);

//   const countries = useMemo(
//     () => ["all", ...new Set(articles.map((a) => a.country))],
//     [],
//   );

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') setQuery(inputValue);
    if (e.key === 'Escape') { setInputValue(''); setQuery(''); }
  };

  // const filtered = useMemo(
  //   () =>
  //     articles.filter((a) => {
  //       const q = query.toLowerCase();
  //       return (
  //         (a.title.toLowerCase().includes(q) ||
  //           a.content.toLowerCase().includes(q)) //&&
  //         // (country === "all" || a.country === country) &&
  //         // a.score >= scoreRange[0] &&
  //         // a.score <= scoreRange[1]
  //       );
  //     }),
  //   [query, articles]
  //     //, country, scoreRange],
  // );

  return { inputValue, setInputValue, handleKeyDown, query, setQuery };
};

// ─── ScoreBadge ──────────────────────────────────────────────────────────────

const ScoreBadge = ({ score, size = "md" }) => {
  const color = scoreColor(score);
  return (
    <div className="score-badge">
      <span
        className={`score-badge__number score-badge__number--${size}`}
        style={{ color }}
      >
        {score}
      </span>
      <span className="score-badge__label" style={{ color }}>
        {scoreLabel(score)}
      </span>
      <div className={`score-badge__bar-track score-badge__bar-track--${size}`}>
        <div
          className="score-badge__bar-fill"
          style={{ width: `${score}%`, background: color }}
        />
      </div>
    </div>
  );
};

// ─── SearchBar ───────────────────────────────────────────────────────────────

const SearchBar = ({ value, onChange, onKeyDown }) => {
  // const [draft, setDraft] = React.useState(value);

  // const handleKeyDown = (e) => {
  //   if (e.key === "Enter") {
  //     onChange(draft);
  //   }
  // };
  return (
    <div className="search-bar">
      <Search size={16} color="#64748b" />
      <input
        type="text"
        className="search-bar__input"
        placeholder="Search articles…"
        // value={value}
        // onChange={(e) => onChange(e.target.value)}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={onKeyDown}
        
      />
    </div>
  );
};

// ─── NavBar ──────────────────────────────────────────────────────────────────

const NavBar = ({ onBack, inputValue, setInputValue, handleKeyDown }) => (
  <div className="navbar">
    <div className="navbar__left">
      {onBack ? (
        <button className="navbar__back-btn" onClick={onBack}>
          <ArrowLeft size={14} /> Back
        </button>
      ) : (
        <span className="navbar__brand">ElectionGuard</span>
      )}
    </div>
    <SearchBar value={inputValue} onChange={setInputValue} onKeyDown={handleKeyDown} />
  </div>
);

// ─── FilterSidebar ───────────────────────────────────────────────────────────

// const FilterSidebar = ({
//   country,
//   setCountry,
//   countries,
//   scoreRange,
//   setScoreRange,
// }) => (
//   <aside className="sidebar">
//     <p className="sidebar__heading">Filters</p>

//     <div className="sidebar__group">
//       <label className="sidebar__label">Country</label>
//       <select
//         className="sidebar__select"
//         value={country}
//         onChange={(e) => setCountry(e.target.value)}
//       >
//         {countries.map((c) => (
//           <option key={c} value={c}>
//             {c === "all" ? "All Countries" : c}
//           </option>
//         ))}
//       </select>
//     </div>

//     <div>
//       <label className="sidebar__label">Bias Score</label>
//       {["min", "max"].map((bound, i) => (
//         <input
//           key={bound}
//           type="range"
//           min="0"
//           max="100"
//           className="sidebar__range"
//           value={scoreRange[i]}
//           onChange={(e) => {
//             const val = parseInt(e.target.value);
//             setScoreRange(
//               i === 0 ? [val, scoreRange[1]] : [scoreRange[0], val],
//             );
//           }}
//         />
//       ))}
//       <p className="sidebar__range-label">
//         {scoreRange[0]} – {scoreRange[1]}
//       </p>
//     </div>
//   </aside>
// );

// ─── ArticleCard ─────────────────────────────────────────────────────────────

const ArticleCard = ({ article, onSelect }) => (
  <article className="article-card" onClick={() => onSelect(article)}>
    <div className="article-card__content">
      <h2 className="article-card__headline">{article.title}</h2>
      <p className="article-card__preview">{`${article.content.slice(0, 200)}..`}</p>
    </div>
    <div className="article-card__score">
      <ScoreBadge score={article.score.score} />
    </div>
  </article>
);

// ─── ArticleDetail ───────────────────────────────────────────────────────────

const ArticleDetail = ({ article }) => (
  <div className="article-detail">
    <article className="article-detail__card">
      <div className="article-detail__header">
        <div className="article-detail__meta">
          <h1 className="article-detail__headline">{article.title}</h1>
          <a
            className="article-detail__link"
            href={article.url}
            target="_blank"
          >
            {"Continue to article"}
          </a>
          {/* <div className="article-detail__tags">
            <span className="tag tag--sentiment tag--lg">
              {article.sentiment}
            </span>
            <span className="tag tag--country tag--lg"></span>
          </div> */}
        </div>
        <div className="article-detail__score">
          <ScoreBadge score={article.score.score} size="lg" />
        </div>
      </div>
      <p className="article-detail__body">{article.content}</p>
    </article>
  </div>
);

// ─── ArticlesDashboard (root) ─────────────────────────────────────────────────

const ArticlesDashboard = () => {
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [articles, setArticles] = useState([]);

  const { inputValue, setInputValue, handleKeyDown, query, filtered } = useArticles(articles);
  // const {
  //   query,
  //   setQuery,
  // //   country,
  // //   setCountry,
  // //   countries,
  // //   scoreRange,
  // //   setScoreRange,
  //   filtered,
  // } = useArticles(articles);
  
  useEffect(() => {
    // if (!query) return;
    const getArticles = async () => {
      const res = await axios.get("http://localhost:5000/search", {
      params: { q: query }
      });
      setArticles(res.data);
    };
    getArticles();
  }, [query]);
  // useEffect(() => {
  //   const getArticles = async () => {
  //     const res = await axios.get("http://localhost:5000/articles");
  //     setArticles(res.data);
  //   };
  //   getArticles();
  // }, []);

  return (
    <div className="dashboard">
      <NavBar
        onBack={selectedArticle ? () => setSelectedArticle(null) : null}
        inputValue={inputValue}
        setInputValue={setInputValue}
        handleKeyDown={handleKeyDown}
      />

      {selectedArticle ? (
        <ArticleDetail article={selectedArticle} />
      ) : (
        // <div className="dashboard__body">
        //   <FilterSidebar
        //     country={country}
        //     setCountry={setCountry}
        //     countries={countries}
        //     scoreRange={scoreRange}
        //     setScoreRange={setScoreRange}
        //   />

        <main className="dashboard__main">
          <div className="dashboard__content">
            <div className="page-header">
              <div className="page-header__title-row">
                <ShieldAlert size={22} color="#3b82f6" />
                <h1 className="page-header__title">ElectionGuard</h1>
              </div>
              <p className="page-header__subtitle">
                bias scores from 0 (critical) to 100 (neutral)
              </p>
            </div>

            {/* <div className="article-list">
              {filtered.length > 0 ? filtered.map((article) => (
                <ArticleCard
                  key={article.id}
                  article={article}
                  onSelect={setSelectedArticle}
                />
              )) : 
                <p className="article-list__empty">
                  {query ? `No results matching "${query}"` : "No articles found"}</p>}
            </div> */}

            <div className="article-list">
              {articles.length > 0 ? articles.map((article) => (
                <ArticleCard
                  key={article.id}
                  article={article}
                  onSelect={setSelectedArticle}
                />
              )) : <p className="article-list__empty">{query ? `No results matching "${query}"` : "No articles found"}</p>}
            </div>
          </div>
        </main>
        // </div>
      )}
    </div>
  );
};

export default ArticlesDashboard;
