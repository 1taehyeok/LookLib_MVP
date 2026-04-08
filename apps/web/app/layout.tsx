import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LookLib MVP",
  description: "Offline fashion retail MVP for outfit exploration and store analytics.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
