"use client";
import { errorMessage, request } from "@/services/api";
import { useState, useEffect, type ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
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
import { currentAccount } from "@/services/workspace";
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
  return (
    <QueryClientProvider client={client}>
      {path === "/login" ? children : <Workspace>{children}</Workspace>}
    </QueryClientProvider>
  );
}
function Workspace({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const account = useQuery({
    queryKey: ["account"],
    queryFn: currentAccount,
    retry: false,
  });
  const [logoutError, setLogoutError] = useState("");
  const [leaving, setLeaving] = useState(false);
  useEffect(() => {
    if (account.data === null) router.replace("/login");
  }, [account.data, router]);
  async function logout() {
    setLeaving(true);
    setLogoutError("");
    try {
      await request("/auth/logout", "POST");
      window.location.replace("/login");
    } catch (error) {
      setLogoutError(errorMessage(error));
      setLeaving(false);
    }
  }
  const { dark, toggle } = useTheme();
  useEffect(() => {
    void useTheme.persist.rehydrate();
  }, []);
  if (account.isError)
    return (
      <main className="w-full max-w-[1250px] px-4 py-6 min-[721px]:p-[clamp(28px,6vw,84px)]">
        <p className="mt-1 text-sm text-alert" role="alert">
          {errorMessage(account.error)}
        </p>
        <Button onClick={() => account.refetch()}>Retry</Button>
      </main>
    );
  if (!account.data)
    return (
      <main
        className="w-full max-w-[1250px] px-4 py-6 min-[721px]:p-[clamp(28px,6vw,84px)]"
        aria-live="polite"
      >
        Checking session…
      </main>
    );
  return (
    <div
      className="min-h-screen bg-canvas text-ink min-[721px]:grid min-[721px]:grid-cols-[228px_minmax(0,1fr)]"
      data-dark={dark}
    >
      <aside className="flex flex-col gap-2.5 border-b border-line bg-panel p-3.5 min-[721px]:gap-8 min-[721px]:border-r min-[721px]:border-b-0 min-[721px]:px-[18px] min-[721px]:py-[30px]">
        <Link
          className="flex items-center gap-[9px] text-[22px] font-[680] tracking-[-1px]"
          href="/dashboard"
        >
          <Layers3 className="text-[#45835e]" />
          ChronoRAG
        </Link>
        <nav
          className="flex flex-1 overflow-x-auto min-[721px]:block"
          aria-label="Workspace"
        >
          {links.map(([slug, label], i) => {
            const Icon = icons[i];
            return (
              <Link
                className="my-[3px] flex items-center gap-3 whitespace-nowrap rounded-[7px] px-[13px] py-2.5 text-sm text-muted hover:bg-selected hover:text-ink aria-[current=page]:bg-selected aria-[current=page]:text-ink"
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
        <div className="flex flex-wrap items-center gap-2.5">
          <small className="block text-[13px] text-muted">
            {account.data.username}
          </small>
          <Button disabled={leaving} onClick={logout}>
            Sign out
          </Button>
          {logoutError && (
            <p className="mt-1 text-sm text-alert" role="alert">
              {logoutError}
            </p>
          )}
        </div>
        <Button
          className="max-[721px]:absolute max-[721px]:top-2.5 max-[721px]:right-3.5"
          onClick={toggle}
        >
          {dark ? <Sun size={16} /> : <Moon size={16} />}{" "}
          {dark ? "Light theme" : "Dark theme"}
        </Button>
      </aside>
      <PrivateContent key={account.data.id}>{children}</PrivateContent>
    </div>
  );
}

function PrivateContent({ children }: { children: ReactNode }) {
  const [cache] = useState(() => new QueryClient());
  return (
    <QueryClientProvider client={cache}>
      <main className="w-full max-w-[1250px] px-4 py-6 min-[721px]:p-[clamp(28px,6vw,84px)]">
        {children}
      </main>
    </QueryClientProvider>
  );
}
