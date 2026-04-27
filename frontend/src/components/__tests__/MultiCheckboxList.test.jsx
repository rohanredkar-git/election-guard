import { render, screen, fireEvent } from "@testing-library/react";
import MultiCheckboxList from "../MultiCheckboxList";

const OPTIONS = ["AU", "US", "GB"];

describe("MultiCheckboxList", () => {
  test("renders All checkbox and one checkbox per option", () => {
    render(
      <MultiCheckboxList options={OPTIONS} selected={[]} onChange={() => {}} />
    );
    expect(screen.getByLabelText("All")).toBeInTheDocument();
    OPTIONS.forEach((o) => expect(screen.getByLabelText(o)).toBeInTheDocument());
  });

  test("All checkbox is checked when nothing is selected", () => {
    render(
      <MultiCheckboxList options={OPTIONS} selected={[]} onChange={() => {}} />
    );
    expect(screen.getByLabelText("All")).toBeChecked();
  });

  test("All checkbox is unchecked when something is selected", () => {
    render(
      <MultiCheckboxList options={OPTIONS} selected={["AU"]} onChange={() => {}} />
    );
    expect(screen.getByLabelText("All")).not.toBeChecked();
    expect(screen.getByLabelText("AU")).toBeChecked();
  });

  test("clicking All calls onChange with empty array", () => {
    const onChange = jest.fn();
    render(
      <MultiCheckboxList options={OPTIONS} selected={["AU"]} onChange={onChange} />
    );
    fireEvent.click(screen.getByLabelText("All"));
    expect(onChange).toHaveBeenCalledWith([]);
  });

  test("clicking an unchecked option adds it to selection", () => {
    const onChange = jest.fn();
    render(
      <MultiCheckboxList options={OPTIONS} selected={["AU"]} onChange={onChange} />
    );
    fireEvent.click(screen.getByLabelText("US"));
    expect(onChange).toHaveBeenCalledWith(["AU", "US"]);
  });

  test("clicking a checked option removes it from selection", () => {
    const onChange = jest.fn();
    render(
      <MultiCheckboxList options={OPTIONS} selected={["AU", "US"]} onChange={onChange} />
    );
    fireEvent.click(screen.getByLabelText("AU"));
    expect(onChange).toHaveBeenCalledWith(["US"]);
  });

  test("filters out the value 'all' from options list", () => {
    render(
      <MultiCheckboxList
        options={["all", "AU", "US"]}
        selected={[]}
        onChange={() => {}}
      />
    );
    const checkboxes = screen.getAllByRole("checkbox");
    // All + AU + US = 3, 'all' option is filtered out
    expect(checkboxes).toHaveLength(3);
  });

  test("uses renderLabel prop to display option labels", () => {
    const renderLabel = (code) => `Country: ${code}`;
    render(
      <MultiCheckboxList
        options={OPTIONS}
        selected={[]}
        onChange={() => {}}
        renderLabel={renderLabel}
      />
    );
    expect(screen.getByText("Country: AU")).toBeInTheDocument();
    expect(screen.getByText("Country: US")).toBeInTheDocument();
  });
});
