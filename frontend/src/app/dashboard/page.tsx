"use client";
import { errorMessage } from "@/services/api";
import { useQuery } from "@tanstack/react-query";
import { cn } from "@/lib/utils";
import { RefreshCw } from "lucide-react";
import { fetchStatus } from "@/services/status";
import { Button } from "@/components/ui/button";
const roles: Record<string, string> = {
  PostgreSQL: "Relational database",
  Redis: "Cache and task results",
  RabbitMQ: "Message broker",
  Qdrant: "Vector search",
  MinIO: "Document storage",
  Ollama: "Local model runtime",
};
export default function Dashboard() {
  const q = useQuery({
    queryKey: ["system-status"],
    queryFn: fetchStatus,
    refetchInterval: 30000,
    retry: 1,
  });
  return (
    <>
      <header className="flex items-center justify-between gap-4">
        <div>
          <p className="mb-[5px] text-[13px] text-muted">Workspace</p>
          <h1 className="text-[clamp(32px,4vw,54px)] leading-[1.1] font-semibold tracking-[-0.055em]">
            System overview
          </h1>
        </div>
        <Button disabled={q.isFetching} onClick={() => q.refetch()}>
          <RefreshCw size={16} /> Refresh
        </Button>
      </header>
      <section className="mt-8 rounded-[14px] border border-line bg-panel p-[clamp(18px,3vw,36px)]">
        <h2 className="text-[22px] font-semibold tracking-[-0.035em]">
          Service status
        </h2>
        {q.isError ? (
          <p className="mt-1 text-sm text-alert" role="alert">
            Could not retrieve service status. {errorMessage(q.error)}
          </p>
        ) : q.data ? (
          <>
            <p className="mt-[5px] text-sm text-muted">
              {q.data.filter((s) => s.available).length} of {q.data.length}{" "}
              services connected
            </p>
            <ul className="mt-5">
              {q.data.map((s) => (
                <li
                  className="flex items-center justify-between gap-3 border-t border-line py-[15px]"
                  key={s.name}
                >
                  <div>
                    <strong>{s.name}</strong>
                    <small className="block text-[13px] text-muted">
                      {roles[s.name]} · {s.required ? "Required" : "Optional"}
                    </small>
                  </div>
                  <span
                    className={cn(
                      "rounded-full px-[11px] py-1 text-[13px]",
                      s.available
                        ? "bg-[#ddf1e1] text-[#205936]"
                        : "bg-[#fff0d9] text-[#76460e]",
                    )}
                  >
                    {s.available ? "Available" : "Unavailable"}
                  </span>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <p role="status">Checking local services…</p>
        )}
      </section>
    </>
  );
}
