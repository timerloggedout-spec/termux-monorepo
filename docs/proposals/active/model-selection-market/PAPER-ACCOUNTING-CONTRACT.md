# MSM-005 paper accounting contract v1 + cull/pool event extension v2

Implements: MSM-005.A, MSM-005.B, MSM-005.C, MSM-005.D, MSM-005.E, MSM-024. Tracking: #1521, #1526–#1529, #5345. This implementation contract builds on the unmerged #1470 foundation; merge and deployment status: PENDING.

## One market authority

`MarketGraph` owns cards, observational bets, and the opt-in paper account/reservation lifecycle. Its optional `event_path` is a **single local append-only market event stream**, including cards and bets. Use `accounting.py` as the persistence helper for this market; keep the MSM-002 performance ledger separate. Accounting state remains ephemeral until `event_path` is configured. Existing observational APIs and the `observational_until_promote` policy remain unchanged.

The sole asset is `paper_point`: integral, nonredeemable paper points, scale zero. Require positive integer amounts, excluding booleans, at most `2**63 - 1`. Account balances cannot overflow that bound. Open accounts without issuing points; require explicit provenance for every issuance. Keep implicit faucets, provider entitlements, quota consumption, currency, payout multipliers, fees, burns, redemption, signing, chain, testnet, and payment support OUT OF SCOPE.

## Events and identities

Versioned events have a strictly ordered sequence, stable event ID/idempotency key, type, and canonical payload. Creation time is captured once; retries compare intent rather than a newly generated timestamp. Event IDs are unique across the market stream. Require nonempty explicit local actor identities for account owners. Scope this trusted-process API to local use; remote user authentication and multi-tenant authorization remain OUT OF SCOPE.

Cards retain existing MSM-005 card IDs. Paper bets retain their MSM-005 entry IDs and actor classes (`itself`, `others`, `job`); reservation IDs uniquely identify holds and prevent duplicate holds for the same operation. Offers link an existing card, its owner, the payer, and an explicit recipient. Require a reservation and settlement before points move; an offer alone leaves points and ownership unchanged. Validate account ownership and market linkage; model/provider availability remains OUT OF SCOPE.

The supported lifecycle is explicit account opening, attributed issuance, reservation, then exactly one settlement or release. Settlement debits the held amount from its owner and credits an existing recipient account by exactly that amount. Keep card ownership, model scoring, winner selection, and routing unchanged during settlement. Cancel, expiry, void, rejection, tie, and unresolved outcomes are explicit release reasons. Keep settlement explicit; wall-clock auto-settlement and inferred timeouts are UNSUPPORTED. Preserve history during corrections: an active hold may be void-released, and a settled event is final under v1; post-settlement compensating adjustments are UNSUPPORTED.


## Participant culling and consolidation pools — event schema v2

Culling is one atomic event in the existing market journal. Record the participant, stable decision ID, reason, final score snapshot, SHA-256 evidence digest, capture timestamp, target pool, available-balance disposition, and an explicit disposition for every active reservation.

- `available_disposition` is `retain` or `donate`. Donation transfers the participant's available balance into the named `pool:<pool_id>` account. `retain` leaves the balance frozen on the closed participant account. A reservation `refund` releases its hold back to that same paper account; keep the refund within the same paper account; external cash and token payouts remain OUT OF SCOPE.

### Origin residuals and royalties

