const REPO = "timerloggedout-spec/termux-monorepo";
const ORIGIN = "https://timerloggedout-spec.github.io";
const CORS = {
  "Access-Control-Allow-Origin": ORIGIN,
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Authorization, Content-Type",
  "Access-Control-Max-Age": "86400",
};
const NO_STORE = { ...CORS, "Cache-Control": "no-store" };

async function gh(path, token) {
  const response = await fetch("https://api.github.com" + path, {
    headers: {
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      Authorization: "Bearer " + token,
      "User-Agent": "admin-graph-live",
    },
  });
  if (!response.ok) throw new Error("GitHub verification failed: " + response.status);
  return response.json();
}

function constantTimeEqual(left, right) {
  const a = new TextEncoder().encode(left);
  const b = new TextEncoder().encode(right);
  if (a.length !== b.length) return false;
  let difference = 0;
  for (let index = 0; index < a.length; index += 1) {
    difference |= a[index] ^ b[index];
  }
  return difference === 0;
}

function parseEventLimit(value) {
  if (value === null || value === "") return 200;
  if (!/^-?\d+$/.test(value)) return 200;
  const parsed = Number(value);
  if (!Number.isSafeInteger(parsed)) return 200;
  return Math.min(400, Math.max(1, parsed));
}

function unauthorized() {
  return new Response("unauthorized", {
    status: 401,
    headers: {
      ...NO_STORE,
      "WWW-Authenticate": 'Bearer realm="admin-graph-live-events"',
    },
  });
}

function readAuthNotConfigured() {
  return Response.json(
    { ok: false, error: "events_read_auth_not_configured" },
    { status: 503, headers: NO_STORE },
  );
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS });
    }

    if (url.pathname === "/health" && request.method === "GET") {
      const row = await env.EVENTS_DB
        .prepare("SELECT COUNT(*) AS n, MAX(received_at) AS latest FROM runtime_events")
        .first();
      return Response.json({ ok: true, repo: REPO, ...row }, { headers: NO_STORE });
    }

    if (url.pathname === "/ingest" && request.method === "POST") {
      const authorization = request.headers.get("Authorization") || "";
      const token = authorization.startsWith("Bearer ") ? authorization.slice(7) : "";
      if (!token) return new Response("unauthorized", { status: 401 });

      let body;
      try {
        body = await request.json();
      } catch {
        return new Response("invalid json", { status: 400 });
      }
      const events = Array.isArray(body.events) ? body.events : [body.event || body];
      if (!events.length || events.length > 100) {
        return new Response("invalid event batch", { status: 400 });
      }
      try {
        for (const event of events) {
          if (
            event.repo !== REPO ||
            !event.run_id ||
            !event.id ||
            !event.event ||
            !event.status
          ) {
            return new Response("invalid event envelope", { status: 400 });
          }
          const run = await gh(
            "/repos/" + REPO + "/actions/runs/" + encodeURIComponent(event.run_id),
            token,
          );
          if (String(run.id) !== String(event.run_id) || run.repository?.full_name !== REPO) {
            return new Response("run does not match repository", { status: 403 });
          }
          if (event.job_id) {
            const job = await gh(
              "/repos/" + REPO + "/actions/jobs/" + encodeURIComponent(event.job_id),
              token,
            );
            if (String(job.run_id) !== String(event.run_id)) {
              return new Response("job/run mismatch", { status: 403 });
            }
          }
          const workflow = run.name || event.workflow || "GitHub Actions";
          const runStatus =
            run.status === "completed" ? run.conclusion || "completed" : run.status || "unknown";
          const runAt = run.updated_at || run.run_started_at || run.created_at || new Date().toISOString();
          const runEventId =
            "workflow:" + run.id + ":" + (run.run_attempt || 1) + ":" + runStatus + ":" + runAt;
          await env.EVENTS_DB.prepare(
            "INSERT OR IGNORE INTO runtime_events (id,kind,event,status,workflow,job,step,repo,run_id,run_attempt,job_id,head_sha,url,occurred_at,received_at,payload) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          )
            .bind(
              runEventId,
              "workflow",
              "workflow_" + runStatus,
              runStatus,
              workflow,
              null,
              null,
              REPO,
              Number(run.id),
              Number(run.run_attempt || 1),
              null,
              run.head_sha || null,
              run.html_url || null,
              String(runAt),
              new Date().toISOString(),
              JSON.stringify({ workflow_path: run.path || null, actor: event.actor || null }),
            )
            .run();
          await env.EVENTS_DB.prepare(
            "INSERT OR IGNORE INTO runtime_events (id,kind,event,status,workflow,job,step,repo,run_id,run_attempt,job_id,head_sha,url,occurred_at,received_at,payload) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          )
            .bind(
              String(event.id),
              String(event.kind || "job"),
              String(event.event),
              String(event.status),
              String(workflow),
              event.job || null,
              event.step || null,
              REPO,
              Number(event.run_id),
              Number(event.run_attempt || run.run_attempt || 1),
              event.job_id ? Number(event.job_id) : null,
              event.head_sha || run.head_sha || null,
              event.url || run.html_url || null,
              String(event.occurred_at || new Date().toISOString()),
              new Date().toISOString(),
              JSON.stringify({ actor: event.actor || null }),
            )
            .run();
        }
        return Response.json(
          { ok: true, accepted: events.length },
          { headers: NO_STORE },
        );
      } catch (error) {
        return Response.json(
          {
            ok: false,
            error: "verification_or_storage_failed",
            message: String(error.message || error),
          },
          { status: 502, headers: CORS },
        );
      }
    }

    if (url.pathname === "/events" && request.method === "GET") {
      const expectedToken = env.EVENTS_READ_TOKEN;
      if (typeof expectedToken !== "string" || expectedToken.length < 32) {
        return readAuthNotConfigured();
      }
      const authorization = request.headers.get("Authorization") || "";
      const suppliedToken = authorization.startsWith("Bearer ")
        ? authorization.slice(7)
        : "";
      if (!suppliedToken || !constantTimeEqual(suppliedToken, expectedToken)) {
        return unauthorized();
      }

      try {
        const limit = parseEventLimit(url.searchParams.get("limit"));
        const rows = await env.EVENTS_DB
          .prepare(
            "SELECT id,kind,event,status,workflow,job,step,repo,run_id,run_attempt,job_id,head_sha,url,occurred_at,received_at FROM runtime_events ORDER BY occurred_at DESC, id DESC LIMIT ?",
          )
          .bind(limit)
          .all();
        return Response.json(
          {
            schema: "admin-graph-live-events/v1",
            source: "GitHub Actions workflow_job observer + API-backed workflow-run reconciler",
            repo: REPO,
            generated_at: new Date().toISOString(),
            poll_hint_ms: 5000,
            events: (rows.results || []).reverse(),
          },
          { headers: NO_STORE },
        );
      } catch {
        return Response.json(
          { ok: false, error: "events_read_failed" },
          { status: 502, headers: NO_STORE },
        );
      }
    }

    return new Response("not found", { status: 404 });
  },
};
