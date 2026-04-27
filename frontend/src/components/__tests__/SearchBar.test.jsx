import { render, screen, fireEvent } from "@testing-library/react";
import SearchBar from "../SearchBar";

describe("SearchBar", () => {
  test("renders input with placeholder", () => {
    render(<SearchBar value="" onChange={() => {}} />);
    expect(screen.getByPlaceholderText(/search articles/i)).toBeInTheDocument();
  });

  test("displays the current value", () => {
    render(<SearchBar value="election" onChange={() => {}} />);
    expect(screen.getByDisplayValue("election")).toBeInTheDocument();
  });

  test("calls onChange when the user types", () => {
    const onChange = jest.fn();
    render(<SearchBar value="" onChange={onChange} />);
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "vote" } });
    expect(onChange).toHaveBeenCalledWith("vote");
  });

  test("calls onKeyDown when a key is pressed", () => {
    const onKeyDown = jest.fn();
    render(<SearchBar value="" onChange={() => {}} onKeyDown={onKeyDown} />);
    fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
    expect(onKeyDown).toHaveBeenCalled();
  });

  test("does not throw when onKeyDown is not provided", () => {
    render(<SearchBar value="" onChange={() => {}} />);
    expect(() =>
      fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" })
    ).not.toThrow();
  });
});
