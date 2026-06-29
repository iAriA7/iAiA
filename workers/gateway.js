/**
 * PyraClaw Sovereign Gateway — Cloudflare Worker
 * Patent: PCT/EP2025/080977 | US 19/541,276 | ORCID: 0009-0001-9561-5483
 *
 * Responsibilities:
 *   • GET /           → serve static/index.html
 *   • GET /dashboard  → serve static/index.html
 *   • /api/*          → proxy to GATEWAY_ORIGIN (FastAPI backend)
 *   • KV edge cache for /api/services (5 s TTL)
 *   • EU AI Act compliance headers on all responses
 */

const COMPLIANCE_HEADERS = {
  "X-PyraClaw-Patent":        "PCT/EP2025/080977",
  "X-PyraClaw-ORCID":         "0009-0001-9561-5483",
  "X-EU-AI-Act":              "2024/1689",
  "X-Content-Type-Options":   "nosniff",
  "X-Frame-Options":          "DENY",
  "Referrer-Policy":          "strict-origin-when-cross-origin",
};

const HEALTH_CACHE_TTL = 5; // seconds

/** Inject compliance headers into any Response */
function withHeaders(response) {
  const res = new Response(response.body, response);
  for (const [k, v] of Object.entries(COMPLIANCE_HEADERS)) {
    res.headers.set(k, v);
  }
  return res;
}

/** Serve the dashboard HTML from the FastAPI backend's static mount */
async function serveIndex(request, env) {
  const origin = env.GATEWAY_ORIGIN || "http://localhost:8000";
  const indexUrl = origin + "/static/index.html";
  let body, status;
  try {
    const r = await fetch(indexUrl);
    body = await r.text();
    status = r.ok ? 200 : r.status;
  } catch {
    body = "<h1>PyraClaw Gateway</h1><p>Static assets temporarily unavailable.</p>";
    status = 503;
  }
  return withHeaders(new Response(body, {
    status,
    headers: { "Content-Type": "text/html;charset=UTF-8" },
  }));
}

/** Proxy /api/* to the FastAPI backend, with KV caching for health endpoint */
async function proxyApi(request, env) {
  const origin = env.GATEWAY_ORIGIN || "http://localhost:8000";
  const url = new URL(request.url);
  const targetUrl = origin + url.pathname + url.search;

  // Edge cache for /api/services (read-heavy, low-latency health mirror)
  const isServicesPoll =
    url.pathname === "/api/services" && request.method === "GET";

  if (isServicesPoll && env.HEALTH_CACHE) {
    const cached = await env.HEALTH_CACHE.get("services_snapshot");
    if (cached) {
      return withHeaders(new Response(cached, {
        headers: { "Content-Type": "application/json", "X-Cache": "HIT" },
      }));
    }
  }

  const backendReq = new Request(targetUrl, {
    method: request.method,
    headers: request.headers,
    body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body,
    redirect: "follow",
  });

  let backendRes;
  try {
    backendRes = await fetch(backendReq);
  } catch (err) {
    return withHeaders(new Response(
      JSON.stringify({ error: "Gateway unreachable", detail: err.message }),
      { status: 503, headers: { "Content-Type": "application/json" } },
    ));
  }

  // Populate KV cache for health endpoint on successful responses
  if (isServicesPoll && env.HEALTH_CACHE && backendRes.ok) {
    const text = await backendRes.clone().text();
    await env.HEALTH_CACHE.put("services_snapshot", text, {
      expirationTtl: HEALTH_CACHE_TTL,
    });
  }

  const proxied = new Response(backendRes.body, {
    status: backendRes.status,
    statusText: backendRes.statusText,
    headers: backendRes.headers,
  });
  return withHeaders(proxied);
}

export default {
  async fetch(request, env) {
    const { method, url } = request;
    const { pathname } = new URL(url);

    // Static dashboard
    if (method === "GET" && (pathname === "/" || pathname === "/dashboard")) {
      return serveIndex(request, env);
    }

    // API proxy
    if (pathname.startsWith("/api/") || pathname.startsWith("/health")) {
      return proxyApi(request, env);
    }

    // 404 for everything else
    return withHeaders(new Response(
      JSON.stringify({ error: "Not found", path: pathname }),
      { status: 404, headers: { "Content-Type": "application/json" } },
    ));
  },
};
