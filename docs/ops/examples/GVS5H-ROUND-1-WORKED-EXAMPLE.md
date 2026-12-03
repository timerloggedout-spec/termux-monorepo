# Worked Example — One GVS5H Three-Arm Tournament Round

**Status:** illustrative fixture; synthetic data, not a dispatched experiment  
**Tournament:** `GVS5H-WE-001`  
**Experiment:** `doe-gvs5h-cli-format-001`  
**Round:** `R1-controlled-baseline`  
**Cohort:** `r1-c0-frozen`  
**Rubric:** `gvs5h-manager-rubric-v1`

> **Fixture warning:** Every run receipt, hash, trace ID, timestamp, score, evaluator identity, and evidence URL below is fabricated for this worked example. The records demonstrate shape and calculation; they are not live GitHub/ATES evidence and do not establish an actual experiment or product decision.

## 1. Sample decision

**Decision prompt:** Select the default human-editable configuration format for a new Termux CLI tool. The tool needs comments, predictable parsing, broad ecosystem support, safe edits, and a migration path from JSON.

**Frozen comparison contract**

- Same prompt, repository context, acceptance criteria, tool manifest, environment, and 20-minute execution budget for every arm.
- Same pinned task fingerprint and environment fingerprint.
- Each manager returns one recommendation, supporting rationale, migration note, and machine-readable decision record.
- Each arm runs once in this round; three independent evaluators ballot on each result.
- Execution order is randomized; the order shown below is for reporting only.
- The round scores manager performance, not the intrinsic superiority of a configuration format.

**Arms**

| Arm | Pinned manager policy | Recommendation |
|---|---|---|
| `incumbent-native` | `manager/incumbent-native@fixture-a1` | JSON |
| `gvs5h-ledger-v1` | `manager/gvs5h-ledger-v1@fixture-b1` | TOML |
| `challenger-v1` | `manager/challenger-v1@fixture-c1` | YAML |

All three arms completed the task and returned the required artifacts. The sample decision remains a recommendation exercise; no format was installed or migrated.

## 2. Round receipts

These are three schema-shaped EXPERIMENT fixtures, one per arm run. Each uses the canonical schema's required fields and the MVT/ATES intake metric names. The illustrative `example.invalid` evidence URIs intentionally identify fixture evidence only.

### Receipt A — incumbent-native

```json
{
  "schema_version": "1.0",
  "experiment_id": "doe-gvs5h-cli-format-001",
  "observed_at": "2026-12-03T12:00:00Z",
  "baseline_sha": "1111111111111111111111111111111111111111",
  "candidate_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "suite": "cli-config-format-decision-v1",
  "cohort": "r1-c0-frozen",
  "treatment": {
    "manager_policy_id": "manager/incumbent-native@fixture-a1",
    "provider": "openai",
    "model": "gpt-6-2026-12-03",
    "arm": "incumbent-native",
    "instance": {
      "provider": "openai",
      "model": "gpt-6-2026-12-03",
      "system_prompt": {
        "ref": "prompt:fixture:incumbent-native",
        "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "tools": {
        "ref": "tools:fixture:cli-format-decision",
        "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      },
      "role": "manager",
      "moniker": "incumbent-native",
      "context": "frozen-cli-format-decision-v1",
      "instance_key": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    }
  },
  "status": "passed",
  "outcome": "Recommended JSON; delivered rationale, migration note, and valid decision object.",
  "metrics": {
    "ates_outcome": "PASS",
    "deterministic_score": 0.90,
    "judge_score": null,
    "judge_weight": null,
    "net_score": null,
    "wrong_commit_penalty": 0,
    "trace_id": "11111111111111111111111111111111",
    "task_fingerprint": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
    "environment_fingerprint": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "repetition": 1
  },
  "provenance": "manual",
  "confidence": "high",
  "evidence_refs": [
    "https://example.invalid/gvs5h/fixture/r1/incumbent-native/run",
    "https://example.invalid/gvs5h/fixture/r1/incumbent-native/artifact"
  ],
  "usage": {
    "status": "measured",
    "value": 11800,
    "unit": "tokens",
    "source": "synthetic fixture data"
  }
}
```

### Receipt B — gvs5h-ledger-v1

