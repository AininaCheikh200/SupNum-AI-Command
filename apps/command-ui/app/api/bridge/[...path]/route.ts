import type { NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BRIDGE_URL = (process.env.SUPNUM_BRIDGE_URL ?? "").replace(/\/+$/, "");
const BRIDGE_TOKEN = process.env.SUPNUM_BRIDGE_TOKEN ?? "";

const ALLOWED_METHODS = new Set(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"]);

// Destructive endpoints that require same-origin check and CSRF protection
const DESTRUCTIVE_PATH_PREFIXES = [
  "/v1/system/emergency-stop",
  "/v1/admin/workers/", // pause, revoke
  "/v1/workers/jobs/", // complete, fail, cancel-ack
  "/v1/approvals/", // decision
  "/v1/jobs/", // cancel, retry
  "/v1/workers/enroll", // one-time, but mutating
  "/v1/objectives", // mutating
];

// Endpoints allowed for cross-origin (read-only safe operations)
const SAFE_CROSS_ORIGIN_PREFIXES = [
  "/health",
  "/ready",
  "/v1/system",
  "/v1/system/hub",
  "/v1/system/events",
  "/v1/workers/next-job",
  "/v1/workers/heartbeat",
  "/v1/admin/workers", // list is read-only
  "/v1/tasks",
  "/v1/jobs",
  "/v1/agents",
  "/v1/divisions",
  "/v1/models",
  "/v1/usage",
  "/v1/approvals", // list is read-only
];

const MAX_BODY_SIZE = 10 * 1024 * 1024; // 10 MB

function jsonError(status: number, code: string, message: string): Response {
  return new Response(JSON.stringify({ error: { code, message } }), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

function safeSegments(segments: string[]): string[] | null {
  for (const segment of segments) {
    if (!segment || segment === "." || segment === "..") return null;
    if (segment.includes("\\") || segment.includes("\0")) return null;
    // Reject double-encoded path traversal attempts
    if (segment.includes("%2e") || segment.includes("%2E")) return null;
  }
  return segments;
}

function isDestructive(path: string): boolean {
  return DESTRUCTIVE_PATH_PREFIXES.some((prefix) => path.startsWith(prefix));
}

function isSafeCrossOrigin(path: string): boolean {
  return SAFE_CROSS_ORIGIN_PREFIXES.some((prefix) => path === prefix || path.startsWith(prefix + "/"));
}

function isSameOrigin(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  const referer = request.headers.get("referer");
  const host = request.headers.get("host");

  if (!origin && !referer) return false; // No origin/referer = suspicious for state-changing

  const target = origin ?? referer;
  if (!target) return false;

  try {
    const targetUrl = new URL(target);
    return targetUrl.host === host;
  } catch {
    return false;
  }
}

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  if (!BRIDGE_URL) {
    return jsonError(
      503,
      "BRIDGE_NOT_CONFIGURED",
      "SUPNUM_BRIDGE_URL is not set. Configure it in the UI server environment and restart.",
    );
  }
  if (!ALLOWED_METHODS.has(request.method)) {
    return new Response(JSON.stringify({ error: { code: "METHOD_NOT_ALLOWED", message: `Method ${request.method} is not allowed.` } }), {
      status: 405,
      headers: {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
        "Allow": Array.from(ALLOWED_METHODS).join(", "),
      },
    });
  }

  const { path } = await context.params;
  const segments = safeSegments(path);
  if (!segments) {
    return jsonError(400, "INVALID_PATH", "Invalid request path.");
  }

  // Reconstruct the full path for security checks
  const fullPath = "/" + segments.join("/");

  // Enforce same-origin for destructive operations
  if (!["GET", "HEAD"].includes(request.method) && isDestructive(fullPath)) {
    if (!isSameOrigin(request)) {
      return jsonError(403, "FORBIDDEN", "Cross-origin requests to destructive endpoints are not allowed.");
    }
  }

  // Enforce Content-Type for mutating requests
  if (!["GET", "HEAD"].includes(request.method)) {
    const contentType = request.headers.get("content-type");
    if (!contentType || !contentType.startsWith("application/json")) {
      return jsonError(415, "UNSUPPORTED_MEDIA_TYPE", "Content-Type must be application/json for mutating requests.");
    }
  }

  const incoming = new URL(request.url);
  const target = `${BRIDGE_URL}/${segments.map(encodeURIComponent).join("/")}${incoming.search}`;

  const headers = new Headers();
  const accept = request.headers.get("accept");
  if (accept) headers.set("Accept", accept);
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("Content-Type", contentType);
  const requestId = request.headers.get("x-request-id");
  if (requestId) headers.set("X-Request-Id", requestId);
  headers.set("X-SupNum-UI", "command-ui");
  if (BRIDGE_TOKEN) headers.set("Authorization", `Bearer ${BRIDGE_TOKEN}`);

  const hasBody = !["GET", "HEAD"].includes(request.method);
  const isEventStream = (accept ?? "").includes("text/event-stream");

  // Read body BEFORE starting the timeout clock to avoid consuming the budget
  let body: ArrayBuffer | undefined;
  if (hasBody) {
    const reader = request.body?.getReader();
    if (reader) {
      const chunks: Uint8Array[] = [];
      let totalSize = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        totalSize += value.length;
        if (totalSize > MAX_BODY_SIZE) {
          return jsonError(413, "PAYLOAD_TOO_LARGE", `Request body exceeds ${MAX_BODY_SIZE} bytes limit.`);
        }
      }
      // Combine chunks
      body = new Uint8Array(totalSize).buffer;
      let offset = 0;
      const view = new Uint8Array(body);
      for (const chunk of chunks) {
        view.set(chunk, offset);
        offset += chunk.length;
      }
    } else {
      body = await request.arrayBuffer();
      if (body.byteLength > MAX_BODY_SIZE) {
        return jsonError(413, "PAYLOAD_TOO_LARGE", `Request body exceeds ${MAX_BODY_SIZE} bytes limit.`);
      }
    }
  }

  const timeoutSignal = isEventStream ? null : AbortSignal.timeout(30_000);
  const signal = timeoutSignal
    ? AbortSignal.any([request.signal, timeoutSignal])
    : request.signal;

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body,
      redirect: "manual",
      cache: "no-store",
      signal,
    });
  } catch (error) {
    if (request.signal.aborted) {
      return new Response(null, { status: 499 });
    }
    const timedOut = error instanceof DOMException && error.name === "TimeoutError";
    return jsonError(
      timedOut ? 504 : 502,
      timedOut ? "BRIDGE_TIMEOUT" : "BRIDGE_UNREACHABLE",
      timedOut
        ? "The bridge did not respond in time."
        : "The bridge is unreachable. Check the hub and SUPNUM_BRIDGE_URL.",
    );
  }

  const responseHeaders = new Headers();
  for (const name of [
    "content-type",
    "cache-control",
    "retry-after",
    "x-request-id",
    "x-ratelimit-remaining",
    "location", // Forward Location header for redirects
  ]) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  responseHeaders.set("Cache-Control", "no-store");
  responseHeaders.set("X-Content-Type-Options", "nosniff");

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
export const HEAD = proxy;