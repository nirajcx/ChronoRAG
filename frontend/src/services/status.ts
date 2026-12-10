import { ApiError, request } from "./api.ts";
import type { Service } from "../types/api";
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
    throw new ApiError(
      200,
      "invalid_response",
      "Unexpected service status response.",
    );
  return value;
}
export async function fetchStatus(): Promise<Service[]> {
  return parseStatus(await request<unknown>("/system/status"));
}
