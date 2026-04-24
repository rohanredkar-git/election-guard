import { render, screen } from "@testing-library/react";
import ScoreBreakdown from "../ScoreBreakdown";

const mockOutputs = {
  breakdown: {
    integrity: 10,
    sentiment: 20,
    intent: 30,
    emotional: 40,
  },
  evidence: {
    emotions: {
      joy: [80, "happy"],
      fear: [10, "scared"],
    },
    topics: {
      Politics: 0.9,
      Health: 0.1,
    },
    entities: {
      London: {},
      Election: {},
    },
    linguistic: {
      Adverbs: ["clearly", "truly"],
    },
  },
  signals: ["Clickbait title", "Sensationalist wording"],
};

describe("ScoreBreakdown Component", () => {
  test("renders score breakdown section correctly", () => {
    render(<ScoreBreakdown outputs={mockOutputs} />);
    expect(screen.getByText("Score Breakdown")).toBeInTheDocument();
    
    // Values are calculated as 100 - breakdown[key]
    expect(screen.getByText("Source Integrity")).toBeInTheDocument();
    expect(screen.getByText("90")).toBeInTheDocument(); // 100 - 10
    
    expect(screen.getByText("Non-Neutral Sentiment")).toBeInTheDocument();
    expect(screen.getByText("80")).toBeInTheDocument(); // 100 - 20
    
    expect(screen.getByText("Intent Clarity")).toBeInTheDocument();
    expect(screen.getByText("70")).toBeInTheDocument(); // 100 - 30
    
    expect(screen.getByText("Emotional Tone")).toBeInTheDocument();
    expect(screen.getByText("60")).toBeInTheDocument(); // 100 - 40
  });

  test("renders individual models when data is present", () => {
    render(<ScoreBreakdown outputs={mockOutputs} />);
    
    expect(screen.getByText("[1] Top 3 Non-Neutral Emotions")).toBeInTheDocument();
    expect(screen.getByText("joy")).toBeInTheDocument();
    expect(screen.getByText("80%")).toBeInTheDocument();
    
    expect(screen.getByText("[2] Use of Information")).toBeInTheDocument();
    expect(screen.getByText("Politics")).toBeInTheDocument();
    expect(screen.getByText("1%")).toBeInTheDocument(); // 0.9.toFixed(0) + %
    
    expect(screen.getByText("[3] Sources")).toBeInTheDocument();
    expect(screen.getByText("London")).toBeInTheDocument();
    
    expect(screen.getByText("[4] Linguistic Markers")).toBeInTheDocument();
    expect(screen.getByText("Adverbs")).toBeInTheDocument();
    expect(screen.getByText("clearly")).toBeInTheDocument();
    
    expect(screen.getByText("[5] Detected Signals")).toBeInTheDocument();
    expect(screen.getByText("Clickbait title")).toBeInTheDocument();
  });

  test("does not render sections when data is missing", () => {
    const minimalOutputs = {
      breakdown: { integrity: 0 },
      evidence: {},
      signals: [],
    };
    render(<ScoreBreakdown outputs={minimalOutputs} />);
    
    expect(screen.queryByText("[1] Top 3 Non-Neutral Emotions")).not.toBeInTheDocument();
    expect(screen.queryByText("[2] Use of Information")).not.toBeInTheDocument();
    expect(screen.queryByText("[3] Sources")).not.toBeInTheDocument();
    expect(screen.queryByText("[4] Linguistic Markers")).not.toBeInTheDocument();
    expect(screen.queryByText("[5] Detected Signals")).not.toBeInTheDocument();
  });
});
