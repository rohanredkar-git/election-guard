import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router";
import axios from "axios";
import ArticleCard from "../ArticleCard";

jest.mock("axios");

const mockNavigate = jest.fn();
jest.mock("react-router", () => ({
  ...jest.requireActual("react-router"),
  useNavigate: () => mockNavigate,
}));

const article = {
  id: 1,
  title: "Test Headline",
  content: "This is the article body text.",
  nProvider: "BBC",
  score: { score: 55 },
  date: "2024-01-15T10:00:00Z",
};

const renderCard = (props = {}) =>
  render(
    <BrowserRouter>
      <ArticleCard article={article} {...props} />
    </BrowserRouter>
  );

describe("ArticleCard", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.setItem("token", "test-token");
  });

  test("renders headline, provider, and content preview", () => {
    renderCard();
    expect(screen.getByText("Test Headline")).toBeInTheDocument();
    expect(screen.getByText("BBC")).toBeInTheDocument();
    expect(screen.getByText(/This is the article body text/)).toBeInTheDocument();
  });

  test("renders date formatted as locale string", () => {
    renderCard();
    const formatted = new Date("2024-01-15T10:00:00Z").toLocaleString();
    expect(screen.getByText(formatted)).toBeInTheDocument();
  });

  test("clicking the card navigates to the article detail page", () => {
    renderCard();
    fireEvent.click(screen.getByRole("article"));
    expect(mockNavigate).toHaveBeenCalledWith("/articles/1");
  });

  test("bookmark button shows 'Save article' aria-label when not bookmarked", () => {
    renderCard({ initialBookmarked: false });
    expect(screen.getByLabelText("Save article")).toBeInTheDocument();
  });

  test("bookmark button shows 'Remove bookmark' aria-label when bookmarked", () => {
    renderCard({ initialBookmarked: true });
    expect(screen.getByLabelText("Remove bookmark")).toBeInTheDocument();
  });

  test("toggling bookmark calls API and flips aria-label (happy path)", async () => {
    axios.put.mockResolvedValueOnce({});
    renderCard({ initialBookmarked: false });

    fireEvent.click(screen.getByLabelText("Save article"));

    await waitFor(() => {
      expect(axios.put).toHaveBeenCalledWith(
        "http://localhost:5000/articles/1/bookmark",
        null,
        expect.objectContaining({ params: { on: true } })
      );
      expect(screen.getByLabelText("Remove bookmark")).toBeInTheDocument();
    });
  });

  test("bookmark state does not change when API call fails (sad path)", async () => {
    axios.put.mockRejectedValueOnce(new Error("Network error"));
    renderCard({ initialBookmarked: false });

    fireEvent.click(screen.getByLabelText("Save article"));

    await waitFor(() => {
      expect(axios.put).toHaveBeenCalled();
    });

    // Label should remain unchanged after failure
    expect(screen.getByLabelText("Save article")).toBeInTheDocument();
  });

  test("fires onBookmarkChange callback after successful bookmark", async () => {
    axios.put.mockResolvedValueOnce({});
    const onBookmarkChange = jest.fn();
    renderCard({ initialBookmarked: false, onBookmarkChange });

    fireEvent.click(screen.getByLabelText("Save article"));

    await waitFor(() => {
      expect(onBookmarkChange).toHaveBeenCalledWith(1, true);
    });
  });

  test("clicking bookmark does not navigate to article detail", async () => {
    axios.put.mockResolvedValueOnce({});
    renderCard();

    fireEvent.click(screen.getByLabelText("Save article"));

    await waitFor(() => expect(axios.put).toHaveBeenCalled());
    expect(mockNavigate).not.toHaveBeenCalled();
  });
});
