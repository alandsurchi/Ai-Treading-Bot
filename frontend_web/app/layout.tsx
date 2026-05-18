import "./globals.css";
import type { ReactNode } from "react";
import { Fraunces, Space_Grotesk } from "next/font/google";

import QueryProvider from "../components/QueryProvider";
import ToastProvider from "../components/ToastProvider";

const grotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap"
});

const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-serif",
  display: "swap"
});

export const metadata = {
  title: "Apex AI Forex Trader",
  description: "AI-powered forex trading platform dashboard"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className={`${grotesk.variable} ${fraunces.variable} antialiased`}>
        <QueryProvider>
          <ToastProvider>{children}</ToastProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
