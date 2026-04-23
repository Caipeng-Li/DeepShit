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
      <body className="h-screen overflow-hidden bg-[radial-gradient(circle_at_top,_rgba(99,102,241,0.16),_transparent_30%),linear-gradient(180deg,_#0a0d14_0%,_#0c1018_45%,_#090c12_100%)] text-zinc-100">
        <div className="flex h-full overflow-hidden">
          <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:28px_28px] opacity-[0.08]" />
          <div className="relative flex h-full w-full overflow-hidden">
            <Sidebar />
            <main className="flex min-w-0 flex-1 overflow-hidden border-l border-white/6 bg-zinc-950/55 backdrop-blur-sm">
              {children}
            </main>
          </div>
        </div>
      </body>
    </html>
  );
}
