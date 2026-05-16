const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

type RequestOptions = {
  method?: string;
  body?: unknown;
};

async function fetchJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers: { "Content-Type": "application/json" },
    body: options.body ? JSON.stringify(options.body) : undefined
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || "Request failed");
  }
  return response.json() as Promise<T>;
}

export type User = {
  id: number;
  name: string;
  email: string;
  age: number;
  sex: string;
  conditions: string[];
  meds: string[];
  created_at: string;
};

export type Analysis = {
  id: number;
  user_id: number;
  ts: string;
  activity_pred: string;
  risk_score: number;
  flags: Record<string, unknown>;
};

export type Recommendation = {
  user_id: number;
  ts: string;
  message: string;
  diet: Record<string, unknown>;
  exercise: Record<string, unknown>;
};

export const api = {
  listUsers: (email?: string) =>
    fetchJson<User[]>(`/v1/users${email ? `?email=${encodeURIComponent(email)}` : ""}`),
  createUser: (payload: Omit<User, "id" | "created_at">) =>
    fetchJson<User>("/v1/users", { method: "POST", body: payload }),
  deleteUser: (userId: number) =>
    fetchJson<{ status: string; user_id: number }>(`/v1/users/${userId}`, {
      method: "DELETE"
    }),
  latestAnalysis: (userId: number) => fetchJson<Analysis>(`/v1/analysis/latest/${userId}`),
  recommendation: (userId: number) => fetchJson<Recommendation>(`/v1/recommendations/${userId}`),
  notify: (userId: number, message: string) =>
    fetchJson<{ status: string; email: string }>("/v1/notify", {
      method: "POST",
      body: { user_id: userId, message }
    })
};

export const streamUrl = (userId: number) => `${API_BASE}/v1/stream/${userId}`;
