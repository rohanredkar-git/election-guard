import React, { useState, useMemo, useEffect } from "react";
import { Search, ArrowLeft, ShieldAlert } from "lucide-react";
import axios from "axios";
import "./App.css";

// ─── Data ────────────────────────────────────────────────────────────────────

// ─── Helpers ─────────────────────────────────────────────────────────────────

const scoreColor = (score) => {
  const stops = [
    { pos: 0,   r: 0xef, g: 0x44, b: 0x44 }, // #ef4444 red
    { pos: 33,  r: 0xf9, g: 0x73, b: 0x16 }, // #f97316 orange
    { pos: 66,  r: 0xea, g: 0xb3, b: 0x08 }, // #eab308 yellow
    { pos: 100, r: 0x22, g: 0xc5, b: 0x5e }, // #22c55e green
  ];

  const clamped = Math.min(100, Math.max(0, score));

  let lo = stops[0], hi = stops[1];
  for (let i = 0; i < stops.length - 1; i++) {
    if (clamped <= stops[i + 1].pos) {
      lo = stops[i];
      hi = stops[i + 1];
      break;
    }
  }

  const t = (clamped - lo.pos) / (hi.pos - lo.pos);
  const r = Math.round(lo.r + t * (hi.r - lo.r));
  const g = Math.round(lo.g + t * (hi.g - lo.g));
  const b = Math.round(lo.b + t * (hi.b - lo.b));
  return `rgb(${r},${g},${b})`;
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
  const [country, setCountry] = useState('');
  const [scoreRange, setScoreRange] = useState([0, 100]);
  const [nProvider, setNProvider] = useState('');
  const [filterVersion, setFilterVersion] = useState(0);
  const [sort, setSort] = useState("newest");
  const applyFilter = () => setFilterVersion(v => v + 1);

  //TODO: Fix countries as needed
  const [countries, setCountries] = useState(["all"]);
  const [nProviders, setNProviders] = useState(["all"]);

  useEffect(() => {
    const getFilterOptions = async () => {
      const outletRes = await axios.get("http://localhost:5000/outlets")
      console.log(outletRes);
      let countries_set = new Set();
      outletRes.data.forEach(element => {
        countries_set.add(element.country)
      });
      console.log(countries_set);
      let news_prov_set = new Set();
      outletRes.data.forEach(element => {
        news_prov_set.add(element.name)
      });
      setCountries(["all", ...countries_set]);
      setNProviders(["all", ...news_prov_set]);
    };
    getFilterOptions();
  }, []);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') setQuery(inputValue);
    if (e.key === 'Escape') setInputValue('');
  };

  return {
    inputValue, setInputValue, handleKeyDown, query, setQuery,
    country, setCountry,
    countries, nProviders,
    scoreRange, setScoreRange,filterVersion,
    applyFilter, nProvider, setNProvider, sort, setSort
  };
};

// ─── ScoreBadge ──────────────────────────────────────────────────────────────

// const ScoreBadge = ({ score, size = "md" }) => {
//   const color = scoreColor(score);
//   return (
//     <div className="score-badge">
//       <span
//         className={`score-badge__number score-badge__number--${size}`}
//         style={{ color }}
//       >
//         {score}
//       </span>
//       <span className="score-badge__label" style={{ color }}>
//         {scoreLabel(score)}
//       </span>
//       <div className={`score-badge__bar-track score-badge__bar-track--${size}`}>
//         <div
//           className="score-badge__bar-fill"
//           style={{ width: `${score}%`, background: color }}
//         />
//       </div>
//     </div>
//   );
// };

