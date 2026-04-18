import React, { useEffect, useState } from "react";
import axios from "axios";
import MultiCheckboxList from "./MultiCheckboxList";
import { COUNTRY_NAMES } from "../utils/countryNames";
import ScoreBadge from "./ScoreBadge";

const API_BASE = "http://localhost:5000";

/**
 * FilterSidebar is a component on the DashboardPage that allows the user to filter articles displayed
 * on the dashboard by country, news provider and score.
 */
const FilterSidebar = ({
  country, setCountry,
  nProvider, setNProvider,
  nProviders, countries,
  scoreRange, setScoreRange,
  onApplyFilter
}) => (
  <aside className="sidebar">
    <p className="sidebar__heading">Filters</p>

    <div className="sidebar__group">
      <label className="sidebar__label">Country</label>
      <MultiCheckboxList options={countries
      .filter((c) => c !== "all")
      .map((c) => ({ value: c, label: COUNTRY_NAMES[c] ?? c }))} selected={country} onChange={setCountry} />
    </div>

    <div className="sidebar__group">
      <label className="sidebar__label">News Provider</label>
      <MultiCheckboxList options={nProviders
      .filter((c) => c !== "all")
      .map((c) => ({ value: c, label: c }))} selected={nProvider} onChange={setNProvider} />
    </div>

    <div>
      <label className="sidebar__label">Bias Score</label>
      <div className="sidebar__score-range">
        <input
          type="number" min="0" max="100"
          className="sidebar__number"
          value={scoreRange[0]}
          onChange={(e) => {
            const val = Math.min(parseInt(e.target.value) || 0, scoreRange[1]);
            setScoreRange([val, scoreRange[1]]);
          }}
  onApplyFilter,
  COUNTRY_NAMES,
}) => {
  const [outletStats, setOutletStats] = useState({});

  // Fetch avg scores keyed by outlet name for easy lookup
  useEffect(() => {
    axios.get(`${API_BASE}/outlets/stats`)
      .then((res) => {
        const map = {};
        res.data.forEach((o) => { map[o.name] = o.avg_score; });
        setOutletStats(map);
      })
      .catch(() => {});
  }, []);

  return (
    <aside className="sidebar">
      <p className="sidebar__heading">Filters</p>

      <div className="sidebar__group">
        <label className="sidebar__label">Country</label>
        <MultiCheckboxList
          options={countries}
          selected={country}
          onChange={setCountry}
          renderLabel={(code) => COUNTRY_NAMES[code] || code}
        />
      </div>

      <div className="sidebar__group">
        <label className="sidebar__label">News Provider</label>
        <MultiCheckboxList
          options={nProviders}
          selected={nProvider}
          onChange={setNProvider}
          // 👇 render provider name + avg score badge inline
          renderLabel={(name) => (
            <span className="sidebar__provider-row">
              <span>{name}</span>
              {outletStats[name] !== undefined && (
                <ScoreBadge score={Math.round(outletStats[name])} size="xs" />
              )}
            </span>
          )}
        />
      </div>

      <div>
        <label className="sidebar__label">Bias Score</label>
        <div className="sidebar__score-range">
          <input
            type="number" min="0" max="100"
            className="sidebar__number"
            value={scoreRange[0]}
            onChange={(e) => {
              const val = Math.min(parseInt(e.target.value) || 0, scoreRange[1]);
              setScoreRange([val, scoreRange[1]]);
            }}
          />
          <span className="sidebar__range-separator">–</span>
          <input
            type="number" min="0" max="100"
            className="sidebar__number"
            value={scoreRange[1]}
            onChange={(e) => {
              const val = Math.max(parseInt(e.target.value) || 0, scoreRange[0]);
              setScoreRange([scoreRange[0], val]);
            }}
          />
        </div>
        <button className="sidebar__apply-btn" onClick={onApplyFilter}>
          Apply Filter
        </button>
      </div>
    </aside>
  );
};

export default FilterSidebar;