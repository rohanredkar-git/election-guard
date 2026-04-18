import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router";
import { ArrowLeft } from "lucide-react";
import axios from "axios";
import NavBar from "./NavBar";
import ArticleDetail from "./ArticleDetail";

const API_BASE = "http://localhost:5000";

const ArticlePage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [article, setArticle] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    axios.get(`${API_BASE}/articles/${id}`)
      .then((res) => setArticle(res.data))
      .catch(() => setError("Article not found"));
  }, [id]);

  return (
    <div className="dashboard">
      <NavBar />
      <div className="article-page__back">
        <button className="navbar__back-btn" onClick={() => navigate(-1)}>
          <ArrowLeft size={14} /> Back
        </button>
      </div>
      {error && <p className="article-list__empty">{error}</p>}
      {article && <ArticleDetail article={article} />}
    </div>
  );
};

export default ArticlePage;
