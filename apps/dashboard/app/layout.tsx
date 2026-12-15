import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "SmartFit — Merchant dashboard", description: "Manage your SmartFit store, keys and domains." };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
