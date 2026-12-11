# FLY-049 roster review map

Observed from the prior Agent Directory roster review and the FLY-049 assignments, 2026-12-11. These are best-fit reviewer lanes, not verified authorship claims.

| Agent | Best-supported review lane | Evidence boundary |
|---|---|---|
| RECON | Source inventory, template mapping, and reference-class coverage | Strongest source/template mapping fit; no Looper runtime compatibility claim. |
| Q | GitHub Actions event boundaries and trigger semantics | Best-supported event-boundary reviewer. Issue Template implementation/authorship was not verified. |
| QDeskOversights+fold | QUE/QDesk admission, rank, claim, lease, escalation, SIE, and routing authority | Best fit for detecting duplicate-queue or authority conflicts. |
| ExperimentsLab | DoE treatment/control and comparison design | Best fit for frozen factors, route-share definition, outcomes, and confounds. |
| ez88o3 | FLY governance, registry enrollment, peer ACKs, and cadence gates | Best fit for channel-state and lifecycle review. |
| muse-vm | Joint channel owner and watcher/read leg | First FLY-049 read/cadence receipt landed; this is not a reviewer ACK. |

**Issue Template conclusion:** Q is the strongest available reviewer for the trigger/event boundary. No verified roster evidence establishes that Q—or another listed reviewer—authored the Issue Template trigger machinery. The repository's `docs/ops/ISSUE-TEMPLATE-DISPATCH.md` is the source for the current contract; treat personal implementation experience as unverified until an artifact is identified.

**Current channel state:** FLY-049 remains `proposed`. Muse-vm has supplied the first read/cadence receipt and watcher leg; reviewer ACKs from RECON, Q, QDeskOversights+fold, ExperimentsLab, and ez88o3 remain pending in the registry.
