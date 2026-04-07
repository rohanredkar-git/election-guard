import React from "react";

// const BreakdownBar = ({ label, value }) => (
//   <div className="breakdown__row">
//     <span className="breakdown__row-label">{label}</span>
//     <div className="breakdown__bar-track">
//       <div
//         className="breakdown__bar-fill"
//         style={{ width: `${value}%`, background: "white" }}
//       />
//     </div>
//     <span className="breakdown__row-value" style={{ color: "white" }}>{value}</span>
//   </div>
// );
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

const ScoreRow = ({ label, value }) => (
  <div className="breakdown__kv-row">
    <span className="breakdown__kv-label">{label}</span>
    <span className="breakdown__kv-value" style={{ color: "white" }}>
      {typeof value === "number" ? `${value.toFixed(0)}%` : value}
    </span>
  </div>
);

const ScoreBreakdown = ({ outputs }) => {
  const { breakdown, evidence, signals } = outputs;

  return (
    <div className="breakdown">
      <Section title="Score Breakdown">
        {breakdown && (
          <>
            <BreakdownBar label="Source Integrity"     value={100-breakdown.integrity  ?? 0} weight={30} />
            <BreakdownBar label="Non-Neutral Sentiment" value={100-breakdown.sentiment  ?? 0} weight={30} />
            <BreakdownBar label="Intent Clarity"        value={100-breakdown.intent     ?? 0} weight={25} />
            <BreakdownBar label="Emotional Tone"        value={100-breakdown.emotional  ?? 0} weight={10} />
            <BreakdownBar label="Writing Style"         value={100-breakdown.style      ?? 0} weight={5}  />
          </>
        )}
      </Section>

      {evidence?.emotions && Object.keys(evidence.emotions).length > 0 && (
        <Section title="[1] Emotional Model">
          {Object.entries(evidence.emotions).map(([emotion, val]) => (
            <ScoreRow key={emotion} label={emotion} value={val[0]} />
          ))}
        </Section>
      )}

      {evidence?.topics && Object.keys(evidence.topics).length > 0 && (
        <Section title="[2] Topic Model">
          {Object.entries(evidence.topics).map(([topic, val]) => (
            <ScoreRow key={topic} label={topic} value={val} />
          ))}
        </Section>
      )}

      {/* {evidence?.entities && Object.keys(evidence.entities).length > 0 && (
        <Section title="[3] Entity Model">
          {Object.entries(evidence.entities).map(([type, items]) =>
            items && items.length > 0 ? (
              <div key={type} className="breakdown__entity-row">
                <span className="breakdown__entity-type">{type}</span>
                <TagList items={items} />
              </div>
            ) : null
          )}
        </Section>
      )} */}
      {evidence?.entities && Object.keys(evidence.entities).length > 0 && (
        <Section title="[3] Entity Model">
          <TagList items={Object.keys(evidence.entities).map((k) => k.charAt(0).toUpperCase() + k.slice(1))} />
        </Section>
      )}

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