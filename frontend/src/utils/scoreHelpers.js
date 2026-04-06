export const scoreColor = (score) => {
  const stops = [
    { pos: 0,   r: 0x22, g: 0xc5, b: 0x5e },
    { pos: 33,  r: 0xea, g: 0xb3, b: 0x08 },
    { pos: 66,  r: 0xf9, g: 0x73, b: 0x16 },
    { pos: 100, r: 0xef, g: 0x44, b: 0x44 },
  ];

  let lo = stops[0], hi = stops[1];
  for (let i = 0; i < stops.length - 1; i++) {
    if (score <= stops[i + 1].pos) {
      lo = stops[i];
      hi = stops[i + 1];
      break;
    }
  }

  const t = (score - lo.pos) / (hi.pos - lo.pos);
  const r = Math.round(lo.r + t * (hi.r - lo.r));
  const g = Math.round(lo.g + t * (hi.g - lo.g));
  const b = Math.round(lo.b + t * (hi.b - lo.b));
  return `rgb(${r},${g},${b})`;
};

export const scoreLabel = (score) => {
  if (score <= 20) return "LOW";
  if (score <= 40) return "MEDIUM";
  if (score <= 60) return "HIGH";
  return "CRITICAL";
};