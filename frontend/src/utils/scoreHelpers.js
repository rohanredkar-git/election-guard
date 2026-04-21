/**
 * Colour stops for the score gradient, from green (low) to red (critical).
 * Each stop defines a score position and an RGB colour target.
 */
const COLOR_STOPS = [
  { pos: 0,   r: 0x22, g: 0xc5, b: 0x5e }, // green - low risk
  { pos: 33,  r: 0xea, g: 0xb3, b: 0x08 }, // yellow - medium risk
  { pos: 66,  r: 0xf9, g: 0x73, b: 0x16 }, // orange - high risk
  { pos: 100, r: 0xef, g: 0x44, b: 0x44 }, // red - critical risk
];

/**
 * Interpolates a colour along the score gradient for the given score.
 * Finds the two surrounding colour stops and linearly blends between them.
 *
 * @param {number} score - Bias score between 0 and 100
 * @returns {string} CSS rgb() colour string
 */
export const scoreColor = (score) => {
  // Find surrounding lo and hi stops for the given score
  let lo = COLOR_STOPS[0]
  let hi = COLOR_STOPS[1];
  for (let i = 0; i < COLOR_STOPS.length - 1; i++) {
    if (score <= COLOR_STOPS[i + 1].pos) {
      lo = COLOR_STOPS[i];
      hi = COLOR_STOPS[i + 1];
      break;
    }
  }

  // Linear interpolation factor between the two stops
  const t = (score - lo.pos) / (hi.pos - lo.pos);
  
  const r = Math.round(lo.r + t * (hi.r - lo.r));
  const g = Math.round(lo.g + t * (hi.g - lo.g));
  const b = Math.round(lo.b + t * (hi.b - lo.b));
  return `rgb(${r},${g},${b})`;
};

/**
 * Returns a risk label for a given score.
 *
 * @param {number} score - Bias score between 0 and 100
 * @returns {"LOW"|"MEDIUM"|"HIGH"|"CRITICAL"}
 */
export const scoreLabel = (score) => {
  if (score <= 20) return "LOW";
  if (score <= 40) return "MEDIUM";
  if (score <= 60) return "HIGH";
  return "CRITICAL";
};