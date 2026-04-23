import { scoreColor, scoreLabel } from "../scoreHelpers";

describe("scoreLabel", () => {
  test("returns LOW for scores 0–20", () => {
    expect(scoreLabel(0)).toBe("LOW");
    expect(scoreLabel(20)).toBe("LOW");
  });

  test("returns MEDIUM for scores 21–40", () => {
    expect(scoreLabel(21)).toBe("MEDIUM");
    expect(scoreLabel(40)).toBe("MEDIUM");
  });

  test("returns HIGH for scores 41–60", () => {
    expect(scoreLabel(41)).toBe("HIGH");
    expect(scoreLabel(60)).toBe("HIGH");
  });

  test("returns CRITICAL for scores above 60", () => {
    expect(scoreLabel(61)).toBe("CRITICAL");
    expect(scoreLabel(100)).toBe("CRITICAL");
  });
});

describe("scoreColor", () => {
  test("returns pure green at score 0", () => {
    expect(scoreColor(0)).toBe("rgb(34,197,94)");
  });

  test("returns pure yellow at score 33", () => {
    expect(scoreColor(33)).toBe("rgb(234,179,8)");
  });

  test("returns pure orange at score 66", () => {
    expect(scoreColor(66)).toBe("rgb(249,115,22)");
  });

  test("returns pure red at score 100", () => {
    expect(scoreColor(100)).toBe("rgb(239,68,68)");
  });

  test("interpolates correctly between green and yellow", () => {
    // At score 16.5 (halfway between 0 and 33), r should be midway between 0x22 and 0xea
    const color = scoreColor(16.5);
    expect(color).toMatch(/^rgb\(\d+,\d+,\d+\)$/);
    const [r] = color.match(/\d+/g).map(Number);
    expect(r).toBeGreaterThan(34);
    expect(r).toBeLessThan(234);
  });

  test("returns a valid rgb() string for all integer scores 0–100", () => {
    for (let s = 0; s <= 100; s++) {
      expect(scoreColor(s)).toMatch(/^rgb\(\d+,\d+,\d+\)$/);
    }
  });
});
