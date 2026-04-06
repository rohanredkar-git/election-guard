import React, { useState, useEffect } from "react";
import { ShieldAlert } from "lucide-react";
import axios from "axios";
import "./App.css";

import useArticles from "./hooks/useArticles";
import NavBar from "./components/NavBar";
import FilterSidebar from "./components/FilterSidebar";
import ArticleCard from "./components/ArticleCard";
import ArticleDetail from "./components/ArticleDetail";

const ArticlesDashboard = () => {
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [articles, setArticles] = useState([]);

  const {
    inputValue, setInputValue, handleKeyDown,
    query, country, setCountry,
    countries, nProvider, setNProvider, nProviders,
    scoreRange, setScoreRange,
    filterVersion, applyFilter,
    sort, setSort, COUNTRY_NAMES
  } = useArticles();

  
  useEffect(() => {
    const getArticles = async () => {
      console.log(country)
      const res = await axios.get("http://localhost:5000/search", {
        params: { q: query, country, nProvider, minScore: scoreRange[0], maxScore: scoreRange[1], sort },
      });
      setArticles(res.data);
    };
    getArticles();
  }, [query, filterVersion, sort]);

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
            COUNTRY_NAMES={COUNTRY_NAMES}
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
                    bias scores from 0 (low) to 100 (critical)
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

              <div className="article-list">
                {articles.length > 0 ? (
                  articles.map((article) => (
                    <ArticleCard
                      key={`${article.id}-${query}-${filterVersion}`}
                      article={article}
                      onSelect={setSelectedArticle}
                    />
                  ))
                ) : (
                  <p className="article-list__empty">
                    {query ? `No results matching "${query}"` : "No articles found"}
                  </p>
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