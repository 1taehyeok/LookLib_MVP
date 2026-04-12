import { render, screen } from "@testing-library/react";

import { AdminShell } from "../components/admin-shell";
import { TabletShell } from "../components/tablet-shell";

describe("shared shells", () => {
  it("renders Korean admin navigation links", () => {
    render(
      <AdminShell title="관리자 홈" onLogout={() => undefined}>
        <div>content</div>
      </AdminShell>,
    );
    expect(screen.getByRole("heading", { name: "관리자 홈" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "코디 이미지 생성" })).toBeInTheDocument();
  });

  it("renders tablet shell brand header", () => {
    render(
      <TabletShell rightSlot={<span>tablet</span>}>
        <div>feed</div>
      </TabletShell>,
    );
    expect(screen.getByText("Outfit Explorer")).toBeInTheDocument();
    expect(screen.getByText("tablet")).toBeInTheDocument();
  });
});
