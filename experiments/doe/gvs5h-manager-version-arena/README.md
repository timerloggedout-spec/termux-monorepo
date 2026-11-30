# GVS5H Manager Version Arena

**State:** candidate design · independent competitive comparison · dispatch held  
**Campaign:** `gvs5h-manager-version-arena`  
**Reference:** `slee-persis/GVS5H@40ec3d29a809e0c0a64a4f360fae3085d8f2464f`

## Objective

Run a standalone, paired competition between the incumbent manager policy and the repository-native `gvs5h-ledger-v1` policy. The campaign estimates the manager-version effect under matched tasks, identical Scout-selected rosters, equal resource ceilings, and a frozen evaluation contract.

This campaign is a sibling of `gvs5h-ledger-pool-tournament`. The sibling factorial campaign studies manager policy × team composition. This arena holds roster composition constant within each pair and isolates manager version as its sole treatment factor.

## Competitive versions

| Version | Role | Contract |
|---|---|---|
| `incumbent-native` | baseline | Frozen incumbent manager policy and current execution path |
| `gvs5h-ledger-v1` | candidate | Manager plan + bounded task ledger; serial fresh-context workers; shared ledger + one assigned task per worker; manager integration; deterministic verifier feedback |

The five-worker-turn cap is a repository pilot budget choice. The source paper's benchmark outcomes carry zero prior weight in local standings.

## Pairing protocol

1. Freeze task IDs, task hashes, rubric, environment/tool fingerprints, policy revisions, and equal resource ceilings.
2. Scout selects one eligible roster for each block from the live DoE pool feed.
3. Reuse the exact roster and configured worker instance keys across both versions.
4. Clone the same initial task workspace into isolated per-version workspaces.
5. Randomize version order inside each pair with the existing `mvt_shuffle` mechanism.
6. Execute both versions through the existing Scout → Mesh → dispatch path.
7. Run deterministic verification first; retain every terminal, failed, blocked, skipped, and censored observation.
8. Join paired outcomes by campaign, cohort, task, repetition, team, and pool snapshot revision.

The pre-registered minimum is 30 completed matched pairs. Apply the standing DoE family significance and minority-count rules, with sequential extensions governed by a pre-registered stopping rule.

## Scoring

Primary outcomes: deterministic correctness and integrated task acceptance.

Secondary outcomes: time-to-integration, measured tokens and cost, tool calls, worker turns, feedback cycles, retries, conflicts, human interventions, provider/model failures, task complexity, attribution confidence, and Scout selection quality.

Manager-version, manager-instance, worker-instance, task-class, and team evidence retain separate strata. Team n and posterior remain independent of member n and posterior. Missing evidence stays unscored.

## Admission

Live dispatch remains held pending fresh arm census, pool cadence, a complete published ledger snapshot, eligible participants, source-grounded specialty data, frozen cohort and policy artifacts, configured-instance stamps, and equal budgets.

The last inspected pool feed reports zero eligible arms and an unavailable ledger snapshot. The separate endpoint diagnostic is retained as its own observation epoch. The arena remains a candidate design until the existing pool/quota owners publish fresh admission evidence.

## Contracts

- `DESIGN.json` — complete paired tournament pre-registration.
- `../../../docs/research/MANAGER-TOURNAMENT-CONTRACT.md` — manager comparison protocol.
- `../../../docs/research/AGENT-EVIDENCE-CONTRACT.md` — canonical event evidence.
- `../../../docs/ops/corpus/EXPERIMENT.schema.json` — one EXPERIMENT record per invocation.
- `../../../docs/ops/GVS5H-DOE-POOL-TOURNAMENT-INTEGRATION.md` — source and architecture mapping.

**Disposition:** independent campaign design recorded; execution, winner, and standings remain `NOT_ESTABLISHED`.

## Offline adapter inputs and outputs

- `COHORT.schema.json` defines the frozen task cohort and configured-instance stamp envelope.
- `COHORT.template.json` is a structural template; its `template` state remains a planning aid until all cohort fields and stamps are frozen.
- `scripts/doe/pool_tournament_adapter.py plan` validates the pool feed, source digests, published snapshot, record-stated specialty assignments, and manager/worker instance keys. It emits versioned requests for Scout.
- `scripts/doe/pool_tournament_adapter.py record` converts supplied manager/worker invocation outcomes into one existing EXPERIMENT record per invocation and a descriptive pair-coverage summary.

