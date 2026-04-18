import { useState, useEffect } from "react";
import { scoreColor, scoreLabel } from "../utils/scoreHelpers";

/** Diameter in pixels for each named size variant. */
const SIZES = { xs: 50, sm: 80, md: 110, lg: 140 };

/** Font sizes for the score number at each size variant. */
const FONT_SIZES = { sm: "1.1rem", md: "1.5rem", lg: "2rem" };

/** Font sizes for the score label at each size variant. */
const LABEL_SIZES = { xs: "0.35rem", sm: "0.55rem", md: "0.65rem", lg: "0.8rem" };

/** The angle (degrees) at which the arc starts. */
const START_ANGLE = 150;

/** The total sweep of the arc in degrees (out of 360). */
const TOTAL_ANGLE = 240;

const toRad = (deg) => (deg * Math.PI) / 180;

/**
 * ScoreBadge displays an animated circular arc gauge representing
 * an article's overall bias score (0–100).
 * The arc colour interpolates from green → yellow → orange → red.
 *
 * @param {number} score       - Bias score between 0 and 100
 * @param {"sm"|"md"|"lg"} size - Visual size variant (default: "md")
 */
const ScoreBadge = ({ score, size = "md" }) => {
  const color = scoreColor(score);
  const [animatedScore, setAnimatedScore] = useState(0);

  // Animate the arc fill from 0 to the target score on mount or score change
  useEffect(() => {
    setAnimatedScore(0);
    const raf = requestAnimationFrame(() => {
      setTimeout(() => setAnimatedScore(score), 50);
    });
    return () => cancelAnimationFrame(raf);
  }, [score]);

  // Derive arc geometry from the chosen size variant
  const diameter = SIZES[size] ?? SIZES.md;
  const strokeWidth = diameter * 0.09;
  const radius = (diameter - strokeWidth) / 2;
  const cx = diameter / 2;
  const cy = diameter / 2;

  /**
   * Builds an SVG arc path string.
   *
   * @param {number} start - Start angle in degrees
   * @param {number} sweep - Sweep angle in degrees
   * @returns {string} SVG path `d` attribute
   */
  const arcPath = (start, sweep) => {
    const end = start + sweep;
    const x1 = cx + radius * Math.cos(toRad(start));
    const y1 = cy + radius * Math.sin(toRad(start));
    const x2 = cx + radius * Math.cos(toRad(end));
    const y2 = cy + radius * Math.sin(toRad(end));
    const large = sweep > 180 ? 1 : 0;
    return `M ${x1} ${y1} A ${radius} ${radius} 0 ${large} 1 ${x2} ${y2}`;
  };

  // Total pixel length of the full arc, used to drive stroke-dasharray animation
  const fullArcLength = (TOTAL_ANGLE / 360) * 2 * Math.PI * radius;
  const fillLength = (animatedScore / 100) * fullArcLength;

  return (
    <div
      className="score-badge"
      style={{ position: "relative", display: "inline-flex", flexDirection: "column", alignItems: "center" }}
    >
      <svg width={diameter} height={diameter} style={{ display: "block", overflow: "visible" }}>

        {/* Background track arc */}
        <path
          d={arcPath(START_ANGLE, TOTAL_ANGLE)}
          fill="none"
          stroke="var(--score-track, #e5e7eb)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />

        {/* Animated fill arc */}
        {score > 0 && (
          <path
            d={arcPath(START_ANGLE, TOTAL_ANGLE)}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={`${fillLength} ${fullArcLength}`}
            strokeDashoffset="0"
            style={{ transition: "stroke-dasharray 0.9s cubic-bezier(0.33, 1, 0.68, 1)" }}
          />
        )}

        {/* Numeric score */}
        <text
          x={cx} y={cy - diameter * 0.04}
          textAnchor="middle" dominantBaseline="middle"
          fill={color} fontSize={FONT_SIZES[size]}
          fontWeight="700" fontFamily="inherit"
        >
          {score}
        </text>

        {/* Risk label (LOW / MEDIUM / HIGH / CRITICAL) */}
        <text
          x={cx} y={cy + diameter * 0.18}
          textAnchor="middle" dominantBaseline="middle"
          fill={color} fontSize={LABEL_SIZES[size]}
          fontWeight="500" fontFamily="inherit" letterSpacing="0.05em"
        >
          {scoreLabel(score)}
        </text>
      </svg>
    </div>
  );
};

export default ScoreBadge;