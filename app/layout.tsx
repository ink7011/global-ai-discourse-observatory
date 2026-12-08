import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Global AI Discourse Observatory — SHUAMONE",
  description: "An open-source observatory mapping how the global AI industry is discussed, represented, and understood across markets.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