Keep code-to-legacy residuals in a separate origin-attributed royalty journal (MSM-025, #5350). A derivative artifact, optimized slice, cherry-picked split, or upgrade carries immutable origin lineage and a policy-versioned royalty basis. Record accrual, payable, settlement, reversal, and dispute events against the origin beneficiary. Keep accrued and future royalty claims attached to their origin through participant culling. Cull and pool events transfer eligible participant wallet balances only; they leave royalty payables and origin attribution unchanged. Preserve royalty liabilities during pool donations and distributions. Activate a royalty rate only through an explicitly approved policy version; backtests may compare hypothetical rates as sensitivity inputs, clearly labeled exploratory.
- Every active reservation appears exactly once in `reservation_dispositions`. `refund` releases the hold to the participant; `donate` forfeits the held amount into the pool.
- A cull event closes the participant account to new issuance, reservations, cards, bets, and settlement receipts. Preserve the final score/evidence snapshot and the complete decision in the event payload. Mark the participant's remaining open observational bets as culled while preserving their original journal events.
- When a culled participant is the recipient of another participant's active card offer, refund that hold to its payer. Apply donation only to reservations owned by the culled participant.
- The cull transition updates every affected reservation and linked bet in one journal event. Any missing, duplicate, foreign, or already-terminal reservation aborts the complete transition before append.
- Pool distributions name a stable distribution ID, reason, and explicit recipient/units allocations. Require unique active recipients, bounded integer units, sufficient pool balance, and recipient balance headroom.
- Distribution events debit the pool and credit recipients atomically. Preserve undistributed remainder in the pool for later governed rounds.
- Version 2 events extend the v1 event envelope. Replay accepts v1 market/account events and v2 `cull` / `pool_distribute` events; event type/version mismatches fail closed.
- Every mutation uses the same event ID on retries. Decision IDs and distribution IDs are unique within their respective lifecycle. CSV remains a deterministic projection of the single journal.

Treat the score snapshot as evidence metadata. Record culling authorization in a human-governed decision. Keep allocation weights separate from score evidence. The decision supplies the reason, dispositions, pool, and distribution schedule. Keep scoring/reputation, participant eligibility, and accounting balances as distinct domains.

### Culling and pool CLI

```bash
python3 -m scripts.model_selection_market.cli paper --events /tmp/msm.jsonl cull \
  --participant alice --decision-id season-1-cull-alice --reason cohort_expiry \
  --score 0.42 --evidence-digest <sha256> --pool-id season-1 \
  --available-disposition donate \
  --reservation-dispositions '[{"reservation_id":"hold-1","disposition":"refund"},{"reservation_id":"hold-2","disposition":"donate"}]' \
  --event-id cull-alice

python3 -m scripts.model_selection_market.cli paper --events /tmp/msm.jsonl distribute-pool \
  --pool-id season-1 --distribution-id season-1-awards --reason cohort_awards \
  --allocations '[{"recipient":"bob","units":25},{"recipient":"carol","units":15}]' \
  --event-id season-1-awards
```

Use `retain` plus `refund` dispositions to return value to participants; use `donate` only under the recorded pool policy.


## Invariants and retries

For every accepted event prefix:

- `balance = issued + settlement credits - settlement debits`.
- `reserved = sum(active reservation amounts)`.
- `available = balance - reserved`.
- `0 <= reserved <= balance <= 2**63 - 1`.
- Total balances equal total explicit issuance; reserve/release conserve each balance and settlement conserves the total.

Exact retries of an event ID return its original effect, including after restart or an ambiguous append acknowledgement. Reusing the ID for different intent fails closed. A second terminal event, reserve against insufficient available points, duplicate linked operation, unknown owner, invalid amount, or unsupported asset/version must fail closed before append. A caller reconciles an uncertain write by reopening/replaying and retrying the **same** event ID; creation of a replacement ID for that uncertain write is UNSUPPORTED.

## Local persistence and crash recovery

A local POSIX filesystem with working advisory file locks, append, `fsync`, and atomic rename is required (Linux and Termux). All participating writers use the market API and its lock. Mark shared/network filesystems with unproven locking, external file edits, and hostile processes UNSUPPORTED. Mutations reload under the exclusive lock, validate the complete transition, append a complete framed event and `fsync`, then rebuild state. Reload snapshots under that lock. Keep the event stream as the sole balance authority; independent balance databases and authoritative caches are OUT OF SCOPE.

Restart deterministically replays the stream. Fail closed on corruption, invalid transitions, missing ordering, unsupported versions, and incomplete trailing writes. Preserve these records for investigation; silent discard or repair is UNSUPPORTED. An operator must preserve and investigate a corrupt stream rather than minting replacement events. An append that completed durably before the caller crashed is found by its stable event ID on retry. CSV generation is outside the accounting transaction and can always be retried from durable state.

## Disposable MSM-012 views

MSM-012 CSV v2 preserves the v1 column prefix and observational stake/card/offer rows, then adds a JSON event_payload column so cull decisions, reservation dispositions, and pool allocations remain inspectable. Account/reservation/event rows expose derived balance, reserved, available, event count/digest, and market references. The parser accepts CSV v2, prior CSV v1, and the legacy column prefix. Formula-sensitive strings are escaped. CSV validation and optional comparison against a fresh event-stream projection detect corrupt/stale views. Exports validate fully before atomic replacement and refuse to overwrite their source stream or lock.

Keep CSV editing, viewing, and reading separate from market issuance and settlement. JSON snapshot export remains compatible; mark freshness UNVERIFIED until rebuilt from the authoritative event stream. A source digest identifies the complete event prefix. Treat the CSV as unauthenticated; the digest identifies content; signature status: UNVERIFIED.

## Validation boundary

Synthetic offline tests cover self/peer/job bets, card-linked offers, zero-funded opening, issuance provenance, reserve/settle/release, atomic cull, counterparty refunds, forfeiture, pool distribution, idempotency, CSV v1/v2 parity, wallet promotion gates, invalid amounts, exact/conflicting retries, conservation, process contention, restart, and corrupt tails. Existing market, CSV, performance-ledger and selection regressions remain in the focused run. Required repository gates and exact candidate SHA/test evidence belong in the implementation PR. Classify these as local Linux results; native Android execution, merge, and deployment remain UNVERIFIED.


## Reproducible wire rules and linkage (technical review resolution)

An event is one UTF-8 JSON object followed by a mandatory newline, serialized with Python-compatible `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)`. The sequence starts at one and increases by exactly one under the writer lock; reject booleans as versions or sequences. Event time is an ISO-8601 UTC string captured at initial acceptance. Correlation identifies the reservation for lifecycle events, otherwise the event ID. The `source_digest` is SHA-256 over the concatenation of canonical complete event objects, each followed by a newline, including their version, sequence, metadata, and payload. Use it to identify an event prefix; authentication status: UNVERIFIED. Replay rejects unrecognized events/fields and invalid transition payloads. Append terminal lifecycle events while keeping prior event history immutable.

A bet operation key is the ordered pair `(actor_id, entry_id)`; the legacy `entry_id` alone omits the actor and is insufficient for accounting uniqueness. Different actors may observe the same subject/prediction. V1 permits exactly one paper reservation per actor/entry pair over its lifetime, including after release. Reservation and bet actor, integer stake, entry reference, asset, and status must agree. Keep existing observational bets outside paper funding unless an explicit conversion is implemented and authorized. Require bet settlement to name an existing account explicitly. Assign outcome determination and recipient selection to the trusted local caller; prediction-oracle inference remains OUT OF SCOPE.

An offer operation key is `(card_id, payer, to_owner)`, with one paper reservation over that operation's lifetime in v1. `to_owner` must own the referenced existing card and settlement can credit only that stored recipient. A new counterparty or distinct card is a different operation; mark reopening or repricing a closed identical offer UNSUPPORTED in v1. Keep card ownership unchanged during point settlement. Keep card ownership edits through CSV OUT OF SCOPE.

Report failed or partial writes as failures. A complete event whose acknowledgement was lost is recovered through its event ID. A non-newline-terminated tail or otherwise invalid JSON/order/schema blocks all further accounting and projection from that stream; manual forensic repair is explicitly outside this implementation. New stream creation also requires directory durability. The API cannot distinguish malicious but syntactically valid edits by a process with filesystem write access: trusted local access remains an explicit assumption.

CSV v2 structural validation requires JSON-object event_payload records; v1 and legacy-prefix readers remain supported. CSV structural validation rejects unknown versions/record types, missing headers/required fields, duplicate account/reservation identities, non-integer account amounts, inconsistent `balance - reserved != available`, and mismatched per-row source digest/count. When `view --events` is supplied, the entire CSV must equal a fresh canonical projection of that locked/replayed event prefix; changed rows, missing rows, stale digest/count, reordered rows, or edited amounts fail closed. Without `--events`, viewing validates structure only; freshness and authenticity remain UNVERIFIED. Use this view for inspection; route accounting mutations through the event API. Treat JSON snapshot export as validation of supplied content; provenance remains UNVERIFIED. A generated projection can become stale immediately after another valid writer appends; the next checked view detects that change. Keep CSV non-authoritative.

Independent technical contract review identified linkage/cardinality, append framing, canonical digest, and CSV validation ambiguities; the rules above resolve them before final runtime acceptance. Classify this as an item-scoped implementation review; owner consensus and #1526–#1529 closure remain UNVERIFIED.

## Run locally (synthetic paper points only)

Use the existing unified CLI; every mutation names a stable event ID. Keep the event stream somewhere private outside Git. Keep provider invocation OUT OF SCOPE for these commands:

```bash
python3 -m scripts.model_selection_market.cli paper --events /tmp/msm-market.jsonl open --owner alice --event-id open-alice --issuer fixture --source synthetic --reference demo
python3 -m scripts.model_selection_market.cli paper --events /tmp/msm-market.jsonl open --owner bob --event-id open-bob --issuer fixture --source synthetic --reference demo
python3 -m scripts.model_selection_market.cli paper --events /tmp/msm-market.jsonl issue --owner alice --units 100 --event-id issue-alice --issuer fixture --source synthetic --reference demo
python3 -m scripts.model_selection_market.cli paper --events /tmp/msm-market.jsonl reserve-bet --owner alice --actor-class job --subject-kind job --subject-id offline-fixture --units 25 --reservation-id hold-1 --event-id reserve-1
python3 -m scripts.model_selection_market.cli paper --events /tmp/msm-market.jsonl settle --reservation-id hold-1 --recipient bob --event-id settle-1
python3 -m scripts.model_selection_market.paper_wallet export-events /tmp/msm-market.jsonl /tmp/msm-paper.csv
python3 -m scripts.model_selection_market.paper_wallet view /tmp/msm-paper.csv --events /tmp/msm-market.jsonl
```

`paper status` displays the replayed market; `paper card` registers a card, and `reserve-offer` holds points against that card's owner without transferring it. `paper release --reason cancelled|expired|void|rejected|unresolved|tie` records an explicit release. A repeated command must reuse the same event ID and identical arguments. Classify this as a trusted local simulation interface; custodial wallet, authenticated service, economic market, and redeemable value remain OUT OF SCOPE.
