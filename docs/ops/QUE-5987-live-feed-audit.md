# QUE #5987 — source-feed audit handoff

Audit date: 2026-12-03  
Branch: `chatgpt/wager-feeds-5987`

The published canonical source book feed at `ops/agentic-gambling/book/book-feed.json` lacked `generated_at`. The repair branch stamps that source output. The paired Moneyball PR stamps the Moneyball book, pools, wallets, and settlement outputs, and its pools generator/validator repair handles card-reference semantics.

The published pools population has 693 rows. Four grandfathered rows carry resolvable card IDs (`actuary-moneyball`, `codehound`, `devinforge`, `heyvern`); 689 generic pools have no established card relationship. The paired Moneyball validator accepts those generic rows and validates explicit non-null references.

The repair branch also synchronizes:
- `apps/tribute-dashboard/data/pools-feed.json`
- `tests/fixtures/pools-feed.fixture.json`

Static checks previously confirmed byte-for-byte parity between these two mirrors and the regenerated Moneyball pools feed, plus ledger provenance of 717 events at head sequence 717.

This is a static source audit. The Python test suites and wallet-ledger verification remain pending execution.
