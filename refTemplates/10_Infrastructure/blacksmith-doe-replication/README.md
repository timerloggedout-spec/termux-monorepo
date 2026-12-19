# Blacksmith free-trial benchmark and comparison plan

## Authority and topology

- **Control-plane authority:** `timerloggedout-spec/termux-monorepo` owns DoE Tournaments, canonical test definitions, factor/treatment specifications, suite revisions, acceptance criteria, adjudication rules, and version history.
- **Execution candidates:** the Nov 25 integration-mesh poll recorded `blacksmith-sh` installations in `Research-Astute` and the then-current `search-astute-ly` organization. PR #5873 transferred the latter's repositories to `AsAstraNeoNexus`; a current destination installation and repository-selection receipt is pending. `Research-Astute/glowing-rotary-phone` is the designated Research Staging repository for the pilot.
- **Dispatch:** the source control plane sends approved, immutable run contracts to each selected organization repository.
- **Evidence return:** organization workflows return run receipts and content-addressed artifacts to the source control plane for adjudication.
- **Compute planes:** GitHub-hosted `ubuntu-latest` is the incumbent control; Blacksmith-managed 4-vCPU organization runners are the candidate; the owner-defined fleet self-host plane exposes service surfaces through GitHub Workflows and owner accounts. Gravitee selfhost is the reference implementation: an ephemeral APIM stack on `ubuntu-latest` with image-cache and mesh-state handoff. Fresh repeat run [47713658606](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47713658606) passed with a 393-second job queue, 154-second execution, cache hits, dual-gateway verification, and a 2,894-byte state export. VM-native hosting remains outside scope.
- **Comparison:** every result records the control-plane SHA, source baseline SHA, suite revision, input revision, candidate/incumbent versions, workflow run, and runner lane.

The selected organization repositories are planned execution adapters, with source-owned DoE Tournaments retaining sole authority. Receiver deployment and Blacksmith repository selection remain rollout gates. Each adapter consumes source-owned specifications at immutable revisions and returns attributable evidence for adjudication. See [CONTROL-PLANE.md](CONTROL-PLANE.md) for the dispatch, receipt, security, and rollout contract. The personal source repository remains the canonical baseline and retains its portable gate.

## Blacksmith eligibility and current public setup

Blacksmith's Quickstart makes managed runners available to GitHub organizations. Target organization-owned repositories for managed-runner execution. Install and authorize the Blacksmith GitHub App on each organization, then use the current runner label documented by Blacksmith:

```yaml
runs-on: blacksmith-4vcpu-ubuntu-2604
```

Verify the label and organization eligibility in the selected organization workspace before enabling this template. The Nov 25 integration-mesh poll recorded `blacksmith-sh` installations in `Research-Astute` and `search-astute-ly`. PR #5873 merged on Dec 2 and transferred the `search-astute-ly` repositories to `AsAstraNeoNexus`. Verify the destination installation and repository-selection scope through a current access receipt. `Research-Astute/glowing-rotary-phone` is the designated Research Staging target.

Blacksmith transparently routes official GitHub cache actions, including `actions/cache`, to its co-located cache. Public documentation lists 25 GB of free cache storage per repository per week, with least-recently-used eviction after seven idle days. Confirm live account usage and repository cache state before the benchmark.

## Full-history baseline clone

Copy the following workflow into each organization-controlled DoE repository as `.github/workflows/doe-baseline-clone.yml`. It checks out the complete source-repository history and records immutable provenance. The checkout is deliberately scoped to the root repository first; submodule hydration is a separate, opt-in cost.

