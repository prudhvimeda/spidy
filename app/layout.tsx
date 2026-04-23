import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Spidy | Voice Agent",
  description: "Production-style real-time AI voice assistant with agent tools."
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
