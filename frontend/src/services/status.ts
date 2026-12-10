export type Service = { name: string; required: boolean; available: boolean };
export function parseStatus(value: unknown): Service[] {
  if (
    !Array.isArray(value) ||
    !value.every(
      (s) =>
        s &&
        typeof s.name === "string" &&
        typeof s.available === "boolean" &&
        typeof s.required === "boolean",
    )
  )
    throw new Error("Unexpected response from the backend.");
  return value;
}
export async function fetchStatus(): Promise<Service[]> {
  const url = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const response = await fetch(url + "/api/v1/system/status", {
    cache: "no-store",
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new Error("Backend returned HTTP " + response.status);
  return parseStatus(await response.json());
}