```yaml
name: DoE full-history baseline clone

on:
  workflow_dispatch:
    inputs:
      source_ref:
        description: Immutable source commit SHA or reviewed ref
        required: true
        default: master
        type: string
      hydrate_submodules:
        description: Materialize pinned submodules for dependency-sensitive suites
        required: false
        default: false
        type: boolean
  push:
    paths:
      - ".github/workflows/doe-baseline-clone.yml"
      - "doe/**"

permissions:
  contents: read

concurrency:
  group: doe-baseline-${{ github.repository }}-${{ github.event_name }}-${{ inputs.source_ref || github.ref }}
  cancel-in-progress: true

jobs:
  baseline:
    name: Clone and attest source baseline
    runs-on: blacksmith-4vcpu-ubuntu-2604
    timeout-minutes: 30
    steps:
      - name: Verify push event freshness
        id: freshness
        if: github.event_name == 'push'
        shell: bash
        env:
          EVENT_SHA: ${{ github.sha }}
          EVENT_REF: ${{ github.ref }}
          GH_TOKEN: ${{ github.token }}
        run: |
          set -euo pipefail
          auth="$(printf 'x-access-token:%s' "$GH_TOKEN" | base64 -w0)"
          latest_sha="$(git -c "http.extraheader=AUTHORIZATION: basic $auth" ls-remote "https://github.com/$GITHUB_REPOSITORY.git" "$EVENT_REF" | awk 'NR == 1 {print $1}')"
          if [[ -z "$latest_sha" ]]; then
            echo "Unable to resolve current ref tip for $EVENT_REF" >&2
            exit 1
          fi
          if [[ "$latest_sha" != "$EVENT_SHA" ]]; then
            echo "stale=true" >> "$GITHUB_OUTPUT"
            echo "Skipping stale push event $EVENT_SHA; current ref tip is $latest_sha."
          else
            echo "stale=false" >> "$GITHUB_OUTPUT"
          fi

      - name: Checkout source repository with full history
        if: steps.freshness.outputs.stale != 'true'
        uses: actions/checkout@v4
        with:
          repository: timerloggedout-spec/termux-monorepo
          ref: ${{ inputs.source_ref || 'master' }}
          path: baseline/termux-monorepo
          fetch-depth: 0
          submodules: false
          persist-credentials: false

      - name: Record baseline provenance
        if: steps.freshness.outputs.stale != 'true'
        id: provenance
        shell: bash
        run: |
          set -euo pipefail
          cd baseline/termux-monorepo
          echo "source_sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
          echo "source_ref=$(git describe --always --dirty)" >> "$GITHUB_OUTPUT"
          git status --short
          git log -1 --format='%H%n%P%n%an%n%aI%n%s' > ../../baseline-commit.txt
          git submodule status --recursive > ../../submodule-pins.txt

      - name: Hydrate pinned submodules when required
        if: steps.freshness.outputs.stale != 'true' && inputs.hydrate_submodules == true
        shell: bash
        run: |
          set -euo pipefail
          git -C baseline/termux-monorepo submodule update --init --recursive --depth 1
          git -C baseline/termux-monorepo submodule status --recursive > submodule-materialized.txt

      - name: Upload versioned baseline evidence
        if: steps.freshness.outputs.stale != 'true'
        uses: actions/upload-artifact@v4
        with:
          name: doe-baseline-${{ steps.provenance.outputs.source_sha }}
          path: |
            baseline-commit.txt
            submodule-pins.txt
            submodule-materialized.txt
          if-no-files-found: warn
          retention-days: 30
```

For reproducible tournament runs, pass a reviewed 40-character commit SHA as `source_ref`. Use branch names for exploratory refreshes. The workflow's default `master` value supports manual discovery; official comparisons pin a reviewed SHA.

## Matched runner benchmark workflow

Copy [runner-plane-benchmark.yml](runner-plane-benchmark.yml) to `.github/workflows/runner-plane-benchmark.yml` in `Research-Astute/glowing-rotary-phone`, then push it to branch `benchmark/blacksmith-free-trial`. The workflow runs cold-cache and warm-cache cohorts across GitHub-hosted `ubuntu-latest` and Blacksmith `blacksmith-4vcpu-ubuntu-2604`. This template compares compute-runner lanes; measure the third fleet self-host plane through the Gravitee selfhost workflow and its boot/verify/sync receipt.

