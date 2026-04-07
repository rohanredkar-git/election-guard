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
  const [bookmarkedIds, setBookmarkedIds] = useState(new Set());
  useEffect(() => {
    const token = localStorage.getItem("token");
    const syncBookmarks = async ()=>{
      if(token){
      try{
      const res = await axios.get(`${API_BASE}/user/bookmarks`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setBookmarkedIds(new Set(res.data.map((b)=>b.id)))
    }catch(err){
      console.log("load err")
    }}
      }

    syncBookmarks();
    },[])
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
      {article && <ArticleDetail article={article}
                      initialBookmarked={bookmarkedIds.has(article.id)}
                      onBookmarkChange={(id, on) => setBookmarkedIds((prev) => {
                        const next = new Set(prev);
                        on ? next.add(id) : next.delete(id);
                        return next;
                      })} />}
    </div>
  );
};

export default ArticlePage;