Planning requires a pool feed and census with age ≤48 hours, plus a complete published ledger snapshot with age ≤1 hour. The adapter also verifies source-file digests and the source-recorded specialty table. Both manager versions must share provider, model, inference-settings ref/hash, tools manifest, role, moniker, and context; policy-specific prompt hashes and resulting instance keys may differ. Manager and worker stamps are recomputed with `scripts/doe/instance_key.py`.

The adapter runs offline. Its plan records `provider_dispatch=false` and `dispatch_calls=0`; Scout retains selection authority and execution remains on Mesh and existing dispatch workflows.

### Frozen cohort fields

The cohort manifest freezes the baseline/candidate commit SHAs, manager policy artifact refs and SHA-256 values, shared manager provider/model and non-policy inference-settings ref/hash, task family and difficulty, task refs and content hashes, rubric ref/hash, environment fingerprint, tool-inventory hash, equal per-run resource ceilings, configured manager/worker stamps, randomization seed, and repetitions. A single shared resource-ceiling object applies to both versions in each pair.

The cohort template carries `cohort_state: "template"`. Set `cohort_state: "frozen"` only after every required field and stamp has been populated and reviewed. The schema enforces the frozen contract.

Eligible pool arms without source-recorded specialty evidence are excluded from Scout candidate lists and listed in the plan's `excluded_arms`. Each selected roster member must have a matching configured-instance key and specialty assignment.

### CLI

Run after the pool owner publishes a fresh pool-cadence feed and complete ledger snapshot, and after the cohort manifest is frozen:

```bash
python scripts/doe/pool_tournament_adapter.py plan \
  --snapshot ops/que/feeds/ledger-snapshot.json \
  --cohort experiments/doe/gvs5h-manager-version-arena/COHORT.json \
  --now 2026-11-30T22:00:00Z \
  --out artifacts/gvs5h-manager-version-arena/PLAN.json

python scripts/doe/pool_tournament_adapter.py record \
  --cohort experiments/doe/gvs5h-manager-version-arena/COHORT.json \
  --plan artifacts/gvs5h-manager-version-arena/PLAN.json \
  --results artifacts/gvs5h-manager-version-arena/results.jsonl \
  --out-dir artifacts/gvs5h-manager-version-arena/records
```

The plan command requires the pool feed, arm census, and ledger snapshot to meet their freshness windows and verifies all source digests. Record rows carry the Scout roster, team key, roster digest, invocation identity, observed version order, status, provenance, confidence, and scalar outcome metrics. The record command validates every emitted record against the repository EXPERIMENT schema and reports pair coverage plus order audit; winner and promotion decisions remain with the pre-registered evaluation gate.

### Invocation result JSONL contract

Each JSONL row represents one manager or worker invocation. Required fields: `pair_id`, `task_id`, `manager_version`, `invocation_id`, `invocation_role`, `observed_order_index` (0 or 1), `team_key`, `roster`, `roster_digest`, `scout_id`, timezone-aware `observed_at`, `status`, `provenance`, and `confidence`. Worker rows also carry `arm_id` and `worker_index`. Optional fields include `outcome`, allowlisted scalar `metrics`, and URI `evidence_refs`.

Each roster entry has exactly `arm_id`, `instance_key`, and `specialty`. The roster digest is SHA-256 over the roster sorted by `arm_id`, serialized as canonical JSON with sorted keys and compact separators. Every invocation in a matched pair carries the same `team_key` and roster digest. The adapter verifies the observed version order, source-backed specialty, worker instance keys, and the repository EXPERIMENT schema.
Repo-relative task, rubric, manager-policy, and manager-inference refs are SHA-256 checked against their files before plan generation. Scoped refs retain their declared digest as the external source identity.
The adapter derives `team_composition` from the selected roster's source-recorded specialties and stores it as a block in every invocation record. Composition remains constant within each matched pair.
