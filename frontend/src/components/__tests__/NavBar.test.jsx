import { render, screen, fireEvent } from "@testing-library/react";
import { BrowserRouter } from "react-router";
import NavBar from "../NavBar";

const mockNavigate = jest.fn();
jest.mock("react-router", () => ({
  ...jest.requireActual("react-router"),
  useNavigate: () => mockNavigate,
}));

const renderNavBar = (props = {}) =>
  render(
    <BrowserRouter>
      <NavBar {...props} />
    </BrowserRouter>
  );

describe("NavBar", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
  });

  test("renders brand name when no onBack prop is provided", () => {
    renderNavBar();
    expect(screen.getByText("ElectionGuard")).toBeInTheDocument();
  });

  test("clicking brand navigates to home", () => {
    renderNavBar();
    fireEvent.click(screen.getByText("ElectionGuard"));
    expect(mockNavigate).toHaveBeenCalledWith("/");
  });

  test("renders Back button when onBack prop is provided", () => {
    const onBack = jest.fn();
    renderNavBar({ onBack });
    expect(screen.getByRole("button", { name: /back/i })).toBeInTheDocument();
    expect(screen.queryByText("ElectionGuard")).not.toBeInTheDocument();
  });

  test("clicking Back button calls onBack", () => {
    const onBack = jest.fn();
    renderNavBar({ onBack });
    fireEvent.click(screen.getByRole("button", { name: /back/i }));
    expect(onBack).toHaveBeenCalledTimes(1);
  });

  test("renders SearchBar when inputValue prop is provided", () => {
    renderNavBar({ inputValue: "", setInputValue: jest.fn() });
    expect(screen.getByPlaceholderText(/search articles/i)).toBeInTheDocument();
  });

  test("does not render SearchBar when inputValue prop is absent", () => {
    renderNavBar();
    expect(screen.queryByPlaceholderText(/search articles/i)).not.toBeInTheDocument();
  });

  test("renders Logout button when user is logged in", () => {
    localStorage.setItem("token", "test-token");
    renderNavBar();
    expect(screen.getByRole("button", { name: /logout/i })).toBeInTheDocument();
  });

  test("does not render Logout button when user is not logged in", () => {
    renderNavBar();
    expect(screen.queryByRole("button", { name: /logout/i })).not.toBeInTheDocument();
  });

  test("clicking Logout clears token and navigates to /login", () => {
    localStorage.setItem("token", "test-token");
    renderNavBar();
    fireEvent.click(screen.getByRole("button", { name: /logout/i }));
    expect(localStorage.getItem("token")).toBeNull();
    expect(mockNavigate).toHaveBeenCalledWith("/login");
  });
});
