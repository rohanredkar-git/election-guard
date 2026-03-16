import React, { useState, useMemo } from 'react';
import { Search, ArrowLeft, ShieldAlert } from 'lucide-react';
import './App.css';

// ─── Data ────────────────────────────────────────────────────────────────────

const ARTICLES = [
  {
    id: 1,
    headline: "Election Commission Releases Official Voter Registration Numbers for 2026 Cycle",
    preview: "The Federal Election Commission released comprehensive voting statistics on Tuesday showing record voter registration levels across all demographic groups. Election officials reported processing 127 million voter registrations nationwide, representing a 3.2% increase from the 2024 election cycle.\n\nState election directors praised the efficiency gains, noting that new digital registration systems have streamlined the process considerably. The average verification time has decreased from 14 days in 2024 to just 8 days in the current cycle.\n\nYoung voters aged 18-29 showed particularly strong engagement, with registration rates up 5.8% compared to the previous election. Metropolitan regions showed balanced growth across party affiliations, while rural areas demonstrated increased engagement among previously underrepresented demographics.",
    sentiment: "Neutral",
    score: 15,
    country: "United States",
  },
  {
    id: 2,
    headline: "Candidate Proposes Major Healthcare Reform During Campaign Trail Stop",
    preview: "Democratic candidate Senator Michelle Park unveiled a comprehensive healthcare proposal during a rally in Ohio, emphasizing accessibility and cost reduction. The plan includes expansion of preventive care coverage and negotiated pharmaceutical pricing mechanisms.\n\nPolitical analysts suggest the proposal could reshape the healthcare debate in the upcoming election. The senator's team estimates the plan would reduce average family healthcare costs by approximately $3,200 annually while maintaining coverage for pre-existing conditions.",
    sentiment: "Positive",
    score: 32,
    country: "United States",
  },
  {
    id: 3,
    headline: "Opposition Party EXPOSED for Backroom Deals and Corrupt Schemes",
    preview: "Shocking evidence reveals that opposition party elites have been making dangerous backroom deals that DESTROY the values this country was founded on! These corrupt politicians are selling out to special interests and foreign powers while ordinary Americans suffer.\n\nIf voters don't wake up NOW, democracy itself will be DESTROYED by these traitors. Anonymous whistleblowers claim to have documents proving these conspiracies, though independent verification of the allegations has not yet been completed.",
    sentiment: "Highly Negative",
    score: 89,
    country: "United States",
  },
  {
    id: 4,
    headline: "Campaign Finance Dispute Raises Questions About Super PAC Spending",
    preview: "A nonprofit advocacy group filed a complaint with the Federal Elections Commission regarding undisclosed funding sources for a Super PAC supporting the leading presidential candidate. The complaint alleges potential violations of campaign finance disclosure requirements introduced in 2010.\n\nElection watchdogs and partisan observers have differing interpretations of whether the expenditures comply with current regulations.",
    sentiment: "Mixed",
    score: 58,
    country: "United States",
  },
];

// ─── Helpers ─────────────────────────────────────────────────────────────────

const scoreColor = (score) => {
  if (score >= 80) return '#ef4444';
  if (score >= 60) return '#f97316';
  if (score >= 40) return '#eab308';
  return '#22c55e';
};

const scoreLabel = (score) => {
  if (score >= 80) return 'CRITICAL';
  if (score >= 60) return 'HIGH';
  if (score >= 40) return 'MEDIUM';
  return 'LOW';
};

// ─── Custom Hook ─────────────────────────────────────────────────────────────

const useArticles = () => {
  const [query, setQuery] = useState('');
  const [country, setCountry] = useState('all');
  const [scoreRange, setScoreRange] = useState([0, 100]);

  const countries = useMemo(
    () => ['all', ...new Set(ARTICLES.map((a) => a.country))],
    []
  );

  const filtered = useMemo(
    () =>
      ARTICLES.filter((a) => {
        const q = query.toLowerCase();
        return (
          (a.headline.toLowerCase().includes(q) || a.preview.toLowerCase().includes(q)) &&
          (country === 'all' || a.country === country) &&
          a.score >= scoreRange[0] &&
          a.score <= scoreRange[1]
        );
      }),
    [query, country, scoreRange]
  );

  return { query, setQuery, country, setCountry, scoreRange, setScoreRange, countries, filtered };
};

// ─── ScoreBadge ──────────────────────────────────────────────────────────────

