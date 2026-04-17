import { useState, useEffect } from "react";
import axios from "axios";

const API_BASE = "http://localhost:5000";

// Maps country_codes to their full names
const COUNTRY_NAMES = {
gb: "United Kingdom",
in: "India",
fr: "France",
de: "Germany",
us: "United States",
au: "Australia",
ca: "Canada",
sg: "Singapore"
};

/**
 * useArticles is a custom hook that manages all states related article filtering, searching and sorting 
 * for the dashboard. It also fetches the available filter options (countries and new provider) from the API 
 * on mount
 * @returns {Object} Article filter state and handlers
 */
const useArticles = () => {
  const [inputValue, setInputValue] = useState("");
  const [query, setQuery] = useState("");
  const [country, setCountry] = useState([]);
  const [scoreRange, setScoreRange] = useState([0, 100]);
  const [nProvider, setNProvider] = useState([]);
  const [filterVersion, setFilterVersion] = useState(0);
  const [sort, setSort] = useState("newest");

  const [countries, setCountries] = useState(["all"]);
  const [nProviders, setNProviders] = useState(["all"]);

  // Increment filter version to signal that filters have changed
  const applyFilter = () => setFilterVersion((v) => v + 1);

  // Fetch available country and news provider options on mount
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

  const handleKeyDown = (e) => {
    if (e.key === "Enter") setQuery(inputValue);
    if (e.key === "Escape") setInputValue("");
  };

  return {
    inputValue, setInputValue, handleKeyDown,
    query, setQuery,
    country, setCountry,
    countries, nProviders,
    scoreRange, setScoreRange,
    filterVersion, applyFilter,
    nProvider, setNProvider,
    sort, setSort, COUNTRY_NAMES
  };
};

export default useArticles;