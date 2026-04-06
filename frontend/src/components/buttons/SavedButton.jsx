import React from "react";
import { useNavigate } from "react-router";

const SavedButton = () => {
  const navigate = useNavigate();

  return (
    <button className="saved-btn" onClick={() => navigate("/saved")}>
      Saved
    </button>
  );
};

export default SavedButton;
