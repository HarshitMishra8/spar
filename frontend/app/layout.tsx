import type { Metadata } from "next";
import "./globals.css";
import NavBar from "@/components/NavBar";
import DemoBar from "@/components/DemoBar";
import FallbackNotice from "@/components/FallbackNotice";
import { Suspense } from "react";

export const metadata: Metadata = {
  title: "SPAR: AI that fights you, so you get better",
  description: "An AI sparring partner for competitive programmers. It never writes the solution for you.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <NavBar />
        <Suspense fallback={null}>
          <DemoBar />
        </Suspense>
        <FallbackNotice />
        <main className="mx-auto w-full max-w-7xl px-5 pb-16 pt-6">{children}</main>
      </body>
    </html>
  );
}
