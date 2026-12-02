import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "bezubanloll | Autonomous Multi-Agent Orchestration",
  description:
    "Autonomous multi-agent AI orchestration platform with zero-trust safety policies, live task DAGs, and verifiable outcomes.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark scroll-smooth">
      <body className="bg-background text-foreground antialiased selection:bg-cyan-500/20 selection:text-cyan-400 min-h-screen flex flex-col font-sans">
        {children}
      </body>
    </html>
  );
}
