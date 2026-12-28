import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

type Context = { params: Promise<{ path: string[] }> };

const read = /^(state|mcp\/tools)$/;
const write =
  /^(tasks|attacks\/(impersonation|fake_reviews|bad_work)|control\/(stop|resume)|agents\/[a-z0-9-]+\/enabled|mcp\/call)$/;

function json(data: unknown, status = 200) {
  return NextResponse.json(data, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}

async function proxy(req: NextRequest, context: Context) {
  const path = (await context.params).path.join("/");
  if (!(req.method === "GET" ? read : write).test(path)) {
    return json({ detail: "Unknown endpoint" }, 404);
  }

  if (req.method === "POST") {
    const origin = req.headers.get("origin");
    if (origin) {
      try {
        if (new URL(origin).host !== req.headers.get("host")) {
          return json({ detail: "Cross-origin command denied" }, 403);
        }
      } catch {
        return json({ detail: "Invalid origin" }, 403);
      }
    }
    if (!req.headers.get("content-type")?.startsWith("application/json")) {
      return json({ detail: "JSON body required" }, 415);
    }
  }

  const code = process.env.DEMO_ACCESS_CODE?.trim();
  if (code && req.headers.get("x-demo-code")?.trim() !== code) {
    return json({ detail: "Demo access code required", code: "DEMO_AUTH" }, 401);
  }

  const base = process.env.BACKEND_URL?.trim() || "http://127.0.0.1:8000";
  const token = process.env.BACKEND_TOKEN?.trim();

  try {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      "X-ProofMesh": "operator",
      Accept: "application/json",
    };
    if (token) headers.Authorization = "Bearer " + token;

    const body = req.method === "POST" ? await req.text() : undefined;
    if (body && body.length > 100000) {
      return json({ detail: "Request too large" }, 413);
    }

    const response = await fetch(base.replace(/\/$/, "") + "/api/" + path, {
      method: req.method,
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(req.method === "GET" ? 20000 : 45000),
    });

    const responseText = await response.text();
    if ([429, 502, 503, 504].includes(response.status)) {
      return json({
        detail: req.method === "GET"
          ? "Backend temporarily unavailable. Automatic reconnect will continue."
          : "Command outcome is unknown. Refresh and inspect the activity before repeating it.",
        code: "UPSTREAM_TRANSIENT",
      }, response.status);
    }

    // Render may return HTML during cold starts or upstream failures.
    // Never label an arbitrary upstream response as JSON.
    let data: unknown;
    try {
      data = JSON.parse(responseText);
    } catch {
      return json(
        {
          detail: req.method === "GET" ? "Backend returned a non-JSON response. Reconnecting automatically." : "Command outcome is unknown. Refresh and inspect the activity before repeating it.",
          code: "UPSTREAM_NON_JSON",
        },
        502,
      );
    }

    // An operator-token mismatch is different from an invalid demo access code.
    if (response.status === 401) {
      return json(
        {
          detail: "Backend token rejected. Verify BACKEND_TOKEN on Vercel matches PROOFMESH_OPERATOR_TOKEN on Render.",
          code: "BACKEND_AUTH",
        },
        502,
      );
    }
    return json(data, response.status);
  } catch {
    return json(
      {
        detail: req.method === "GET" ? "Backend unavailable or waking up. Reconnecting automatically." : "Command outcome is unknown. Refresh and inspect the activity before repeating it.",
        code: "BACKEND_UNAVAILABLE",
      },
      503,
    );
  }
}

export const GET = proxy;
export const POST = proxy;
