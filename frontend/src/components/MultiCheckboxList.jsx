const MultiCheckboxList = ({ options, selected, onChange, renderLabel }) => {
  const toggle = (value) => {
    const next = selected.includes(value)
      ? selected.filter((v) => v !== value)
      : [...selected, value];
    onChange(next);
  };

  return (
    <div className="sidebar__checkbox-list">
      <label className="sidebar__checkbox-item">
        <input type="checkbox" checked={selected.length === 0} onChange={() => onChange([])} />
        <span>All</span>
      </label>
      {options.filter((o) => o !== "all").map((o) => (
        <label key={o} className="sidebar__checkbox-item">
          <input type="checkbox" checked={selected.includes(o)} onChange={() => toggle(o)} />
          <span>{renderLabel ? renderLabel(o) : o}</span>
        </label>
      ))}
    </div>
  );
};

export default MultiCheckboxList;