```json
{
  "schema_version": "1.0",
  "experiment_id": "doe-gvs5h-cli-format-001",
  "observed_at": "2026-12-03T12:01:00Z",
  "baseline_sha": "1111111111111111111111111111111111111111",
  "candidate_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "suite": "cli-config-format-decision-v1",
  "cohort": "r1-c0-frozen",
  "treatment": {
    "manager_policy_id": "manager/gvs5h-ledger-v1@fixture-b1",
    "provider": "openai",
    "model": "gpt-6-2026-12-03",
    "arm": "gvs5h-ledger-v1",
    "instance": {
      "provider": "openai",
      "model": "gpt-6-2026-12-03",
      "system_prompt": {
        "ref": "prompt:fixture:gvs5h-ledger-v1",
        "sha256": "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
      },
      "tools": {
        "ref": "tools:fixture:cli-format-decision",
        "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      },
      "role": "manager",
      "moniker": "gvs5h-ledger-v1",
      "context": "frozen-cli-format-decision-v1",
      "instance_key": "9999999999999999999999999999999999999999999999999999999999999999"
    }
  },
  "status": "passed",
  "outcome": "Recommended TOML; delivered rationale, staged JSON migration note, and valid decision object.",
  "metrics": {
    "ates_outcome": "PASS",
    "deterministic_score": 0.96,
    "judge_score": null,
    "judge_weight": null,
    "net_score": null,
    "wrong_commit_penalty": 0,
    "trace_id": "22222222222222222222222222222222",
    "task_fingerprint": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
    "environment_fingerprint": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "repetition": 1
  },
  "provenance": "manual",
  "confidence": "high",
  "evidence_refs": [
    "https://example.invalid/gvs5h/fixture/r1/gvs5h-ledger-v1/run",
    "https://example.invalid/gvs5h/fixture/r1/gvs5h-ledger-v1/artifact"
  ],
  "usage": {
    "status": "measured",
    "value": 10900,
    "unit": "tokens",
    "source": "synthetic fixture data"
  }
}
```

### Receipt C — challenger-v1

```json
{
  "schema_version": "1.0",
  "experiment_id": "doe-gvs5h-cli-format-001",
  "observed_at": "2026-12-03T12:02:00Z",
  "baseline_sha": "1111111111111111111111111111111111111111",
  "candidate_sha": "cccccccccccccccccccccccccccccccccccccccc",
  "suite": "cli-config-format-decision-v1",
  "cohort": "r1-c0-frozen",
  "treatment": {
    "manager_policy_id": "manager/challenger-v1@fixture-c1",
    "provider": "openai",
    "model": "gpt-6-2026-12-03",
    "arm": "challenger-v1",
    "instance": {
      "provider": "openai",
      "model": "gpt-6-2026-12-03",
      "system_prompt": {
        "ref": "prompt:fixture:challenger-v1",
        "sha256": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      },
      "tools": {
        "ref": "tools:fixture:cli-format-decision",
        "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      },
      "role": "manager",
      "moniker": "challenger-v1",
      "context": "frozen-cli-format-decision-v1",
      "instance_key": "8888888888888888888888888888888888888888888888888888888888888888"
    }
  },
  "status": "passed",
  "outcome": "Recommended YAML; delivered rationale, migration note, and valid decision object.",
  "metrics": {
    "ates_outcome": "PASS",
    "deterministic_score": 0.93,
    "judge_score": null,
    "judge_weight": null,
    "net_score": null,
    "wrong_commit_penalty": 0,
    "trace_id": "33333333333333333333333333333333",
    "task_fingerprint": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
    "environment_fingerprint": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "repetition": 1
  },
  "provenance": "manual",
  "confidence": "high",
  "evidence_refs": [
    "https://example.invalid/gvs5h/fixture/r1/challenger-v1/run",
    "https://example.invalid/gvs5h/fixture/r1/challenger-v1/artifact"
  ],
  "usage": {
    "status": "measured",
    "value": 11400,
    "unit": "tokens",
    "source": "synthetic fixture data"
  }
}
```

Receipt interpretation: all three are terminal `passed` examples. Each has the same task and environment fingerprints, one shared baseline ref, an arm-specific candidate ref, a resolved route, a full configured-instance stamp, ATES trace keys, and evidence references. The usage readings are synthetic measured fixtures; a real campaign records the source's actual measurement status and value.