Both lanes use the same full 40-character source SHA and `scripts/ci/termux_smoke.py` suite. Lane-specific cache keys isolate the cold and warm source Git object-store observations. Each receipt records runner image and hardware, source SHA and history count, cache hit and restore time, checkout time, smoke-suite time, job duration, run ID, and attempt. Use the GitHub Actions run record to calculate queue latency and job start/completion timing. Capture Blacksmith dashboard usage immediately before and after the cohort to reconcile actual free-credit consumption.

The public Blacksmith allowance is 3,000 x64 2-vCPU-equivalent minutes per organization per month. A 4-vCPU Blacksmith job consumes credits at 2x; the matched 4-vCPU size aligns with the public GitHub-hosted baseline. The template's estimated credit field is a planning measure; the account usage receipt remains authoritative.

## Clone and compute lanes

Use the following lane model in each organization DoE repository:

| Lane | Purpose | Clone policy | Cadence |
|---|---|---|---|
| Baseline attestation | Record complete source history and pinned submodule SHAs | One full-history root clone | Every comparison |
| Dependency-sensitive suite | Exercise code requiring submodule contents | Hydrate pinned submodules only when the suite needs them | On demand / selected tournament rounds |
| GitHub-hosted incumbent benchmark | Measure the standard public-repository runner | Run on `ubuntu-latest` | Matched test inputs |
| Blacksmith free-trial candidate benchmark | Measure the organization-managed 4-vCPU runner | Run on `blacksmith-4vcpu-ubuntu-2604` | Matched test inputs |
| Fleet self-host plane | Measure owner-defined service surfaces reachable via GitHub Workflows and owner accounts | Gravitee selfhost boots an ephemeral APIM stack on `ubuntu-latest`, with image-cache and mesh-state handoff | Weekly Mon 05:17 UTC + manual dispatch |\n| Regression / matrix lanes | Independent OS, architecture, or suite partitions | Separate clones only where work is genuinely independent | Change-triggered |

Start the pilot in `Research-Astute/glowing-rotary-phone`, the designated Research Staging repository, after confirming Blacksmith app repository selection. Record one source SHA, suite revision, input set, and output schema across both runner lanes.

## Free-trial optimization and cache leverage

Keep the Blacksmith free trial active as a comparison candidate through the optimization cycle. Capture account-specific trial dates, remaining credits, cache usage, and repository selection from a live access receipt before scheduling cohorts. Public documentation provides 3,000 x64 2-vCPU minutes per organization per month; a 4-vCPU runner consumes credits at 2x. The published free allowance informs planning while the live account receipt establishes available capacity.

Optimize the incumbent and Blacksmith lanes independently, then freeze identical source SHAs, suite revisions, inputs, and acceptance criteria. Compare queue time, wall-clock duration, throughput, cache hit rate, failure/retry rate, resource use, and trial/steady-state cost. Make a keep/adopt/retire decision only after matched runs and the evidence review are complete.


1. Start with one Blacksmith job per organization per comparison. Add parallel clones only when the suites can run independently and produce separately attributable evidence.
2. Use Blacksmith's transparent Git checkout and Actions cache. Cache package/build outputs with keys that include OS/architecture and lockfile hashes; keep cache namespaces repository-local.
3. Cache deterministic dependencies and build products; keep mutable source trees and credentials outside cache artifacts; store test results as versioned artifacts.
4. Keep the root full-history clone separate from submodule hydration. The root clone records every gitlink SHA; hydrate the submodules only for suites that execute those dependencies.
5. Coalesce pull-request runs by PR and cancel superseded runs. Run broad tournament suites on explicit dispatch or a deliberate schedule.
6. Set workflow timeouts and artifact retention. Track minutes, cache storage, cache hit rate, queue time, and wall-clock duration by organization and lane.
7. Preserve the portable `repo-gate.yml` on GitHub-hosted `ubuntu-latest`; use Blacksmith selectively for organization-owned DoE workloads.

