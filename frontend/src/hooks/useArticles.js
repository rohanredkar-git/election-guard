import { useState, useEffect } from "react";
import axios from "axios";

const useArticles = () => {
  const [inputValue, setInputValue] = useState("");
  const [query, setQuery] = useState("");
  const [country, setCountry] = useState([]);
  const [scoreRange, setScoreRange] = useState([0, 100]);
  const [nProvider, setNProvider] = useState([]);
  const [filterVersion, setFilterVersion] = useState(0);
  const [sort, setSort] = useState("newest");
  const applyFilter = () => setFilterVersion((v) => v + 1);

  const [countries, setCountries] = useState(["all"]);
  const [nProviders, setNProviders] = useState(["all"]);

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

  useEffect(() => {
    const getFilterOptions = async () => {
      const outletRes = await axios.get("http://localhost:5000/outlets");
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