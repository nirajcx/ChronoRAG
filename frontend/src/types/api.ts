export type FieldIssue = { field: string; message: string };
export type ApiProblem = {
  code: string;
  message: string;
  fields: FieldIssue[];
};
export type ApiResponse<T> =
  | { ok: true; data: T }
  | { ok: false; error: ApiProblem; request_id: string; data?: unknown };

export type Account = { id: string; username: string };
export type StudentInput = {
  name: string;
  student_number: string;
  institution: string;
  program: string;
};
export type Student = StudentInput & { id: string; created_at: string };

export type Service = { name: string; required: boolean; available: boolean };
