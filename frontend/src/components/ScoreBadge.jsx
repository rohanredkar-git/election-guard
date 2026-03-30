import React from "react";
import { scoreColor, scoreLabel } from "../utils/scoreHelpers";

const ScoreBadge = ({ score, size = "md" }) => {
  const color = scoreColor(score);
  const [animatedScore, setAnimatedScore] = React.useState(0);

  React.useEffect(() => {
    setAnimatedScore(0);
    const raf = requestAnimationFrame(() => {
      setTimeout(() => setAnimatedScore(score), 50);
    });
    return () => cancelAnimationFrame(raf);
  }, [score]);

  const sizes = { sm: 80, md: 110, lg: 140 };
  const diameter = sizes[size] ?? 110;
  const strokeWidth = diameter * 0.09;
  const radius = (diameter - strokeWidth) / 2;
  const cx = diameter / 2;
  const cy = diameter / 2;

  const startAngle = 150;
  const totalAngle = 240;

  const toRad = (deg) => (deg * Math.PI) / 180;
  const arcPath = (start, sweep) => {
    const end = start + sweep;
    const x1 = cx + radius * Math.cos(toRad(start));
    const y1 = cy + radius * Math.sin(toRad(start));
    const x2 = cx + radius * Math.cos(toRad(end));
    const y2 = cy + radius * Math.sin(toRad(end));
    const large = sweep > 180 ? 1 : 0;
    return `M ${x1} ${y1} A ${radius} ${radius} 0 ${large} 1 ${x2} ${y2}`;
  };

  const fullArcLength = (totalAngle / 360) * 2 * Math.PI * radius;
  const fillLength = (animatedScore / 100) * fullArcLength;

  const fontSizes = { sm: "1.1rem", md: "1.5rem", lg: "2rem" };
  const labelSizes = { sm: "0.55rem", md: "0.65rem", lg: "0.8rem" };

  return (
    <div
      className="score-badge"
      style={{ position: "relative", display: "inline-flex", flexDirection: "column", alignItems: "center" }}
    >
      <svg width={diameter} height={diameter} style={{ display: "block", overflow: "visible" }}>
        <path
          d={arcPath(startAngle, totalAngle)}
          fill="none"
          stroke="var(--score-track, #e5e7eb)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        {score > 0 && (
          <path
            d={arcPath(startAngle, totalAngle)}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={`${fillLength} ${fullArcLength}`}
            strokeDashoffset="0"
            style={{ transition: "stroke-dasharray 0.9s cubic-bezier(0.33, 1, 0.68, 1)" }}
          />
        )}
        <text
          x={cx} y={cy - diameter * 0.04}
          textAnchor="middle" dominantBaseline="middle"
          fill={color} fontSize={fontSizes[size]}
          fontWeight="700" fontFamily="inherit"
        >
          {score}
        </text>
        <text
          x={cx} y={cy + diameter * 0.18}
          textAnchor="middle" dominantBaseline="middle"
          fill={color} fontSize={labelSizes[size]}
          fontWeight="500" fontFamily="inherit" letterSpacing="0.05em"
        >
          {scoreLabel(score)}
        </text>
      </svg>
    </div>
  );
};

export default ScoreBadge;