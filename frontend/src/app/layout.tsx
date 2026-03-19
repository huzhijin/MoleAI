/**
 * 功能：根布局组件
 * 作用：提供全局布局、字体、Provider 包裹
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/lib/providers";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Toaster } from "@/components/ui/sonner";
import { AppSidebar } from "@/components/layout/app-sidebar";

export const metadata: Metadata = {
  title: "MoleAI - Molecular Biology AI Platform",
  description: "AI-powered primer-probe design and experiment management platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body className="antialiased">
        <Providers>
          <TooltipProvider>
            <div className="flex h-screen overflow-hidden">
              <AppSidebar />
              <main className="flex-1 overflow-auto bg-gray-50">
                <div className="p-6">{children}</div>
              </main>
            </div>
            <Toaster />
          </TooltipProvider>
        </Providers>
      </body>
    </html>
  );
}
