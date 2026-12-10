# `admin-graph-live` Worker

`worker.mjs` is the version-controlled source mirror for the deployed Cloudflare Worker `admin-graph-live`. The live script was read-only inspected on 2026-12-10; its current D1 binding is `EVENTS_DB`. This source applies fail-closed Bearer authentication to `GET /events` while preserving the existing authenticated `/ingest` and summary-only `/health` behavior.

## `/events` access contract

Set a distinct Cloudflare Worker secret named `EVENTS_READ_TOKEN` before deployment. Use at least 32 characters of high-entropy random material (for example, generate 32 random bytes and encode them as hex). Return `503` before any D1 query when the secret is absent or shorter than 32 characters; return `401` for a missing or incorrect Bearer credential. The response uses `Cache-Control: no-store` and carries the existing GitHub Pages CORS origin.

Keep the token in Cloudflare secret storage and a trusted server-side reader. Store it outside this repository, GitHub Pages bundles, and browser JavaScript. The checked-in `apps/tribute-dashboard/admin-graph.html` currently shows QUE producer snapshots; its code path targets the QUE producer rather than this Worker or `/events`. External clients may rely on the current public route, so inventory them and arrange token delivery before deployment. Keep `/health` public; it returns only the count/latest-received summary and excludes event rows.

Keep D1 binding name `EVENTS_DB` during deployment. This PR supplies source and tests. Configure the secret and deploy through the existing Cloudflare procedure after review and secret setup.

## Local tests

```sh
node --test ops/cloudflare/admin-graph-live/worker.test.mjs
```
