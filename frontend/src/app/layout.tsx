import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/layout/sidebar";

export const metadata: Metadata = {
  title: "DeepShit",
  description: "Multi-Agent Academic Discussion Forum",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="bg-zinc-950 text-zinc-100 h-screen flex overflow-hidden">
        <Sidebar />
        <main className="flex-1 flex">{children}</main>
      </body>
    </html>
  );
}
