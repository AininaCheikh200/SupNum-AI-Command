import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export function GET() {
  return NextResponse.json({
    status: "ok",
    service: "supnum-command-ui",
    bridge_configured: Boolean(process.env.SUPNUM_BRIDGE_URL),
    environment: process.env.SUPNUM_ENVIRONMENT ?? null,
  });
}
