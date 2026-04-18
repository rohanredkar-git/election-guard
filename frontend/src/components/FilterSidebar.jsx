import MultiCheckboxList from "./MultiCheckboxList";
import { COUNTRY_NAMES } from "../utils/countryNames";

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

export default FilterSidebar;