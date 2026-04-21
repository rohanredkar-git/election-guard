import { render, screen } from "@testing-library/react";
import ScoreBadge from "../ScoreBadge";

// Mocking scoreColor and scoreLabel to ensure consistent tests
jest.mock("../../utils/scoreHelpers", () => ({
  scoreColor: () => "rgb(0,0,0)",
  scoreLabel: (score) => {
    if (score <= 20) return "LOW";
    if (score <= 40) return "MEDIUM";
    if (score <= 60) return "HIGH";
    return "CRITICAL";
  },
}));

describe("ScoreBadge Component", () => {
  test("renders the score number correctly", () => {
    render(<ScoreBadge score={42} />);
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  test("renders the correct risk label based on score", () => {
    const { rerender } = render(<ScoreBadge score={10} />);
    expect(screen.getByText("LOW")).toBeInTheDocument();

    rerender(<ScoreBadge score={30} />);
    expect(screen.getByText("MEDIUM")).toBeInTheDocument();

    rerender(<ScoreBadge score={50} />);
    expect(screen.getByText("HIGH")).toBeInTheDocument();

    rerender(<ScoreBadge score={80} />);
    expect(screen.getByText("CRITICAL")).toBeInTheDocument();
  });

  test("renders different sizes correctly", () => {
    const { container, rerender } = render(<ScoreBadge score={50} size="sm" />);
    let svg = container.querySelector("svg");
    expect(svg).toHaveAttribute("width", "80");
    expect(svg).toHaveAttribute("height", "80");

    rerender(<ScoreBadge score={50} size="lg" />);
    svg = container.querySelector("svg");
    expect(svg).toHaveAttribute("width", "140");
    expect(svg).toHaveAttribute("height", "140");
  });

  test("defaults to 'md' size if an invalid size is provided", () => {
    const { container } = render(<ScoreBadge score={50} size="invalid" />);
    const svg = container.querySelector("svg");
    expect(svg).toHaveAttribute("width", "110");
    expect(svg).toHaveAttribute("height", "110");
  });
});
