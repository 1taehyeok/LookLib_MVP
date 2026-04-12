import { render, screen } from "@testing-library/react";

import HomePage from "../app/page";

describe("home page", () => {
  it("renders both entry points", () => {
    render(<HomePage />);
    expect(screen.getByText("LookLib MVP")).toBeInTheDocument();
    expect(screen.getByText("관리자 페이지 열기")).toBeInTheDocument();
    expect(screen.getByText("태블릿 페이지 열기")).toBeInTheDocument();
  });
});
