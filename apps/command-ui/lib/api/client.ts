export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;
  readonly detail: string | null;

  constructor(message: string, status = 0, code: string | null = null, detail: string | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.detail = detail;
  }
}

export const BRIDGE_BASE = "/api/bridge";

export function bridgeUrl(path: string): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${BRIDGE_BASE}${normalized}`;
}

function errorFromBody(status: number, body: unknown): ApiError {
  if (body && typeof body === "object") {
    const record = body as Record<string, unknown>;
    const nested = record.error;
    if (nested && typeof nested === "object") {
      const error = nested as Record<string, unknown>;
      const message =
        typeof error.message === "string"
          ? error.message
          : typeof error.code === "string"
            ? error.code
            : `Request failed with status ${status}`;
      return new ApiError(
        message,
        status,
        typeof error.code === "string" ? error.code : null,
        typeof error.detail === "string" ? error.detail : null,
      );
    }
    if (typeof record.detail === "string") {
      return new ApiError(record.detail, status, null, record.detail);
    }
    if (typeof record.message === "string") {
      return new ApiError(record.message, status);
    }
  }
  return new ApiError(`Request failed with status ${status}`, status);
}

async function readBody(response: Response): Promise<unknown> {
  const contentType = response.headers.get("content-type") ?? "";
  if (!contentType.includes("json")) {
    const text = await response.text().catch(() => "");
    return text ? { message: text } : null;
  }
  try {
    return await response.json();
  } catch {
    return null;
  }
}

export interface RequestOptions {
  signal?: AbortSignal;
  timeoutMs?: number;
  body?: unknown;
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
}

export async function request<T = unknown>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = options.body === undefined ? "GET" : "POST", body, timeoutMs = 20_000 } = options;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => controller.abort();
  options.signal?.addEventListener("abort", onAbort);

  try {
    const response = await fetch(bridgeUrl(path), {
      method,
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });

    const payload = await readBody(response);
    if (!response.ok) {
      throw errorFromBody(response.status, payload);
    }
    return payload as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("The command server did not respond in time.", 0, "TIMEOUT");
    }
    throw new ApiError(
      "Cannot reach the SUPNUM command server. Check that the UI server is running and the bridge URL is configured.",
      0,
      "NETWORK_ERROR",
    );
  } finally {
    clearTimeout(timeout);
    options.signal?.removeEventListener("abort", onAbort);
  }
}

export async function apiGet<T>(path: string, parse: (raw: unknown) => T, signal?: AbortSignal): Promise<T> {
  const raw = await request(path, { signal });
  return parse(raw);
}

export interface ActionResponse {
  accepted?: boolean;
  ok?: boolean;
  status?: string;
  message?: string;
  [key: string]: unknown;
}

export async function postAction<T = ActionResponse>(
  path: string,
  body: Record<string, unknown> = {},
): Promise<T> {
  return request<T>(path, { method: "POST", body });
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 404) {
      return "This action is not available on the connected bridge (404). Nothing was changed.";
    }
    if (error.status === 401 || error.status === 403) {
      return "The bridge rejected this request (authentication or permission denied).";
    }
    return error.message;
  }
  if (error instanceof Error) return error.message;
  return "An unknown error occurred.";
}
