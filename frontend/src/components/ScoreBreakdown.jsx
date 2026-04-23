/**
 * Renders a labelled scoring bar for a single breakdown dimension.
 * 
 * @param {string} label  - Name of dimension
 * @param {number} value  - Score value (0–100)
 * @param {number} weight - Weighting of this dimension (%)
 */
const BreakdownBar = ({ label, value, weight }) => (
  <div className="breakdown__row">
    <span className="breakdown__row-label">
      <span className="breakdown__row-weight">{weight}%</span>
      <span className="breakdown__row-name">{label}</span>
    </span>
    <div className="breakdown__bar-track">
      <div
        className="breakdown__bar-fill"
        style={{
          width: `${value}%`,
          background: `hsl(${value * 1.2}, 80%, 45%)`,
        }}
      />
    </div>
    <span className="breakdown__row-value" style={{ color: "white" }}>{value}</span>
  </div>
);

const Section = ({ title, children }) => (
  <div className="breakdown__section">
    <h3 className="breakdown__section-title">{title}</h3>
    {children}
  </div>
);

/**
 * Renders a list of string tags
 * @param {string[]} items - List of tag strings to display 
 */
const TagList = ({ items }) =>
  items && items.length > 0 ? (
    <div className="breakdown__tags">
      {items.map((item, i) => (
        <span key={i} className="breakdown__tag">{item}</span>
      ))}
    </div>
  ) : (
    <span className="breakdown__empty">None detected</span>
  );

// Renders a single key-value row, formatting numbers as percentages.
const ScoreRow = ({ label, value }) => (
  <div className="breakdown__kv-row">
    <span className="breakdown__kv-label">{label}</span>
    <span className="breakdown__kv-value" style={{ color: "white" }}>
      {typeof value === "number" ? `${value.toFixed(0)}%` : value}
    </span>
  </div>
);

/**
 * Breakdown dimensions with their display labels and score weightings.
 * Defined outside the component to avoid recreation on each render.
 */
const BREAKDOWN_DIMENSIONS = [
  { key: "integrity", label: "Source Integrity",      weight: 40 },
  { key: "sentiment", label: "Non-Neutral Sentiment", weight: 30 },
  { key: "intent",    label: "Intent Clarity",        weight: 20 },
  { key: "emotional", label: "Emotional Tone",        weight: 10 },
  // { key: "style",     label: "Writing Style",         weight: 5  },
];

/**
 * ScoreBreakdown renders the full NLP analysis output for an article.
 * It is broken down into at most six sections: 
 * 1. Score breakdown
 * 2. Emotional model
 * 3. Topic model
 * 4. Entity model
 * 5. Linguistic markers
 * 6. Detected signals
 * 
 * @param {Object} outputs - The article's NLP score outputs object
 */
const ScoreBreakdown = ({ outputs }) => {
  const { breakdown, evidence, signals } = outputs;

  return (
    <div className="breakdown">
      {/* Weighted score breakdown bars */}
      {breakdown && (
        <Section title="Score Breakdown">
          {BREAKDOWN_DIMENSIONS.map(({ key, label, weight }) => (
            <BreakdownBar
              key={key}
              label={label}
              weight={weight}
              value={100 - (breakdown[key] ?? 0)}
            />
          ))}
        </Section>
      )}

      {/* [1] Emotional model — score per detected emotion */}
      {evidence?.emotions && Object.keys(evidence.emotions).length > 0 && (
        <Section title="[1] Top 3 Non-Neutral Emotions">
          {Object.entries(evidence.emotions).map(([emotion, val]) => (
            <ScoreRow key={emotion} label={emotion} value={val[0]} />
          ))}
        </Section>
      )}

      {/* [2] Topic model — score per detected topic */}
      {evidence?.topics && Object.keys(evidence.topics).length > 0 && (
        <Section title="[2] Use of Information">
          {Object.entries(evidence.topics).map(([topic, val]) => (
            <ScoreRow key={topic} label={topic} value={val} />
          ))}
        </Section>
      )}

      {/* [3] Entity model — list of all detected named entities */}
      {evidence?.entities && Object.keys(evidence.entities).length > 0 && (
        <Section title="[3] Sources">
          <TagList items={Object.keys(evidence.entities).map((k) => k.charAt(0).toUpperCase() + k.slice(1))} />
        </Section>
      )}

      {/* [4] Linguistic markers — flagged words grouped by category */}
      {evidence?.linguistic && Object.keys(evidence.linguistic).length > 0 && (
        <Section title="[4] Linguistic Markers">
          {Object.entries(evidence.linguistic).map(([category, words]) => (
            <div key={category} className="breakdown__entity-row-linguistic">
              <span className="breakdown__entity-type">{category}</span>
              <TagList items={words} />
            </div>
          ))}
        </Section>
      )}

      {signals && signals.length > 0 && (
        <Section title="[5] Detected Signals">
          <ul className="breakdown__signals">
            {signals.map((signal, i) => (
              <li key={i} className="breakdown__signal-item">
                {typeof signal === "string" ? signal : JSON.stringify(signal)}
              </li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
};

export default ScoreBreakdown;