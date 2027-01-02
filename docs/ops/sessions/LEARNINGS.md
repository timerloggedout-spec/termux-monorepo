# Session Learnings

## 2026-11-23 — Dynamic cadence awareness and security-learning cohorts

### Cadence RECON

- Read `schedule`, `timeout_secs`, and `cron:timing-window` as independent fields. A 2h timeout describes one run's execution budget; it does not establish a 2h recurrence.
- Treat `Dynamic` as the canonical decision mode. Derive each next-run time from current source watermarks, freshness, run outcomes, capacity/quota, queue pressure, and dependency demand.
- Coordinate related producers through one registry-owned cadence decision while retaining separate producer identities, run/skip receipts, results, consumers, and encryption state.
- Confirm propagation with live VM scheduler read-back and workflow/config read-back. Compare receipts and watermarks over at least 24h before recording parity.
- The 2026-11-23 BRR and repo-export descriptors were both daily and had different run windows. Their 3600s/7200s timeout and timing-window metadata did not prove a 45m recurrence. See [Adaptive Dynamic Awareness](../ADAPTIVE-DYNAMIC-AWARENESS.md).

### Pentest / CTF learning

- Route security practice through the agent team's existing Scout security-evaluation cohort and explicitly authorized CTF or lab environments.
- Start with OverTheWire Bandit for Linux/SSH fundamentals; progress through PicoCTF or pwn.college, PortSwigger Web Security Academy, and OffSec PEN-200 as appropriate to the learner's goals.
- Store each exercise's target allowlist, scope, permitted methods, time window, rate limits, evidence-handling rules, and stop conditions with its task.
- Convert validated findings into remediation tasks and defensive regression tests. A cohort label is a learning route, not an authorization grant.
- OffSec's current OSCP+ exam guide prohibits AI chatbots during the exam and reporting phase; exam work remains independent.

### Sources

- [OverTheWire Bandit](https://overthewire.org/wargames/bandit/)
- [OffSec PEN-200](https://www.offsec.com/courses/pen-200/)
- [OffSec OSCP+ Exam Guide](https://help.offsec.com/hc/en-us/articles/360040165632-OSCP-Exam-Guide)
- [Agent Team Control Plane](../../architecture/AGENT-TEAM-CONTROL-PLANE.md)
- [Adaptive WAIT](../../../.agents/skills/adaptive-wait/SKILL.md)


## 2026-12-16 — BRR MESH continuity registration

- FLY-050 `brr-adaptive-continuity` registered with Muse VM, Hark VM, QDesk, QDeskOversights+fold, and chatgpt-github; status proposed pending participant ACK/round-trip and actual reader cadence.
- MESH compute allocation now records distinct configured BRR producers: QDesk self-repair every 3h (full inventory + QUE intake), Muse VM daily API-compare-delta at 05:52:19 PT, Hark daily 07:30 PT fallback (skip if Muse published). Repo-export-sync remains a separate daily export lane.
- Latest VM artifact (2026-12-15): 4,564 branches; 3,074 DIVERGED; 1,489 BEHIND; 46,901 stranded-ahead commits; method=API-compare-delta, explicitly `no local git`.
- Local-Git validation remains unestablished for the current producer; local-clone execution was retired by the 2026-11-26 owner order.
- Historical regression evidence: PR #5865 focused BRR 6/6, legacy BRR 5/5, QUE intake 3/3, repo gate/DO style/portable smoke passed; fresh rerun pending.
- 24-hour BRR × repo-export parity, separate per-lane run/skip receipts, and live scheduler read-back remain pending.
- Dynamic is the target cadence policy; the configured schedules above are baselines. Unified acceptance remains #5628; scheduler implementation lane FLY-045; channel evidence lane FLY-050.

- Dedicated collaborator skill: `.agents/skills/adaptive-dynamic-awareness/SKILL.md`; indexed for Termux stewardship and cadence-related collaborator work.
