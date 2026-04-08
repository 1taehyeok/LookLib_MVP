import type { PropsWithChildren, ReactNode } from "react";

import { LogoHeader } from "@looklib/ui";

export function TabletShell({ children, rightSlot }: PropsWithChildren<{ rightSlot?: ReactNode }>) {
  return (
    <div className="tablet-app">
      <LogoHeader src="/logo.png" title="Outfit Explorer" rightSlot={rightSlot} />
      {children}
    </div>
  );
}
