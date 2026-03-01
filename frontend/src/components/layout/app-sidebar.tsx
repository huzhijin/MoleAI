/**
 * 功能：侧边栏导航组件
 * 作用：提供应用主导航，支持展开/收起
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  Dna,
  LayoutDashboard,
  FlaskConical,
  FileSearch,
  Grid3X3,
  TestTubes,
  Database,
  Settings,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "工作台", icon: LayoutDashboard },
  { href: "/design", label: "引物设计", icon: FlaskConical },
  { href: "/sequences", label: "序列工具", icon: FileSearch },
  { href: "/plates", label: "孔板布局", icon: Grid3X3 },
  { href: "/experiments", label: "实验分析", icon: TestTubes },
  { href: "/knowledge", label: "知识库", icon: Database },
  { href: "/settings", label: "模型配置", icon: Settings },
];

export function AppSidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside
      className={`flex flex-col bg-slate-900 text-slate-300 transition-all duration-200 ${
        collapsed ? "w-16" : "w-60"
      }`}
    >
      <div className="flex h-14 items-center gap-2 border-b border-slate-700 px-4">
        <Dna className="h-6 w-6 shrink-0 text-blue-400" />
        {!collapsed && (
          <span className="text-lg font-bold text-white">MoleAI</span>
        )}
      </div>

      <nav className="flex-1 space-y-1 p-2">
        {NAV_ITEMS.map((item) => {
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-blue-600 text-white"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <Icon className="h-5 w-5 shrink-0" />
              {!collapsed && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      <button
        onClick={() => setCollapsed(!collapsed)}
        className="flex items-center justify-center border-t border-slate-700 p-3 text-slate-400 hover:text-white"
      >
        {collapsed ? (
          <PanelLeftOpen className="h-5 w-5" />
        ) : (
          <PanelLeftClose className="h-5 w-5" />
        )}
      </button>
    </aside>
  );
}
