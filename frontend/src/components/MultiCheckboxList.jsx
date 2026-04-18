import React from "react";

const MultiCheckboxList = ({ options, selected, onChange }) => {
  const toggle = (value) => {
    const next = selected.includes(value)
      ? selected.filter((v) => v !== value)
      : [...selected, value];
    onChange(next);
  };

  const allSelected = selected.length === 0;

  return (
    <div className="sidebar__checkbox-list">
      <label className="sidebar__checkbox-item">
        <input
          type="checkbox"
          checked={allSelected}
          onChange={() => onChange([])}
        />
        <span>All</span>
      </label>
      {options.map((o) => (
        <label key={o.value} className="sidebar__checkbox-item">
          <input
            type="checkbox"
            checked={selected.includes(o.value)}
            onChange={() => toggle(o.value)}
          />
          <span>{o.label}</span>
        </label>
      ))}
    </div>
  );
};

export default MultiCheckboxList;