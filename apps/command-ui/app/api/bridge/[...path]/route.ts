import type { NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BRIDGE_URL = (process.env.SUPNUM_BRIDGE_URL ?? "").replace(/\/+$/, "");
const BRIDGE_TOKEN = process.env.SUPNUM_BRIDGE_TOKEN ?? "";

const ALLOWED_METHODS = new Set(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"]);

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
  }
  return segments;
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
    return jsonError(405, "METHOD_NOT_ALLOWED", `Method ${request.method} is not allowed.`);
  }

  const { path } = await context.params;
  const segments = safeSegments(path);
  if (!segments) {
    return jsonError(400, "INVALID_PATH", "Invalid request path.");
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
  const body = hasBody ? await request.arrayBuffer() : undefined;
  const isEventStream = (accept ?? "").includes("text/event-stream");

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
