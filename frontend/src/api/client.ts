/** Thin fetch wrapper: JSON in/out, bearer token, uniform ApiError. */

const TOKEN_KEY = "smartlight.token";

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage unavailable: token lives only in memory for this tab */
  }
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
  ) {
    super(message);
  }
}

let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  const data = text ? JSON.parse(text) : undefined;
  if (!response.ok) {
    const err = data?.error ?? {};
    if (response.status === 401 && onUnauthorized) onUnauthorized();
    throw new ApiError(response.status, err.code ?? "HTTP_ERROR", err.message ?? response.statusText, err.details);
  }
  return data as T;
}

export const get = <T>(path: string) => api<T>("GET", path);
export const post = <T>(path: string, body?: unknown) => api<T>("POST", path, body ?? {});
export const patch = <T>(path: string, body: unknown) => api<T>("PATCH", path, body);
export const del = <T>(path: string) => api<T>("DELETE", path);

/** multipart/form-data upload with upload progress (fetch has none), e.g. a video for a camera. */
export function upload<T>(path: string, file: File, onProgress?: (fraction: number) => void): Promise<T> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api${path}`);
    const token = getToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress?.(e.loaded / e.total); };
    xhr.onerror = () => reject(new ApiError(0, "NETWORK_ERROR", "Mất kết nối khi tải lên"));
    xhr.onload = () => {
      let data: { error?: { code?: string; message?: string; details?: Record<string, unknown> } } | undefined;
      try { data = xhr.responseText ? JSON.parse(xhr.responseText) : undefined; } catch { data = undefined; }
      if (xhr.status >= 200 && xhr.status < 300) return resolve(data as T);
      if (xhr.status === 401 && onUnauthorized) onUnauthorized();
      const err = data?.error ?? {};
      reject(new ApiError(xhr.status, err.code ?? "HTTP_ERROR", err.message ?? xhr.statusText, err.details));
    };
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

/** URL usable by <img>/<a> (they cannot send headers, so the token goes in the query string). */
export function authUrl(path: string, params: Record<string, string> = {}): string {
  const query = new URLSearchParams({ ...params, token: getToken() ?? "" });
  return `/api${path}?${query.toString()}`;
}

export function wsUrl(path: string): string {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}${path}?token=${encodeURIComponent(getToken() ?? "")}`;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    const problems = error.details?.problems;
    return Array.isArray(problems) ? problems.join("; ") : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}
