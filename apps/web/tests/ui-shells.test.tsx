import { render, screen } from "@testing-library/react";

import { AdminShell } from "../components/admin-shell";
import { TabletShell } from "../components/tablet-shell";

describe("shared shells", () => {
  it("renders admin navigation links", () => {
    render(
      <AdminShell onLogout={() => undefined}>
        <div>content</div>
      </AdminShell>,
    );
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(screen.getByText("Outfit Builder")).toBeInTheDocument();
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
