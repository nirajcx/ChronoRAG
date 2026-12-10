import { ApiError, request } from "./api.ts";
import type { Account } from "../types/api";
export async function currentAccount() {
  try {
    return await request<Account>("/auth/me");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}
