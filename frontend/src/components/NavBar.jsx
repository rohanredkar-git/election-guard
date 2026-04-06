import React from "react";
import { ArrowLeft } from "lucide-react";
import { useNavigate } from "react-router";
import SearchBar from "./SearchBar";
import LogoutButton from "./buttons/LogoutButton";
import SavedButton from "./buttons/SavedButton";

const NavBar = ({ onBack, inputValue, setInputValue, handleKeyDown }) => {
  const navigate = useNavigate();
  const isLoggedIn = !!localStorage.getItem("token");

  return (
    <div className="navbar">
      <div className="navbar__left">
        {onBack ? (
          <button className="navbar__back-btn" onClick={onBack}>
            <ArrowLeft size={14} /> Back
          </button>
        ) : (
          <span className="navbar__brand" onClick={() => navigate("/")} style={{ cursor: "pointer" }}>ElectionGuard</span>
        )}
      </div>
      {inputValue !== undefined && <SearchBar value={inputValue} onChange={setInputValue} onKeyDown={handleKeyDown} />}
      {isLoggedIn && (
        <div className="navbar__actions">
          <SavedButton />
          <LogoutButton />
        </div>
      )}
    </div>
  );
};

export default NavBar;
