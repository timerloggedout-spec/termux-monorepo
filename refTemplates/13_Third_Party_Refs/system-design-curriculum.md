# System Design Curriculum (Zachary Huang) — refTemplates concept-reference entry

- **What:** A 44-minute system-design primer that builds one system up piece by piece — "Give Me 44 Minutes, I'll Make System Design Click Forever" (Zachary Huang, 2026-11-26, 2622s): https://www.youtube.com/watch?v=AhPWujejHCs · no-SFX version: https://youtu.be/S7KzmjEnCs8
- **Author:** Zachary Huang — Member of Technical Staff, Microsoft AI (LLM Agent Post-training); prev. Microsoft Research, Databricks; PhD Columbia. GitHub: https://github.com/zachary62 · Substack: https://zacharyhuang.substack.com/
- **Companion book (paid, reference only — no CC material taken):** *Crack Any Codebase with AI* (Manning): https://www.manning.com/books/crack-any-codebase-with-ai
- **Transcript:** PENDING — YouTube caption endpoint returned HTTP 429 on 2026-12-08; not retried per rate-limit stop rule. Metadata, description and chapter map captured in full.
- **Status (QUE #5591 standing mandate):** INTAKE ONLY — concept reference, never a dependency.

## Chapter map (index)

| Time | Topic |
|---|---|
| 01:17 | One request: client, server and database |
| 03:49 | Scaling out: load balancers + stateless servers |
| 08:21 | Indexes + caching |
| 13:30 | Replicas + sharding |
| 19:59 | Object storage + CDNs |
| 23:42 | Message queues |
| 26:32 | Idempotency |
| 32:45 | Rate limiting |
| 34:47 | Timeouts, retries, circuit breakers + monitoring |
| 41:36 | The whole system |

## Fit with the fleet

- The vocabulary maps directly onto fleet machinery: stateless workers + queues (QUE dispatch), idempotency (dispatch/receipt dedup), rate limiting + pre-flight headroom (quota law), timeouts/retries/circuit breakers (watchdog + escalation discipline), replicas/sharding (mesh surfaces), object storage + CDN (Pages/feed publishing). Useful as a shared-language reference when speccing those surfaces; concepts only — no design is adopted by this intake.
