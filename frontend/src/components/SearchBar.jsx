// import React from "react";
import { Search } from "lucide-react";

/**
 * SearchBar enables filtering articles by querying keywords that exists in articles' headline or content
 * @param {string} value        - string state input from user
 * @param {function} onChange   - function to set input state variable
 * @param {function} onKeydown  - function to set input state as the user's query, causing render of articles
 *                                displayed based on query
 */
const SearchBar = ({ value, onChange, onKeyDown }) => (
  <div className="search-bar">
    <Search size={16} color="#64748b" />
    <input
      type="text"
      className="search-bar__input"
      placeholder="Search articles…"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      onKeyDown={onKeyDown}
    />
  </div>
);

export default SearchBar;