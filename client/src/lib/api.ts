const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";

export type Role = "ADMIN" | "RESIDENT" | "SECURITY";

export type User = {
  id: string;
  email: string;
  fullName: string;
  phone: string | null;
  role: Role;
  isActive: boolean;
};

type ApiError = { error?: string; details?: unknown };

function getToken() {
  return localStorage.getItem("gatepass_access");
}

export function setTokens(access: string, refresh?: string) {
  localStorage.setItem("gatepass_access", access);
  if (refresh) localStorage.setItem("gatepass_refresh", refresh);
}

export function clearTokens() {
  localStorage.removeItem("gatepass_access");
  localStorage.removeItem("gatepass_refresh");
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const data = (await response.json()) as T & ApiError;
  if (!response.ok) {
    throw new Error(data.error ?? "Request failed");
  }
  return data;
}

export async function apiForm<T>(path: string, form: FormData): Promise<T> {
  return api<T>(path, { method: "POST", body: form });
}

export async function login(email: string, password: string) {
  const data = await api<{ access: string; refresh: string; user: User }>(
    "/auth/login/",
    {
      method: "POST",
      body: JSON.stringify({ email, password }),
    },
  );
  setTokens(data.access, data.refresh);
  return data.user;
}
