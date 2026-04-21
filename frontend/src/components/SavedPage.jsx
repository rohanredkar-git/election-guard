import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { Bookmark, ArrowLeft } from "lucide-react";
import axios from "axios";
import NavBar from "./NavBar";
import ArticleCard from "./ArticleCard";

const API_BASE = "http://localhost:5000";

/**
 * SavedPage is where users can access their bookmarked articles, providing easy accessibility
 * to articles of interest. Users have the option to view the articles in more detail by navigating 
 * through the ArticleCards. Additionally, they can unbookmark articles that they no longer want and thes
 * changes are reflected on refresh of the page.
 */
const SavedPage = () => {
  const navigate = useNavigate();
  const [articles, setArticles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Fetching saved articles from database on mount
  useEffect(() => {
    const fetchBookmarks = async () => {
      try {
        const token = localStorage.getItem("token");
        const res = await axios.get(`${API_BASE}/user/bookmarks`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        console.log(res.data);
        setArticles(res.data);
      } catch (err) {
        if (err.response?.status === 401) {
          localStorage.removeItem("token");
          navigate("/login");
        } else {
          setError("Failed to load saved articles");
        }
      } finally {
        setLoading(false);
      }
    };
    fetchBookmarks();
  }, []);

  return (
    <div className="dashboard">
      <NavBar />
      <div className="article-page__back">
        <button className="navbar__back-btn" onClick={() => navigate(-1)}>
          <ArrowLeft size={14} /> Back
        </button>
      </div>

      <main className="dashboard__main">
        <div className="dashboard__content">
          <div className="page-header">
            <div className="page-header__left">
              <div className="page-header__title-row">
                <Bookmark size={22} color="#3b82f6" />
                <h1 className="page-header__title">Saved Articles</h1>
              </div>
              <p className="page-header__subtitle">
                {articles.length} saved article
                {articles.length !== 1 ? "s" : ""}
              </p>
            </div>
          </div>

          <div className="article-list">
            {loading && <p className="article-list__empty">Loading...</p>}
            {error && <p className="article-list__empty">{error}</p>}
            {!loading && !error && articles.length === 0 && (
              <p className="article-list__empty">No saved articles yet</p>
            )}
            {articles.map((article) => (
              <ArticleCard
                key={article.id}
                article={article}
                onSelect={() => {}}
                initialBookmarked={true}
              />
            ))}
          </div>
        </div>
      </main>
    </div>
  );
};

export default SavedPage;
