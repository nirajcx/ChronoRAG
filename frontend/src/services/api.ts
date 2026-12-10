import type { ApiProblem, ApiResponse, FieldIssue } from "../types/api";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly fields: FieldIssue[];
  readonly requestId?: string;
  constructor(
    status: number,
    code: string,
    message: string,
    fields: FieldIssue[] = [],
    requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.fields = fields;
    this.requestId = requestId;
  }
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function problem(value: unknown): value is ApiProblem {
  return (
    record(value) &&
    typeof value.code === "string" &&
    typeof value.message === "string" &&
    Array.isArray(value.fields) &&
    value.fields.every(
      (field) =>
        record(field) &&
        typeof field.field === "string" &&
        typeof field.message === "string",
    )
  );
}

function isResponse(value: unknown): value is ApiResponse<unknown> {
  return (
    record(value) &&
    ((value.ok === true && "data" in value) ||
      (value.ok === false &&
        problem(value.error) &&
        typeof value.request_id === "string"))
  );
}

export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError))
    return "Something went wrong. Please try again.";
  const issues = error.fields.map(
    (issue) =>
      issue.field.replace(/^(body|path|query)\./, "") + ": " + issue.message,
  );
  return [
    error.message,
    ...issues,
    error.status >= 500 && error.requestId
      ? "Request ID: " + error.requestId
      : "",
  ]
    .filter(Boolean)
    .join(" ");
}

export async function request<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const url = new URL(
    "/api/v1" + path,
    process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  );
  const loopback = ["localhost", "127.0.0.1"];
  if (
    typeof window !== "undefined" &&
    loopback.includes(url.hostname) &&
    loopback.includes(window.location.hostname)
  )
    url.hostname = window.location.hostname;
  const signal = AbortSignal.timeout(10000);
  try {
    const response = await fetch(url, {
      method,
      credentials: "include",
      cache: "no-store",
      signal,
      headers:
        body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await response.text();
    let value: unknown;
    try {
      value = JSON.parse(text);
    } catch {
      value = null;
    }
    if (!isResponse(value) || response.ok !== value.ok) {
      throw new ApiError(
        response.status,
        "invalid_response",
        "Received an unexpected response from the server.",
        [],
        response.headers.get("X-Request-ID") ?? undefined,
      );
    }
    if (!value.ok) {
      if (
        response.status === 401 &&
        !path.startsWith("/auth/") &&
        typeof window !== "undefined"
      )
        window.location.replace("/login");
      throw new ApiError(
        response.status,
        value.error.code,
        value.error.message,
        value.error.fields,
        value.request_id,
      );
    }
    return value.data as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (signal.aborted)
      throw new ApiError(
        0,
        "timeout",
        "The request timed out. Please try again.",
      );
    throw new ApiError(
      0,
      "network_error",
      "Could not reach the server. Check your connection and try again.",
    );
  }
}