const ScoreBadge = ({ score, size = "md" }) => {
  const color = scoreColor(score);
  const [animatedScore, setAnimatedScore] = React.useState(0);

  React.useEffect(() => {
    setAnimatedScore(0);
    const raf = requestAnimationFrame(() => {
      setTimeout(() => setAnimatedScore(score), 50);
    });
    return () => cancelAnimationFrame(raf);
  }, [score]);

  const sizes = { sm: 80, md: 110, lg: 140 };
  const diameter = sizes[size] ?? 110;
  const strokeWidth = diameter * 0.09;
  const radius = (diameter - strokeWidth) / 2;
  const cx = diameter / 2;
  const cy = diameter / 2;

  const startAngle = 150;
  const totalAngle = 240;
  const fillAngle = (animatedScore / 100) * totalAngle;

  const toRad = (deg) => (deg * Math.PI) / 180;
  const arcPath = (start, sweep) => {
    const end = start + sweep;
    const x1 = cx + radius * Math.cos(toRad(start));
    const y1 = cy + radius * Math.sin(toRad(start));
    const x2 = cx + radius * Math.cos(toRad(end));
    const y2 = cy + radius * Math.sin(toRad(end));
    const large = sweep > 180 ? 1 : 0;
    return `M ${x1} ${y1} A ${radius} ${radius} 0 ${large} 1 ${x2} ${y2}`;
  };

  // Circumference of the fill arc at full (for dash technique)
  const fullArcLength = (totalAngle / 360) * 2 * Math.PI * radius;
  const fillLength = (animatedScore / 100) * fullArcLength;

  const fontSizes = { sm: "1.1rem", md: "1.5rem", lg: "2rem" };
  const labelSizes = { sm: "0.55rem", md: "0.65rem", lg: "0.8rem" };
  const glowId = `glow-${size}`;

  return (
    <div
      className="score-badge"
      style={{ position: "relative", display: "inline-flex", flexDirection: "column", alignItems: "center" }}
    >
      <svg width={diameter} height={diameter} style={{ display: "block", overflow: "visible" }}>
        <defs>
          <filter id={glowId} x="-80%" y="-80%" width="260%" height="260%">
            <feGaussianBlur stdDeviation="6" result="blur1" />
            <feGaussianBlur stdDeviation="12" result="blur2" />
            <feFlood floodColor={color} floodOpacity="0.4" result="color" />
            <feComposite in="color" in2="blur1" operator="in" result="glow1" />
            <feComposite in="color" in2="blur2" operator="in" result="glow2" />
            <feMerge>
              <feMergeNode in="glow2" />
              <feMergeNode in="glow1" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* Track arc */}
        <path
          d={arcPath(startAngle, totalAngle)}
          fill="none"
          stroke="var(--score-track, #e5e7eb)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />

        {/* Fill arc — animated via stroke-dasharray */}
        {score > 0 && (
          <path
            d={arcPath(startAngle, totalAngle)}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            // filter={`url(#${glowId})`}
            strokeDasharray={`${fillLength} ${fullArcLength}`}
            strokeDashoffset="0"
            style={{
              transition: "stroke-dasharray 0.9s cubic-bezier(0.33, 1, 0.68, 1)",
            }}
          />
        )}

        {/* Score number */}
        <text
          x={cx}
          y={cy - diameter * 0.04}
          textAnchor="middle"
          dominantBaseline="middle"
          fill={color}
          fontSize={fontSizes[size]}
          fontWeight="700"
          fontFamily="inherit"
          // filter={`url(#${glowId})`}
          // style={{ filter: `drop-shadow(0 0 8px ${color}99)` }}
        >
          {score}
        </text>

        {/* Label */}
        <text
          x={cx}
          y={cy + diameter * 0.18}
          textAnchor="middle"
          dominantBaseline="middle"
          fill={color}
          fontSize={labelSizes[size]}
          fontWeight="500"
          fontFamily="inherit"
          letterSpacing="0.05em"
        >
          {scoreLabel(score)}
        </text>
      </svg>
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
const MultiCheckboxList = ({ options, selected, onChange }) => {
  const toggle = (value) => {
    const next = selected.includes(value)
      ? selected.filter((v) => v !== value)
      : [...selected, value];
    onChange(next);
  };

  const allSelected = selected.length === 0;

  return (
    <div className="sidebar__checkbox-list">
      <label className="sidebar__checkbox-item">
        <input
          type="checkbox"
          checked={allSelected}
          onChange={() => onChange([])}
        />
        <span>All</span>
      </label>
      {options
        .filter((o) => o !== "all")
        .map((o) => (
          <label key={o} className="sidebar__checkbox-item">
            <input
              type="checkbox"
              checked={selected.includes(o)}
              onChange={() => toggle(o)}
            />
            <span>{o}</span>
          </label>
        ))}
    </div>
  );
};

const FilterSidebar = ({
  country,
  setCountry,
  nProvider,
  setNProvider,
  nProviders,
  countries,
  scoreRange,
  setScoreRange,
  onApplyFilter,
}) => (
  <aside className="sidebar">
    <p className="sidebar__heading">Filters</p>
    <div className="sidebar__group">
      <label className="sidebar__label">Country</label>
      <MultiCheckboxList
        options={countries}
        selected={country}
        onChange={setCountry}
      />
    </div>
    <div className="sidebar__group">
      <label className="sidebar__label">News Provider</label>
      <MultiCheckboxList
        options={nProviders}
        selected={nProvider}
        onChange={setNProvider}
      />
    </div>
    <div>
      <label className="sidebar__label">Bias Score</label>
      <div className="sidebar__score-range">
        <input
          type="number"
          min="0"
          max="100"
          className="sidebar__number"
          value={scoreRange[0]}
          onChange={(e) => {
            const val = Math.min(parseInt(e.target.value) || 0, scoreRange[1]);
            setScoreRange([val, scoreRange[1]]);
          }}
        />
        <span className="sidebar__range-separator">–</span>
        <input
          type="number"
          min="0"
          max="100"
          className="sidebar__number"
          value={scoreRange[1]}
          onChange={(e) => {
            const val = Math.max(parseInt(e.target.value) || 0, scoreRange[0]);
            setScoreRange([scoreRange[0], val]);
          }}
        />
      </div>
      <button className="sidebar__apply-btn" onClick={onApplyFilter}>
        Apply Filter
      </button>
    </div>
  </aside>
);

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

// const ArticleDetail = ({ article }) => (
//   <div className="article-detail">
//     <article className="article-detail__card">
//       <div className="article-detail__header">
//         <div className="article-detail__meta">
//           <h1 className="article-detail__headline">{article.title}</h1>
//           <a
//             className="article-detail__link"
//             href={article.url}
//             target="_blank"
//           >
//             {"Continue to article"}
//           </a>
//         </div>
//         <div className="article-detail__score">
//           <ScoreBadge score={article.score.score} size="lg" />
//         </div>
//       </div>
//       <p className="article-detail__body">{article.content}</p>
//     </article>
//   </div>
// );

const ScoreBreakdown = ({ outputs }) => {
  const { breakdown, evidence, signals, risk, score } = outputs;
 
  const BreakdownBar = ({ label, value }) => (
    <div className="breakdown__row">
      <span className="breakdown__row-label">{label}</span>
      <div className="breakdown__bar-track">
        <div
          className="breakdown__bar-fill"
          style={{ width: `${value}%`, background: scoreColor(value) }}
        />
      </div>
      <span className="breakdown__row-value" style={{ color: scoreColor(value) }}>
        {value}
      </span>
    </div>
  );
 
  const Section = ({ title, children }) => (
    <div className="breakdown__section">
      <h3 className="breakdown__section-title">{title}</h3>
      {children}
    </div>
  );
 
  const TagList = ({ items }) =>
    items && items.length > 0 ? (
      <div className="breakdown__tags">
        {items.map((item, i) => (
          <span key={i} className="breakdown__tag">{item}</span>
        ))}
      </div>
    ) : (
      <span className="breakdown__empty">None detected</span>
    );
 
  const ScoreRow = ({ label, value }) => (
    <div className="breakdown__kv-row">
      <span className="breakdown__kv-label">{label}</span>
      <span className="breakdown__kv-value" style={{ color: scoreColor(parseFloat(value) * 100) }}>
        {typeof value === "number" ? `${(value * 100).toFixed(0)}%` : value}
      </span>
    </div>
  );
 
  return (
    <div className="breakdown">
 
      {/* Overall score bar */}
      <Section title="Score Breakdown">
        {breakdown && (
          <>
            <BreakdownBar label="Emotional Tone" value={breakdown.emotional ?? 0} />
            <BreakdownBar label="Source Integrity" value={breakdown.integrity ?? 0} />
            <BreakdownBar label="Intent Clarity" value={breakdown.intent ?? 0} />
            <BreakdownBar label="Writing Style" value={breakdown.style ?? 0} />
          </>
        )}
      </Section>
 
      {/* Emotional model */}
      {evidence?.emotions && Object.keys(evidence.emotions).length > 0 && (
        <Section title="[1] Emotional Model (EIN Path)">
          {Object.entries(evidence.emotions).map(([emotion, val]) => (
            <ScoreRow key={emotion} label={emotion} value={val} />
          ))}
        </Section>
      )}
 
      {/* Topic / intent model */}
      {evidence?.topics && Object.keys(evidence.topics).length > 0 && (
        <Section title="[2] Topic Model (Intent Check)">
          {Object.entries(evidence.topics).map(([topic, val]) => (
            <ScoreRow key={topic} label={topic} value={val} />
          ))}
        </Section>
      )}
 
      {/* Entity model */}
      {evidence?.entities && Object.keys(evidence.entities).length > 0 && (
        <Section title="[3] Entity Model (Source Density)">
          {Object.entries(evidence.entities).map(([type, items]) =>
            items && items.length > 0 ? (
              <div key={type} className="breakdown__entity-row">
                <span className="breakdown__entity-type">{type}</span>
                <TagList items={items} />
              </div>
            ) : null
          )}
        </Section>
      )}
 
      {/* Linguistic markers */}
      {evidence?.linguistic && Object.keys(evidence.linguistic).length > 0 && (
        <Section title="[4] Linguistic Markers (Problematic Keywords)">
          {Object.entries(evidence.linguistic).map(([category, words]) => (
            <div key={category} className="breakdown__entity-row">
              <span className="breakdown__entity-type">{category}</span>
              <TagList items={words} />
            </div>
          ))}
        </Section>
      )}
 
      {/* Detected signals */}
      {signals && signals.length > 0 && (
        <Section title="[5] Detected Signals">
          <ul className="breakdown__signals">
            {signals.map((signal, i) => (
              <li key={i} className="breakdown__signal-item">
                {typeof signal === "string" ? signal : JSON.stringify(signal)}
              </li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
};
 
// ─── ArticleDetail ────────────────────────────────────────────────────────────
 
const ArticleDetail = ({ article }) => {
  const [showBreakdown, setShowBreakdown] = React.useState(false);
 
  return (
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

// ─── ArticlesDashboard (root) ─────────────────────────────────────────────────

const ArticlesDashboard = () => {
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [articles, setArticles] = useState([]);

  // const { inputValue, setInputValue, handleKeyDown, query, filtered } = useArticles(articles);
  const {
    inputValue, setInputValue, handleKeyDown, query, setQuery,
    country, setCountry,
    countries, nProvider, setNProvider, nProviders,
    scoreRange, setScoreRange,filterVersion, applyFilter, sort, setSort
  } = useArticles();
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
  // const handleApplyFilter = async () => {
  //   const res = await axios.get("http://localhost:5000/search", {
  //     params: { q: query, country, minScore: scoreRange[0], maxScore: scoreRange[1] }
  //   });
  //   setArticles(res.data);
  // };
  
  useEffect(() => {
    // if (!query) return;
    const getArticles = async () => {
      const res = await axios.get("http://localhost:5000/search", {
      params: { q: query, country, nProvider, minScore: scoreRange[0], maxScore: scoreRange[1], sort}
      });
      setArticles(res.data);
    };
    getArticles();
  }, [query, filterVersion, sort]);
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
        <div className="dashboard__body">
          <FilterSidebar
            country={country}
            setCountry={setCountry}
            countries={countries}
            nProvider={nProvider}
            setNProvider={setNProvider}
            nProviders={nProviders}
            scoreRange={scoreRange}
            setScoreRange={setScoreRange}
            onApplyFilter={applyFilter}
          />

        <main className="dashboard__main">
          <div className="dashboard__content">
            <div className="page-header">
              <div className="page-header__left">
                <div className="page-header__title-row">
                  <ShieldAlert size={22} color="#3b82f6" />
                  <h1 className="page-header__title">ElectionGuard</h1>
                </div>
                <p className="page-header__subtitle">
                  bias scores from 0 (critical) to 100 (neutral)
                </p>
              </div>

              <select
                className="sort-select"
                value={sort}
                onChange={(e) => setSort(e.target.value)}
              >
                <option value="newest">Newest</option>
                <option value="oldest">Oldest</option>
                <option value="highest_score">Highest Score</option>
                <option value="lowest_score">Lowest Score</option>
              </select>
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
                  // key={article.id}
                  key={`${article.id}-${query}-${filterVersion}`}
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
