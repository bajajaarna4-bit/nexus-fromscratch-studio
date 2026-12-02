import type { Metadata } from "next";
import "./globals.css";
import { CosmicScene } from "@/components/3d/CosmicScene";
import { Navbar } from "@/components/ui/Navbar";

export const metadata: Metadata = {
  title: "AURA RAG | Citation-Grounded Agent Platform",
  description:
    "Enterprise-grade, citation-grounded Retrieval-Augmented Generation platform with Zero-Gravity Glass UI.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen font-sans antialiased selection:bg-cyan-500/30 selection:text-cyan-100">
        <CosmicScene />
        <Navbar />
        <main className="mx-auto max-w-7xl px-4 pb-16 pt-6">{children}</main>
      </body>
    </html>
  );
}
