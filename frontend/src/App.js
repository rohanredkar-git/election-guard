import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router";
import "./App.css";

import LoginPage from "./components/LoginPage";
import DashboardPage from "./components/DashboardPage";
import SavedPage from "./components/SavedPage";
import ArticlePage from "./components/ArticlePage";
import { ArticlesProvider } from "./context/ArticlesContext";

// Private route element to ensure a user is logged in in order to view certain pages (e.g. Dashboard)
const PrivateRoute = ({ element }) => {
  return localStorage.getItem("token") ? element : <Navigate to="/login" replace />;
};

const App = () => {
  return (
    <BrowserRouter>
      <ArticlesProvider>
        <Routes>
          <Route path="/" element={<PrivateRoute element={<DashboardPage />} />} />
          <Route path="/saved" element={<PrivateRoute element={<SavedPage />} />} />
          <Route path="/articles/:id" element={<PrivateRoute element={<ArticlePage />} />} />
          <Route path="/login" element={<LoginPage />} />
        </Routes>
      </ArticlesProvider>
    </BrowserRouter>
  );
};

export default App;
