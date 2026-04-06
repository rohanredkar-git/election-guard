import React from "react";
import { Search } from "lucide-react";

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