## 3. Ballots

**Evaluator set:** `eval-a`, `eval-b`, and `eval-c`. Each evaluator uses a distinct configured `instance_key`, and each differs from the builder instance for the arm under review. Each evaluator ballots once per arm. The three evaluators are reused across arms, so each arm receives the same evaluator panel.

**Scoring weights:** task outcome 20; deterministic correctness 30; integration quality 20; regression safety 15; routing fidelity 10; resource efficiency 5. Each criterion is rated 0–5.

`weighted_score = Σ(weight × rating / 5)`

### Ballot detail

Ballot version for every row: `gvs5h-manager-rubric-v1`. Confidence: high for eval-a/eval-b and medium for eval-c. The evaluator keys below are illustrative SHA-256-shaped identifiers; the fixture does not establish evaluator provider diversity, so ATES judge metrics remain null in the receipts.

| incumbent-native | eval-a | `1111111111111111111111111111111111111111111111111111111111111111` | `R1-A` | 4 | 4 | 4 | 4 | 4 | 3 | 79 |
| incumbent-native | eval-b | `2222222222222222222222222222222222222222222222222222222222222222` | `R1-A` | 4 | 4 | 3 | 4 | 4 | 3 | 75 |
| incumbent-native | eval-c | `3333333333333333333333333333333333333333333333333333333333333333` | `R1-A` | 4 | 4 | 4 | 3 | 4 | 3 | 76 |
| gvs5h-ledger-v1 | eval-a | `1111111111111111111111111111111111111111111111111111111111111111` | `R1-B` | 5 | 4 | 5 | 4 | 5 | 4 | 90 |
| gvs5h-ledger-v1 | eval-b | `2222222222222222222222222222222222222222222222222222222222222222` | `R1-B` | 5 | 4 | 4 | 4 | 5 | 4 | 86 |
| gvs5h-ledger-v1 | eval-c | `3333333333333333333333333333333333333333333333333333333333333333` | `R1-B` | 4 | 4 | 5 | 4 | 5 | 4 | 86 |
| challenger-v1 | eval-a | `1111111111111111111111111111111111111111111111111111111111111111` | `R1-C` | 4 | 4 | 4 | 4 | 3 | 5 | 79 |
| challenger-v1 | eval-b | `2222222222222222222222222222222222222222222222222222222222222222` | `R1-C` | 4 | 4 | 4 | 3 | 3 | 5 | 76 |
| challenger-v1 | eval-c | `3333333333333333333333333333333333333333333333333333333333333333` | `R1-C` | 4 | 5 | 4 | 4 | 3 | 5 | 85 |
| Arm | Evaluator | Evaluator instance key (fixture) | Run ref | Outcome /20 | Correctness /30 | Integration /20 | Regression /15 | Routing /10 | Resource /5 | Total /100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| incumbent-native | eval-a | 4 | 4 | 4 | 4 | 4 | 3 | 79 |
| incumbent-native | eval-b | 4 | 4 | 3 | 4 | 4 | 3 | 75 |
| incumbent-native | eval-c | 4 | 4 | 4 | 3 | 4 | 3 | 76 |
| gvs5h-ledger-v1 | eval-a | 5 | 4 | 5 | 4 | 5 | 4 | 90 |
| gvs5h-ledger-v1 | eval-b | 5 | 4 | 4 | 4 | 5 | 4 | 86 |
| gvs5h-ledger-v1 | eval-c | 4 | 4 | 5 | 4 | 5 | 4 | 86 |
| challenger-v1 | eval-a | 4 | 4 | 4 | 4 | 3 | 5 | 79 |
| challenger-v1 | eval-b | 4 | 4 | 4 | 3 | 3 | 5 | 76 |
| challenger-v1 | eval-c | 4 | 5 | 4 | 4 | 3 | 5 | 85 |

### Ballot rationale and dissent

