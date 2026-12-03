# QUE #6011 — GitHub Pages machinery table

**Verification window:** 2026-12-03 17:09Z–22:04Z  
**Scope:** `https://timerloggedout-spec.github.io/` Pages surfaces, including the separately published `/flywheel/` surface.  
**Method:** specialist live-browser evidence from #6011 comments 7386171647 and 7386200072; fresh page-content fetches; source-feed reads from the Pages repository `main` and monorepo `master`. HTTP 200 is the specialist's recorded navigation result. Feed blob SHAs below pin the data snapshots.  
**Render limitation:** a second browser pass (run `f332a66f-ad82-4edd-9372-707bb511db3f`) completed with an empty structured result after the browser provider exhausted its wallet. Current generated feeds were independently read from GitHub; current browser rendering for changed feed counts remains pending.

## Surface table

| Surface | Source feed | generated_at | Render state | Defect |
|---|---|---|---|---|
| [Org-site root](https://timerloggedout-spec.github.io/) | `data/traffic-feed.json` · Pages repo blob `cd661256dcc31e5008cede1ace291006cd684a1d` | `2026-12-02T07:04:52Z` | **200** · page content renders. Specialist browser observed the traffic widget persist at “Loading the traffic record…”; source JSON currently returns 3 views / 3 uniques. Feed age ≈39h at verification. | Widget-side loader/fetch resolution defect while the feed exists; traffic feed freshness is a separate aging condition. |
| [Flywheel Comms](https://timerloggedout-spec.github.io/flywheel/) | `flywheel/feed.json` · Pages repo blob `3661823b26cc70286f43bc5024b508a2828cb65a` | `2026-12-03T16:35:08Z` | **200** · specialist browser rendered 33 channel rows and showed the feed timestamp; feed contains 33 channels / 28 peers. | 3 FLY-020 activity entries render as `[object Object]` (QUE #6006 / Pages PR #55). |
| [LANE-MATRIX](https://timerloggedout-spec.github.io/matrix/) | Primary: `https://raw.githubusercontent.com/timerloggedout-spec/termux-monorepo/master/docs/ops/generated/lane-matrix-status.json`; fallbacks: `./data/lane-matrix-status.json`, `/matrix/data/lane-matrix-status.json` · blob `e87c8c7a1bff2d74e7f7f27a37f2811afec6c510` | `observed_at=2026-12-03T21:05:34Z` (feed schema uses `observed_at`) | **200** · specialist browser rendered 606 PR rows at 16:41:31Z. Latest source snapshot now contains 620 open PR rows. | No confirmed page defect; current 620-row snapshot awaits a fresh browser row-count recheck. 606→620 is source-feed movement. |
| [Delphi Oracle](https://timerloggedout-spec.github.io/delphi-oracle/) | Static page + project receipt `evidence/demo-run.json` (Delphi Oracle project source) | `∅` — static release page | **200** · content-bearing page; v1.0.0 and evidence/receipt explanation visible in page extraction. | ∅ observed. |
| [Repo+Story](https://timerloggedout-spec.github.io/repo-story/) | Static page / repository-history narrative; no runtime feed identified | `∅` — static page | **200** · content-bearing page recorded by specialist availability sweep and page fetch. | ∅ observed. |
| [StudySprint](https://timerloggedout-spec.github.io/studysprint/) | Static project landing page; no runtime feed identified | `∅` — static page | **200** · landing content and project links present. | ∅ observed. |
| [StudySprint web app](https://timerloggedout-spec.github.io/studysprint/web/) | Static web-app assets and bundled/local course state; no page-level generated feed identified | `∅` — app surface | **200** · app sections and controls present (Today, Plan, Reader, SR Review, Memory, Calendar, Routes, Ingest). | ∅ observed in available page evidence; live course-state hydration was not independently browser-confirmed in the second pass. |
| [termux-monorepo project hub](https://timerloggedout-spec.github.io/termux-monorepo/) | Static project-hub HTML; source authority links to `timerloggedout-spec/termux-monorepo` | `∅` — static page | **200** · site map, project-source links, and hub guidance present. | ∅ observed. |
| [Tribute dashboard](https://timerloggedout-spec.github.io/tribute/) | Primary: `docs/ops/generated/tribute-status.json` · blob `3530552af2323236339c44d2a615220f6c888a75`; page fallback: `tribute/data/status.json` · blob `e02adbe12e55ecea9d4f59fd8764c16b6a60ff87` | Primary `2026-12-03T21:58:58Z`; published fallback `2026-12-03T22:04:27Z` | **200** · content and control-surface structure present. Page code loads the primary generated status feed, with local published fallback. Independent current rendered row count for this URL is unrecorded. | ∅ confirmed; current JS-rendered board count awaits an independent browser pass. |
| [Help-Wanted board](https://timerloggedout-spec.github.io/help-wanted/) | Same generated status feed as Tribute: primary `docs/ops/generated/tribute-status.json`; local fallback `help-wanted/data/status.json` · blob `e02adbe12e55ecea9d4f59fd8764c16b6a60ff87` | Primary `2026-12-03T21:58:58Z`; published fallback `2026-12-03T22:04:27Z` | **200** · specialist browser rendered the live board; feed stamp observed at 16:54:45Z. Latest source snapshot: 3,962 receipts, 132 tribute records, 107 issue groups, 7 foreign open PRs. | ∅ observed in the specialist render; current 21:58Z feed render awaits a fresh browser pass. |
| [Free-Tier Use Value](https://timerloggedout-spec.github.io/tribute/free-tier-value.html) | `tribute/data/free-tier-value.json` · Pages repo blob `e7fe4bf840cc9d5b1b530c4211d22a3ac97a1f55` | `2026-10-23T00:00:00Z` | Specialist browser rendered the page; price table flags **STALE** and session ledger renders explicit **NO-DATA**. HTTP status code was not separately stamped. Snapshot contains 4 pricing rows and 0 sessions. | Session feed stale since 2026-10-23; tracked data gap QUE #1588 (Basksweep-validated session export). Data gap, not page outage. |
| [Videos](https://timerloggedout-spec.github.io/videos.html) | Static video index HTML; no runtime feed identified | `∅` — static page | **200** · content-bearing page included in specialist availability sweep. | ∅ observed. |

## Feed and publication evidence

| Evidence | Recorded value |
|---|---|
| Pages repository | `timerloggedout-spec/timerloggedout-spec.github.io` · branch `main` |
| Pages publication posture | Source `main /` · legacy builder · status `built` · HTTPS enforced · latest 3 builds `built` with `err=none` (specialist check 2026-12-03 17:09Z–17:12Z) |
| Monorepo source | `timerloggedout-spec/termux-monorepo` · branch `master` |
| Traffic feed | `generated_at=2026-12-02T07:04:52Z` · `views.count=3` · `views.uniques=3` |
| Flywheel feed | `generated_at=2026-12-03T16:35:08Z` · 33 channels · 28 peers |
| LANE-MATRIX feed | `observed_at=2026-12-03T21:05:34Z` · 620 open PR rows |
| Tribute / Help-Wanted primary feed | `generated_at=2026-12-03T21:58:58Z` · 3,962 receipts · 132 tributes · 107 issue groups |
| Tribute / Help-Wanted published fallback | `generated_at=2026-12-03T22:04:27Z` · same 3,962 receipt / 132 tribute / 107 issue counts |
| Free-tier value feed | `generated_at=2026-10-23T00:00:00Z` · 4 pricing rows · 0 session rows |

## QUE #6011 execution record

| Field | Receipt |
|---|---|
| Admission | Actions run [47159491783](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47159491783) · tier 3 · route `project-task-dispatch.yml` |
| Claim | `2026-12-03T17:38:11Z` · watchdog auto-claim · resolved operator provider `repo-machinery` · claimant `dispatch-executor` · rank 2 / score 10.03 |
| Repair dispatch | Actions run [47165519421](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47165519421) · route `build-dispatch` · arm `baseten-gpt-oss` · provider/model `baseten / openai/gpt-oss-120b` · quota class `escalation` · started `2026-12-03T17:46:45Z` |
| Outcome | **FAILED** · builder step produced no completion evidence; dispatch converted the empty-success result to failure and surfaced the builder-step error. |
| #6010 gate fields | Provider/model, Actions run ID, and route class recorded above; pre-flight headroom stamp `∅`; successful post-repair instance/verification receipt `∅`. |
| Repair state | No repair commit or successful repair receipt recorded in #6011. The root traffic-widget and FLY-020 render defects remain identified repair candidates; the free-tier session feed remains the known #1588 data gap. |

## Interpretation and next state

- **Availability:** 11 primary surfaces carry specialist-recorded HTTP 200 evidence; the Free-Tier Use Value child page was successfully browser-rendered, with its HTTP status code unrecorded. Page-content fetches returned content for the 10-URL primary batch.
- **Rendering:** live browser evidence explicitly confirms Flywheel, LANE-MATRIX, Help-Wanted, and Free-Tier Use Value behavior at the specialist timestamps. The root traffic widget defect and three FLY-020 malformed activity entries are explicit render defects.
- **Freshness:** evaluate each feed's own timestamp. Root traffic and Free-Tier Use Value are stale data states; their page HTTP availability remains 200.
- **Current delta:** LANE-MATRIX source moved from 606 rendered rows at 16:41:31Z to 620 rows in the 21:05:34Z source snapshot. Tribute/Help-Wanted primary status feed advanced to 21:58:58Z; the published local copy is 22:04:27Z.
- **Execution:** #6011 repair dispatch failed. Keep #6011 open for the machinery repair + post-repair 200/render verification and complete the missing #6010 pre-flight stamp before recording completion.

∎ Evidence table assembled from #6011 specialist comments 7386171647 / 7386200072, live page-content fetches, and the exact feed snapshots/blob SHAs listed above.
