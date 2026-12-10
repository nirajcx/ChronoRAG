"use client";
import { useQuery } from "@tanstack/react-query";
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
      <header>
        <div>
          <p className="eyebrow">Workspace</p>
          <h1>System overview</h1>
        </div>
        <Button disabled={q.isFetching} onClick={() => q.refetch()}>
          <RefreshCw size={16} /> Refresh
        </Button>
      </header>
      <section>
        <h2>Service status</h2>
        {q.isError ? (
          <p role="alert">
            Could not retrieve service status. {q.error.message}
          </p>
        ) : q.data ? (
          <>
            <p>
              {q.data.filter((s) => s.available).length} of {q.data.length}{" "}
              services connected
            </p>
            <ul>
              {q.data.map((s) => (
                <li key={s.name}>
                  <div>
                    <strong>{s.name}</strong>
                    <small>
                      {roles[s.name]} · {s.required ? "Required" : "Optional"}
                    </small>
                  </div>
                  <span className={s.available ? "up" : "down"}>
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
