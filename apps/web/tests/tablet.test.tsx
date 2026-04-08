import { render, screen, waitFor } from "@testing-library/react";
import TabletPage from "../app/tablet/page";

describe("tablet page", () => {
  it("renders the tablet title", async () => {
    global.fetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ sessionId: "session-1", channel: "tablet" }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ moods: [], tpos: [] }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ outfits: [] }),
      })
      .mockResolvedValue({
        ok: true,
        json: async () => ({ eventId: "event-1", eventType: "feed_view" }),
      }) as unknown as typeof fetch;

    render(<TabletPage />);
    await waitFor(() => {
      expect(screen.getByText("LookLib Tablet")).toBeInTheDocument();
    });
  });
});
