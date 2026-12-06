# Architecture category comparison

**Purpose:** compare systems by architectural responsibility as the integration ecosystem grows. This cross-cutting view complements the focused [CEEL platform comparison](PLATFORM-COMPARISON.md).

## Comparison matrix template

| Candidate | Category ID | Responsibility / boundary | Interfaces | Evidence state | Deployment / version | Data authority | Identity / scopes | Failure and recovery | Privacy / retention | Cost | Portability | Validation evidence | Open questions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <system-id> | <category-id> | <role and boundary> | <protocols/contracts> | <explicit state> | <pinned deployment/version> | <source of truth> | <least-privilege scopes> | <retry, idempotency, recovery> | <classification, retention> | <observed or unknown> | <export/self-host/lock-in> | <path, SHA, run> | <pending questions> |

## Shared comparison dimensions

1. Responsibility fit and category boundary.
2. Protocol/interface compatibility and integration effort.
3. Deployment topology, version pinning and operational ownership.
4. Data authority, provenance, lineage and export portability.
5. Identity, authorization scopes and secret custody.
6. Reliability, rate limits, failure isolation, retries and recovery.
7. Privacy classification, redaction, retention and residency.
8. Cost, quotas, operator effort and maintenance burden.
9. Validation depth: fixture → adapter → intended runtime → end-to-end → production.
10. Dependencies, overlap, complementarity and migration constraints.

## Decision discipline

- Compare systems that share a responsibility; document cross-category dependencies separately.
- Preserve complementary roles and multi-category membership.
- Record a winner only when the same workload, evidence standard and constraints support the decision.
- Keep unknowns visible; catalogue presence and session tool visibility are discovery evidence only.
- Record dated source references and exact repository evidence for each status.

## Category catalogue

Use [ARCHITECTURE-CATEGORIES.md](ARCHITECTURE-CATEGORIES.md) as category authority and [architecture-categories.json](architecture-categories.json) for automation. Add categories through the schema-backed extension process.
