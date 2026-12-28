import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Aixphonic AI Company OS — Founder Control Center",
  description: "Autonomous 24/7 AI Company OS for Founder Srikanth",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#070b14] text-slate-100 antialiased">
        {children}
      </body>
    </html>
  );
}
