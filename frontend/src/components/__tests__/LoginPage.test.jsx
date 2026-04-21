import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router";
import axios from "axios";
import LoginPage from "../LoginPage";

// Mock axios
jest.mock("axios");

// Mock useNavigate
const mockNavigate = jest.fn();
jest.mock("react-router", () => ({
  ...jest.requireActual("react-router"),
  useNavigate: () => mockNavigate,
  Navigate: ({ to }) => <div data-testid="navigate">{to}</div>,
}));

describe("LoginPage Component", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
  });

  test("renders login form by default", () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );
    expect(screen.getByRole("heading", { name: /ElectionGuard/i })).toBeInTheDocument();
    expect(screen.getByTestId("login-submit")).toBeInTheDocument();
    expect(screen.getByLabelText(/Username/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
  });

  test("switches between login and register modes", () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    const registerTab = screen.getByTestId("register-tab");
    fireEvent.click(registerTab);

    expect(screen.getByTestId("login-submit")).toHaveTextContent(/Create account/i);
    
    const loginTab = screen.getByTestId("login-tab");
    fireEvent.click(loginTab);
    expect(screen.getByTestId("login-submit")).toHaveTextContent(/^Login$/);
  });

  test("successful login redirects to home and sets token", async () => {
    axios.post.mockResolvedValueOnce({ data: { token: "fake-token" } });

    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: "testuser" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "password123" } });
    fireEvent.click(screen.getByTestId("login-submit"));

    await waitFor(() => {
      expect(axios.post).toHaveBeenCalledWith("http://localhost:5000/auth/login", {
        username: "testuser",
        password: "password123",
      });
      expect(localStorage.getItem("token")).toBe("fake-token");
      expect(mockNavigate).toHaveBeenCalledWith("/");
    });
  });

  test("displays error message on failed login", async () => {
    axios.post.mockRejectedValueOnce({
      response: { data: "Invalid username or password" },
    });

    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: "wronguser" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "wrongpass" } });
    fireEvent.click(screen.getByTestId("login-submit"));

    await waitFor(() => {
      expect(screen.getByText("Invalid username or password")).toBeInTheDocument();
    });
  });

  test("redirects to home if already logged in", () => {
    localStorage.setItem("token", "existing-token");
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );
    expect(screen.getByTestId("navigate")).toHaveTextContent("/");
  });
});