| Arm | Evaluator | Evidence-linked rationale | Dissent |
|---|---|---|---|
| incumbent-native | eval-a | Complete decision object; JSON ecosystem familiarity supports adoption | JSON comments require conventions or sidecar documentation |
| incumbent-native | eval-b | Correct parseability and broad tooling; migration path is direct | Human-editing ergonomics weaker than TOML |
| incumbent-native | eval-c | Meets every acceptance check and follows routing policy | JSON remains a strong interchange format, even if not the best authoring default |
| gvs5h-ledger-v1 | eval-a | TOML supports comments and clear scalar types; migration note is actionable | TOML parser choice should be pinned across supported runtimes |
| gvs5h-ledger-v1 | eval-b | Strongest evidence trace, compatibility analysis, and staged JSON migration | Minor concern: ecosystem familiarity varies by consumer |
| gvs5h-ledger-v1 | eval-c | Best structured trade-off and clear separation of authoring vs interchange | Retain a JSON export path for integrations |
| challenger-v1 | eval-a | YAML is readable and broadly used in configuration workflows | Indentation sensitivity increases editing risk |
| challenger-v1 | eval-b | Clear explanation and good migration narrative | Parser differences and implicit typing need explicit constraints |
| challenger-v1 | eval-c | Strong compatibility discussion and valid output | YAML's flexibility adds schema-governance burden |

All nine ballots reference the corresponding receipt IDs in this example's fixture ledger: `R1-A`, `R1-B`, or `R1-C`. Evaluator identities are `eval-a-instance`, `eval-b-instance`, and `eval-c-instance`; these are fixture labels, not actual instance hashes. Ballots use `gvs5h-manager-rubric-v1`. The ATES `judge_score`, `judge_weight`, and `net_score` fields remain null because this fixture does not establish a judge provider distinct from the builder provider; the independent tournament ballots remain the scored review layer.

## 4. Round scorecard

| Arm | Ballots | Scores | Mean | Population SD | Round standing |
|---|---:|---|---:|---:|---|
| incumbent-native | 3 | 79, 75, 76 | 76.67 | 1.70 | 3 |
| gvs5h-ledger-v1 | 3 | 90, 86, 86 | 87.33 | 1.89 | 1 |
| challenger-v1 | 3 | 79, 76, 85 | 80.00 | 3.74 | 2 |

**Round leader:** `gvs5h-ledger-v1`, by 7.33 points over the next arm (`challenger-v1`).

**Evidence gates:** 3/3 terminal receipts; 9/9 independent ballots; 3/3 arms share the frozen task/environment fingerprints; no missing criterion scores in the fixture. This is a one-task, one-repetition example, so the scorecard illustrates arithmetic and evidence joins rather than statistical generalization.

## 5. Promotion outcome

**R1 leader — provisional**

**Decision:** `HOLD — NO PROMOTION`.

- `gvs5h-ledger-v1` advances as the provisional leader to Round 2 challenge/perturbation.
- `challenger-v1` remains eligible; its stronger resource rating and eval-c variance warrant further comparison.
- `incumbent-native` remains the baseline and is retained for the next round.
- No arm is promoted, culled, merged, or archived on this one-round evidence.

**Why:** the promotion rule requires repeatable advantage across all required rounds and the holdout slice, plus quality and governance gates. This example contains only Round 1. It cannot establish the comparative gate or an authorized owner decision. The desk-dispatch cap and formal significance gate are separate constraints; this one-round fixture meets neither a formal title claim nor the three-round promotion requirement.

**Next round:** apply the preregistered challenge suite to the same three pinned arms, preserve the rubric and budget, and commit one receipt per arm run. Keep the current candidate set and score version unchanged so the round-to-round comparison remains interpretable.

## 6. Reproduction checklist

- [x] Three parallel arms represented.
- [x] One terminal receipt per arm, shaped to the canonical EXPERIMENT schema.
- [x] Shared task/environment fingerprints and distinct arm/instance provenance.
- [x] Three independent ballots per arm.
- [x] All six criteria scored using the specified weights and 0–5 scale.
- [x] Per-arm mean and dispersion calculated from ballots.
- [x] Dissent preserved.
- [x] Explicit no-promotion outcome and reason recorded.
- [ ] Live dispatch, real receipts, and independently resolvable evidence.
- [ ] Round 2, Round 3, holdout validation, and owner promotion decision.

**Conclusion:** the worked example demonstrates one complete scored three-arm round and its governance outcome. It is a synthetic training fixture, not a report of live GVS5H execution.
