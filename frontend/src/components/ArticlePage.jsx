import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router";
import { ArrowLeft } from "lucide-react";
import axios from "axios";
import NavBar from "./NavBar";
import ArticleDetail from "./ArticleDetail";

const API_BASE = "http://localhost:5000";

/**
 * ArticlePage fetches and displays a single article by its ID.
 * Handles loading and error states, and has a back navigation button
 */
const ArticlePage = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  const [article, setArticle] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    setError(null);

    axios.get(`${API_BASE}/articles/${id}`)
      .then((res) => setArticle(res.data))
      .catch(() => setError("Article not found"))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <div className="dashboard">
      <NavBar />
      <div className="article-page__back">
        <button className="navbar__back-btn" onClick={() => navigate(-1)}>
          <ArrowLeft size={14} /> Back
        </button>
      </div>

      {loading && <p className="article-list__empty">Loading...</p>}
      {error && <p className="article-list__empty">{error}</p>}
      {article && <ArticleDetail article={article} />}
    </div>
  );
};

export default ArticlePage;
