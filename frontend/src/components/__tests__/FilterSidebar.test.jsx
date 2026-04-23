import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import axios from "axios";
import FilterSidebar from "../FilterSidebar";

jest.mock("axios");

const COUNTRY_NAMES = { AU: "Australia", US: "United States" };

const defaultProps = {
  country: [],
  setCountry: jest.fn(),
  nProvider: [],
  setNProvider: jest.fn(),
  nProviders: ["BBC", "CNN"],
  countries: ["AU", "US"],
  scoreRange: [0, 100],
  setScoreRange: jest.fn(),
  onApplyFilter: jest.fn(),
  COUNTRY_NAMES,
};

const renderSidebar = (props = {}) =>
  render(<FilterSidebar {...defaultProps} {...props} />);

describe("FilterSidebar", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    axios.get.mockResolvedValue({ data: [] });
  });

  test("renders Filters heading and section labels", () => {
    renderSidebar();
    expect(screen.getByText("Filters")).toBeInTheDocument();
    expect(screen.getByText("Country")).toBeInTheDocument();
    expect(screen.getByText("News Provider")).toBeInTheDocument();
    expect(screen.getByText("Bias Score")).toBeInTheDocument();
  });

  test("renders country options using COUNTRY_NAMES map", () => {
    renderSidebar();
    expect(screen.getByText("Australia")).toBeInTheDocument();
    expect(screen.getByText("United States")).toBeInTheDocument();
  });

  test("renders news provider options", () => {
    renderSidebar();
    expect(screen.getByText("BBC")).toBeInTheDocument();
    expect(screen.getByText("CNN")).toBeInTheDocument();
  });

  test("renders score range inputs with correct values", () => {
    renderSidebar({ scoreRange: [10, 80] });
    const inputs = screen.getAllByRole("spinbutton");
    expect(inputs[0]).toHaveValue(10);
    expect(inputs[1]).toHaveValue(80);
  });

  test("Apply Filter button calls onApplyFilter", () => {
    const onApplyFilter = jest.fn();
    renderSidebar({ onApplyFilter });
    fireEvent.click(screen.getByRole("button", { name: /apply filter/i }));
    expect(onApplyFilter).toHaveBeenCalledTimes(1);
  });

  test("min score input clamps to max when user enters higher value", () => {
    const setScoreRange = jest.fn();
    renderSidebar({ scoreRange: [0, 50], setScoreRange });
    const [minInput] = screen.getAllByRole("spinbutton");
    fireEvent.change(minInput, { target: { value: "80" } });
    // value exceeds max (50), so should clamp to 50
    expect(setScoreRange).toHaveBeenCalledWith([50, 50]);
  });

  test("max score input clamps to min when user enters lower value", () => {
    const setScoreRange = jest.fn();
    renderSidebar({ scoreRange: [30, 100], setScoreRange });
    const inputs = screen.getAllByRole("spinbutton");
    fireEvent.change(inputs[1], { target: { value: "10" } });
    // value is below min (30), so should clamp to 30
    expect(setScoreRange).toHaveBeenCalledWith([30, 30]);
  });

  test("fetches outlet stats on mount and displays avg score", async () => {
    axios.get.mockResolvedValueOnce({
      data: [{ name: "BBC", avg_score: 72 }],
    });
    renderSidebar();
    await waitFor(() => {
      expect(axios.get).toHaveBeenCalledWith(
        "http://localhost:5000/outlets/stats"
      );
    });
    await waitFor(() => {
      expect(screen.getByText("72")).toBeInTheDocument();
    });
  });

  test("renders without crashing when outlet stats fetch fails (sad path)", async () => {
    axios.get.mockRejectedValueOnce(new Error("Network error"));
    renderSidebar();
    await waitFor(() => expect(axios.get).toHaveBeenCalled());
    // Component should still render normally
    expect(screen.getByText("Filters")).toBeInTheDocument();
  });
});
