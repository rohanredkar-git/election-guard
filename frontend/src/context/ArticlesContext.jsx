import { createContext, useContext, useState, useEffect } from "react";
import axios from "axios";

const API_BASE = "http://localhost:5000";

export const COUNTRY_NAMES = {
  gb: "United Kingdom",
  in: "India",
  fr: "France",
  de: "Germany",
  us: "United States",
  au: "Australia",
  ca: "Canada",
  sg: "Singapore",
};

const ArticlesContext = createContext(null);

/**
 * ArticlesProvider is a context provider that manages all state related to article filtering, searching,
 * sorting and pagination for the dashboard. It persists this state across route changes so that filter
 * and page state is preserved when navigating to an article and back.
 * It also fetches the available filter options (countries and news providers) from the API on mount.
 */
export const ArticlesProvider = ({ children }) => {
  const [inputValue, setInputValue] = useState("");
  const [query, setQuery] = useState("");
  const [country, setCountry] = useState([]);
  const [scoreRange, setScoreRange] = useState([0, 100]);
  const [nProvider, setNProvider] = useState([]);
  const [filterVersion, setFilterVersion] = useState(0);
  const [sort, setSort] = useState("newest");
  const [currentPage, setCurrentPage] = useState(1);

  const [countries, setCountries] = useState(["all"]);
  const [nProviders, setNProviders] = useState(["all"]);

  const applyFilter = () => {
    setCurrentPage(1);
    setFilterVersion((v) => v + 1);
  };

  const handleSetSort = (value) => {
    setSort(value);
    setCurrentPage(1);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") {
      setQuery(inputValue);
      setCurrentPage(1);
    }
    if (e.key === "Escape") setInputValue("");
  };

  useEffect(() => {
    const getFilterOptions = async () => {
      const outletRes = await axios.get(`${API_BASE}/outlets`);
      const countries_set = new Set();
      const news_prov_set = new Set();
      outletRes.data.forEach((element) => {
        countries_set.add(element.country);
        news_prov_set.add(element.name);
      });
      setCountries(["all", ...countries_set]);
      setNProviders(["all", ...news_prov_set]);
    };
    getFilterOptions();
  }, []);

  return (
    <ArticlesContext.Provider value={{
      inputValue, setInputValue, handleKeyDown,
      query,
      country, setCountry,
      countries,
      nProvider, setNProvider,
      nProviders,
      scoreRange, setScoreRange,
      filterVersion, applyFilter,
      sort, setSort: handleSetSort,
      currentPage, setCurrentPage,
      COUNTRY_NAMES,
    }}>
      {children}
    </ArticlesContext.Provider>
  );
};

export const useArticlesContext = () => useContext(ArticlesContext);
