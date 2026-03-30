import React from "react";
import { ArrowLeft } from "lucide-react";
import SearchBar from "./SearchBar";

const NavBar = ({ onBack, inputValue, setInputValue, handleKeyDown }) => (
  <div className="navbar">
    <div className="navbar__left">
      {onBack ? (
        <button className="navbar__back-btn" onClick={onBack}>
          <ArrowLeft size={14} /> Back
        </button>
      ) : (
        <span className="navbar__brand">ElectionGuard</span>
      )}
    </div>
    <SearchBar value={inputValue} onChange={setInputValue} onKeyDown={handleKeyDown} />
  </div>
);

export default NavBar;