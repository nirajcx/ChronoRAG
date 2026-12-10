"use client";
import { errorMessage, request } from "@/services/api";
import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { GraduationCap, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { type Student, type StudentInput } from "@/types/api";

const fields = [
  { key: "name", label: "Full name", max: 160 },
  { key: "student_number", label: "Student number", max: 80 },
  { key: "institution", label: "Institution", max: 200 },
  { key: "program", label: "Program", max: 160 },
] as const;
type Panel =
  { mode: "new" } | { mode: "edit" | "view" | "delete"; student: Student };

export default function Students() {
  const cache = useQueryClient();
  const [panel, setPanel] = useState<Panel | null>(null);
  const list = useQuery({
    queryKey: ["students"],
    queryFn: () => request<Student[]>("/students"),
  });
  const mutation = useMutation({
    mutationFn: async (input: StudentInput | null) => {
      if (!panel) return;
      const path =
        panel.mode === "new" ? "/students" : "/students/" + panel.student.id;
      if (panel.mode === "delete") await request(path, "DELETE");
      else await request(path, panel.mode === "new" ? "POST" : "PUT", input);
    },
    onSuccess: async () => {
      setPanel(null);
      await cache.invalidateQueries({ queryKey: ["students"] });
    },
  });
  function open(next: Panel | null) {
    mutation.reset();
    setPanel(next);
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    mutation.mutate({
      name: String(form.get("name")).trim(),
      student_number: String(form.get("student_number")).trim(),
      institution: String(form.get("institution")).trim(),
      program: String(form.get("program")).trim(),
    });
  }
  return (
    <>
      <header className="flex items-center justify-between gap-4">
        <div>
          <p className="mb-[5px] text-[13px] text-muted">Workspace</p>
          <h1 className="text-[clamp(32px,4vw,54px)] leading-[1.1] font-semibold tracking-[-0.055em]">
            Students
          </h1>
        </div>
        {!panel && (
          <Button variant="primary" onClick={() => open({ mode: "new" })}>
            <Plus size={16} />
            Add student
          </Button>
        )}
      </header>
      {panel ? (
        <section
          className="mt-8 rounded-[14px] border border-line bg-panel p-[clamp(18px,3vw,36px)]"
          key={panel.mode === "new" ? "new" : panel.student.id + panel.mode}
        >
          {panel.mode === "delete" ? (
            <>
              <h2 className="text-[22px] font-semibold tracking-[-0.035em]">
                Delete {panel.student.name}?
              </h2>
              <p className="mt-[5px] text-sm text-muted">
                This will permanently delete this student record.
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-2.5">
                <Button
                  disabled={mutation.isPending}
                  onClick={() => open(null)}
                >
                  Cancel
                </Button>
                <Button
                  disabled={mutation.isPending}
                  onClick={() => mutation.mutate(null)}
                >
                  Confirm delete
                </Button>
              </div>
            </>
          ) : panel.mode === "view" ? (
            <>
              <h2 className="text-[22px] font-semibold tracking-[-0.035em]">
                {panel.student.name}
              </h2>
              <dl className="my-[18px] grid gap-3">
                {fields.slice(1).map((f) => (
                  <div key={f.key}>
                    <dt className="text-[13px] text-muted">{f.label}</dt>
                    <dd>{panel.student[f.key] || "—"}</dd>
                  </div>
                ))}
              </dl>
              <div className="mt-3 flex flex-wrap items-center gap-2.5">
                <Button onClick={() => open(null)}>Back to students</Button>
                <Button
                  onClick={() => open({ mode: "edit", student: panel.student })}
                >
                  Edit
                </Button>
                <Button
                  onClick={() =>
                    open({ mode: "delete", student: panel.student })
                  }
                >
                  Delete
                </Button>
              </div>
            </>
          ) : (
            <>
              <h2 className="text-[22px] font-semibold tracking-[-0.035em]">
                {panel.mode === "new" ? "Add student" : "Edit student"}
              </h2>
              <form
                className="mt-[18px] grid max-w-[500px] gap-4"
                onSubmit={submit}
              >
                {fields.map((f) => (
                  <label
                    className="grid gap-1.5 text-sm font-[550]"
                    key={f.key}
                  >
                    {f.label}
                    {f.key === "name" ? " (required)" : ""}
                    <input
                      className="w-full rounded-md border border-line bg-canvas px-3 py-2.5 text-ink"
                      name={f.key}
                      maxLength={f.max}
                      required={f.key === "name"}
                      pattern={f.key === "name" ? ".*\\S.*" : undefined}
                      defaultValue={
                        panel.mode === "edit" ? panel.student[f.key] : ""
                      }
                    />
                  </label>
                ))}
                <div className="mt-3 flex flex-wrap items-center gap-2.5">
                  <Button
                    type="button"
                    disabled={mutation.isPending}
                    onClick={() => open(null)}
                  >
                    Cancel
                  </Button>
                  <Button variant="primary" disabled={mutation.isPending}>
                    {mutation.isPending ? "Saving…" : "Save student"}
                  </Button>
                </div>
              </form>
            </>
          )}
          {mutation.isError && (
            <p className="mt-1 text-sm text-alert" role="alert">
              {errorMessage(mutation.error)}
            </p>
          )}
        </section>
      ) : (
        <section className="mt-8 rounded-[14px] border border-line bg-panel p-[clamp(18px,3vw,36px)]">
          <h2 className="text-[22px] font-semibold tracking-[-0.035em]">
            Student records
          </h2>
          {list.isPending ? (
            <p className="mt-[5px] text-sm text-muted">Loading students…</p>
          ) : list.isError ? (
            <p className="mt-1 text-sm text-alert" role="alert">
              {errorMessage(list.error)}{" "}
              <Button onClick={() => list.refetch()}>Retry</Button>
            </p>
          ) : list.data.length === 0 ? (
            <div className="grid place-items-center gap-2.5 py-10 text-muted">
              <GraduationCap size={32} />
              <p className="mt-[5px] text-sm text-muted">
                No student records yet.
              </p>
            </div>
          ) : (
            <ul className="mt-5">
              {list.data.map((s) => (
                <li
                  className="flex items-center justify-between gap-3 border-t border-line py-[15px]"
                  key={s.id}
                >
                  <div>
                    <strong>{s.name}</strong>
                    <small className="block text-[13px] text-muted">
                      {[s.student_number, s.institution, s.program]
                        .filter(Boolean)
                        .join(" · ")}
                    </small>
                  </div>
                  <Button
                    onClick={() => open({ mode: "view", student: s })}
                    aria-label={"View " + s.name}
                  >
                    View
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </>
  );
}