Blacksmith's public instance-type documentation lists 3,000 x64 2-vCPU minutes per organization per month; 4-vCPU Linux jobs consume credits at 2x. The public cache documentation lists 25 GB per repository per week. A historical dashboard inspection for `Research-Astute` and `search-astute-ly` showed 0 / 3,000 2-vCPU Linux minutes, $0.00 usage, 0 jobs, and 0 GB sticky-disk usage against a 1 GB allowance for Nov 1–23, 2026. The dashboard view omitted the reset date and exact cache entitlement. Capture a current account receipt before increasing concurrency.

## Comparison record

Every DoE result should carry:

- `tournament_id` and test-suite revision
- organization and DoE repository commit
- source baseline commit SHA
- incumbent system version / configuration identifier
- candidate system version / configuration identifier
- runner lane and runner image label
- workflow run ID and attempt
- test input/data revision
- start/end timestamps and measured resource use
- pass/fail outcome, metric values, and evidence artifact references

The DoE Tournaments authority adjudicates acceptance. Runner success records execution telemetry; the DoE verdict establishes acceptance.

## Schedule-delivery verdict — 2026-12-06

The executor and watchdog schedule events remain far below their declared 15-minute cadence. The mesh-tailnet probe remains below its declared 2-hour cadence. Re-registration restored schedule-event activity; current inter-event spacing still shows cadence durability pending.

| Workflow | Declared cron | Latest 20 schedule events | Median gap | p90 gap | Queue p50/p90 s | Duration p50/p90 s |
|---|---|---:|---:|---:|---:|---:|
| Dispatch executor 416155269 | */15 * * * * | 20 success | 8.38 h | 20.75 h | 8/77 | 19/24 |
| Dispatch watchdog 405572638 | */15 * * * * | 18 success / 2 failure | 8.51 h | 18.90 h | 7/178 | 238/276 |
| Mesh tailnet probe 422441966 | 17 */2 * * * | 19 success / 1 failure | 9.76 h | 22.91 h | 7/139 | 22/25 |

Job queue p50/p90 uses workflow created_at to first job started_at; job duration uses first job start to last job completion. Latest 20 schedule runs show queue p50/p90 of 8/77 seconds for executor, 7/178 seconds for watchdog, and 7/139 seconds for mesh probe. Job duration p50/p90 is 19/24, 238/276, and 22/25 seconds respectively. This separates schedule-event starvation from runner queue delay. The continuity pointer and Flywheel registry record the 15-minute VM que-drain-drive as the established prosthesis for starved Actions schedules. Keep it as the executor/watchdog cadence mechanism until repeated schedule events meet the declared cadence. Runner-provider changes address execution capacity; the drain-drive addresses schedule-event starvation.

## Security and operational boundaries

- Run a repository hygiene and secret scan before enabling any workflow that executes cloned repository content. The public `AsAstraNeoNexus/termux-monorepo_enterprise` snapshot contains tracked `.Xauthority` and `.bash_history` files; treat these as sensitive artifacts and complete the exposure, history, and credential/session review before executing repository code. The paired `_too` repository exposes matching workflow blob SHAs for the inspected workflow set, so treat it as a replicated copy until a versioned diff establishes divergence.
- Use `contents: read` for clone-only workflows.
- Keep organization runner groups scoped to the DoE repositories that need them.
- Keep secrets out of fork and pull-request execution paths.
- Use immutable commit SHAs for official tournament evidence.
- Keep any owner-controlled self-hosted runner credentials, caches, and artifacts isolated from Blacksmith jobs.
- Keep baseline and candidate artifacts separately named and attributable.
- Review any workflow that executes repository-controlled scripts before granting write permissions.

## Source references

- Blacksmith Quickstart: https://docs.blacksmith.sh/introduction/quickstart
- Blacksmith security model: https://www.blacksmith.sh/security
- GitHub Actions billing: https://docs.github.com/en/actions/concepts/billing-and-usage
- GitHub Actions limits: https://docs.github.com/en/actions/reference/limits
