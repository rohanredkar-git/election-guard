import { useState, useEffect } from "react";
import { ShieldAlert } from "lucide-react";
import axios from "axios";

import useArticles from "../hooks/useArticles";
import NavBar from "./NavBar";
import FilterSidebar from "./FilterSidebar";
import ArticleCard from "./ArticleCard";

const API_BASE = "http://localhost:5000";

/**
 * DashboardPage is the "home page" when the user is already logged in or registered. 
 * It displays a paginated list of articles in the form of ArticleCards that are ingested regularly.
 * Users have the freedom to explore and analyse these articles through filtering, bookmarking, searching 
 * and/or viewing particular articles with optional in-depth vulnerability analysis.
 */
const DashboardPage = () => {
  const [articles, setArticles] = useState([]);
  const [bookmarkedIds, setBookmarkedIds] = useState(new Set());
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  // Custom hook to initialise numerous state variables and which are propagated through multiple sub components
  const {
    inputValue, setInputValue, handleKeyDown,
    query, country, setCountry,
    countries, nProvider, setNProvider, nProviders,
    scoreRange, setScoreRange,
    filterVersion, applyFilter,
    sort, setSort, COUNTRY_NAMES
  } = useArticles();

  // Helper for pagination functionality
  const getPageRange = (current, total) => {
    const delta = 2; // pages shown on each side of current
    const range = [];

    const left = Math.max(2, current - delta);
    const right = Math.min(total - 1, current + delta);

    range.push(1); // always show first page

    if (left > 2) range.push("..."); // left ellipsis

    for (let i = left; i <= right; i++) range.push(i);

    if (right < total - 1) range.push("..."); // right ellipsis

    if (total > 1) range.push(total); // always show last page

    return range;
  };

  // Render bookmarked articles on mount
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (token) {
      axios.get(`${API_BASE}/user/bookmarks`, {
        headers: { Authorization: `Bearer ${token}` },
      }).then((res) => {
        setBookmarkedIds(new Set(res.data.map((b) => b.id)));
      }).catch(() => {});
    }
  }, []);

  useEffect(() => {
    setCurrentPage(1);
  }, [query, filterVersion, sort]);

  /**
   * Render articles list on mount and re-render whenever query, filterVersion, sort, currentPage, country, nProvider, scoreRange changes
   */
  useEffect(() => {
    const getArticles = async () => {
      console.log(country)
      const res = await axios.get(`${API_BASE}/search`, {
        params: {
            q: query,
            "country[]": country,
            "nProvider[]": nProvider,
            minScore: scoreRange[0],
            maxScore: scoreRange[1],
            sort,
            page: currentPage,
          },
        paramsSerializer: (params) => {
          return Object.entries(params)
            .flatMap(([key, value]) =>
              Array.isArray(value)
                ? value.map((v) => `${encodeURIComponent(key)}=${encodeURIComponent(v)}`)
                : [`${encodeURIComponent(key)}=${encodeURIComponent(value)}`]
            )
            .join("&");
        },
      });
      setArticles(res.data.results);
      setTotalPages(Math.ceil(res.data.total / res.data.per_page));
    };
    getArticles();
  }, [query, filterVersion, sort, currentPage, country, nProvider, scoreRange]);

  return (
    <div className="dashboard">
      <NavBar
        inputValue={inputValue}
        setInputValue={setInputValue}
        handleKeyDown={handleKeyDown}
      />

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
                      initialBookmarked={bookmarkedIds.has(article.id)}
                      onBookmarkChange={(id, on) => setBookmarkedIds((prev) => {
                        const next = new Set(prev);
                        on ? next.add(id) : next.delete(id);
                        return next;
                      })}
                    />
                  ))
                ) : (
                  <p className="article-list__empty">
                    {query ? `No results matching "${query}"` : "No articles found"}
                  </p>
                )}
              </div>
              {totalPages > 1 && (
                <div className="pagination">
                  <button
                    className="pagination__btn"
                    onClick={() => setCurrentPage((p) => p - 1)}
                    disabled={currentPage === 1}
                  >
                    Previous
                  </button>

                  {getPageRange(currentPage, totalPages).map((page, i) =>
                    page === "..." ? (
                      <span key={`ellipsis-${i}`} className="pagination__ellipsis">…</span>
                    ) : (
                      <button
                        key={page}
                        className={`pagination__btn ${currentPage === page ? "pagination__btn--active" : ""}`}
                        onClick={() => setCurrentPage(page)}
                      >
                        {page}
                      </button>
                    )
                  )}

                  <button
                    className="pagination__btn"
                    onClick={() => setCurrentPage((p) => p + 1)}
                    disabled={currentPage === totalPages}
                  >
                    Next
                  </button>
                </div>
              )}
            </div>
          </main>
        </div>
    </div>
  );
};

export default DashboardPage;
