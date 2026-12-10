"use client";
import { useState, useEffect, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Layers3,
  LayoutDashboard,
  Files,
  MessagesSquare,
  GraduationCap,
  ChartNoAxesColumn,
  Network,
  Workflow,
  Terminal,
  Settings,
  Moon,
  Sun,
} from "lucide-react";
import { features } from "@/lib/navigation";
import { useTheme } from "@/stores/theme";
import { Button } from "@/components/ui/button";
const links = [["dashboard", "Dashboard"], ...Object.entries(features)];
const icons = [
  LayoutDashboard,
  Files,
  MessagesSquare,
  GraduationCap,
  ChartNoAxesColumn,
  Network,
  Workflow,
  Terminal,
  Settings,
];
export function Shell({ children }: { children: ReactNode }) {
  const [client] = useState(() => new QueryClient());
  const path = usePathname();
  const { dark, toggle } = useTheme();
  useEffect(() => {
    void useTheme.persist.rehydrate();
  }, []);
  return (
    <QueryClientProvider client={client}>
      <div className="workspace" data-dark={dark}>
        <aside>
          <Link className="brand" href="/dashboard">
            <Layers3 />
            ChronoRAG
          </Link>
          <nav aria-label="Workspace">
            {links.map(([slug, label], i) => {
              const Icon = icons[i];
              return (
                <Link
                  key={slug}
                  href={"/" + slug}
                  aria-current={path === "/" + slug ? "page" : undefined}
                >
                  <Icon size={18} />
                  {label}
                </Link>
              );
            })}
          </nav>
          <Button onClick={toggle}>
            {dark ? <Sun size={16} /> : <Moon size={16} />}{" "}
            {dark ? "Light theme" : "Dark theme"}
          </Button>
        </aside>
        <main>{children}</main>
      </div>
    </QueryClientProvider>
  );
}