const ScoreBadge = ({ score, size = 'md' }) => {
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

const SearchBar = ({ value, onChange }) => (
  <div className="search-bar">
    <Search size={16} color="#64748b" />
    <input
      type="text"
      className="search-bar__input"
      placeholder="Search articles…"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  </div>
);

// ─── NavBar ──────────────────────────────────────────────────────────────────

const NavBar = ({ query, setQuery, onBack }) => (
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
    <SearchBar value={query} onChange={setQuery} />
  </div>
);

// ─── FilterSidebar ───────────────────────────────────────────────────────────

const FilterSidebar = ({ country, setCountry, countries, scoreRange, setScoreRange }) => (
  <aside className="sidebar">
    <p className="sidebar__heading">Filters</p>

    <div className="sidebar__group">
      <label className="sidebar__label">Country</label>
      <select
        className="sidebar__select"
        value={country}
        onChange={(e) => setCountry(e.target.value)}
      >
        {countries.map((c) => (
          <option key={c} value={c}>{c === 'all' ? 'All Countries' : c}</option>
        ))}
      </select>
    </div>

    <div>
      <label className="sidebar__label">Bias Score</label>
      {['min', 'max'].map((bound, i) => (
        <input
          key={bound}
          type="range"
          min="0"
          max="100"
          className="sidebar__range"
          value={scoreRange[i]}
          onChange={(e) => {
            const val = parseInt(e.target.value);
            setScoreRange(i === 0 ? [val, scoreRange[1]] : [scoreRange[0], val]);
          }}
        />
      ))}
      <p className="sidebar__range-label">{scoreRange[0]} – {scoreRange[1]}</p>
    </div>
  </aside>
);

// ─── ArticleCard ─────────────────────────────────────────────────────────────

const ArticleCard = ({ article, onSelect }) => (
  <article className="article-card" onClick={() => onSelect(article)}>
    <div className="article-card__content">
      <h2 className="article-card__headline">{article.headline}</h2>
      <p className="article-card__preview">{article.preview}</p>
      <div className="article-card__tags">
        <span className="tag tag--sentiment">{article.sentiment}</span>
        <span className="tag tag--country">{article.country}</span>
      </div>
    </div>
    <div className="article-card__score">
      <ScoreBadge score={article.score} />
    </div>
  </article>
);

// ─── ArticleDetail ───────────────────────────────────────────────────────────

const ArticleDetail = ({ article }) => (
  <div className="article-detail">
    <article className="article-detail__card">
      <div className="article-detail__header">
        <div className="article-detail__meta">
          <h1 className="article-detail__headline">{article.headline}</h1>
          <div className="article-detail__tags">
            <span className="tag tag--sentiment tag--lg">{article.sentiment}</span>
            <span className="tag tag--country tag--lg">{article.country}</span>
          </div>
        </div>
        <div className="article-detail__score">
          <ScoreBadge score={article.score} size="lg" />
        </div>
      </div>
      <p className="article-detail__body">{article.preview}</p>
    </article>
  </div>
);

// ─── ArticlesDashboard (root) ─────────────────────────────────────────────────

const ArticlesDashboard = () => {
  const [selected, setSelected] = useState(null);
  const { query, setQuery, country, setCountry, countries, scoreRange, setScoreRange, filtered } = useArticles();

  return (
    <div className="dashboard">
      <NavBar
        query={query}
        setQuery={setQuery}
        onBack={selected ? () => setSelected(null) : null}
      />

      {selected ? (
        <ArticleDetail article={selected} />
      ) : (
        <div className="dashboard__body">
          <FilterSidebar
            country={country}
            setCountry={setCountry}
            countries={countries}
            scoreRange={scoreRange}
            setScoreRange={setScoreRange}
          />

          <main className="dashboard__main">
            <div className="dashboard__content">
              <div className="page-header">
                <div className="page-header__title-row">
                  <ShieldAlert size={22} color="#3b82f6" />
                  <h1 className="page-header__title">ElectionGuard</h1>
                </div>
                <p className="page-header__subtitle">
                  {filtered.length} article{filtered.length !== 1 ? 's' : ''} — bias scores from 0 (neutral) to 100 (critical)
                </p>
              </div>

              <div className="article-list">
                {filtered.length === 0 ? (
                  <p className="article-list__empty">No articles match your filters.</p>
                ) : (
                  filtered.map((article) => (
                    <ArticleCard
                      key={article.id}
                      article={article}
                      onSelect={setSelected}
                    />
                  ))
                )}
              </div>
            </div>
          </main>
        </div>
      )}
    </div>
  );
};

export default ArticlesDashboard;