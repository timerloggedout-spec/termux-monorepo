# QUE #6014 — workflow receipt poster dry-run specification

## Purpose and execution boundary

This document is a deterministic dry-run of the current `scripts/dispatch/workflow_receipt_poster.py` contract. It models the GitHub `workflow_run: completed` event payload, a matching `workflow-provenance/v1` artifact, the live Rule-12 authorization pass, and the exact persisted receipt line. The dry-run itself performs no GitHub API calls, issue comments, or repository writes.

The poster currently treats `success`, `failure`, and `cancelled` identically for routing: each is a completed-run receipt and the original conclusion is preserved verbatim. Rule-12 rejection, malformed run identity, or unavailable/malformed Registry take the defect path instead of producing a receipt. A missing matching provenance artifact preserves all six provenance fields as `UNDECLARED_AT_SOURCE_DISPATCH (matching provenance artifact unavailable)`.

## Shared fixture

Each sample has `run_attempt=1`, a 40-character head SHA, and a matching `workflow-provenance/v1` artifact with `workflow`, `run_id`, `run_attempt`, and the six stamps below. All fixture channels pass Rule 12: the peer `github-actions-workflows` is registered and enrolled; it appears in the owning channel's `participants`; `workflow_receipt` appears in `post_classes`; scope matches; and lifecycle status is active.

```json
{
  "schema": "workflow-provenance/v1",
  "stamps": {
    "inference_provider": "openai",
    "model": "gpt-6",
    "doe_pool_tournament_arm": "arm-b",
    "context_available": "available",
    "routing": "provider-invoke",
    "prompt_tool_refs": "prompt:dispatch-v2;tools:provider-invoke"
  }
}
```

The sample event payloads below show the relevant `workflow_run` object. GitHub's outer event object is `{"workflow_run": ...}`.

## FLY-001 — dispatch-watchdog

Destination: QUE issue #5641 comment thread. The persisted comment body is the receipt line followed by the idempotency marker on a separate line.

### success

Payload:

```json
{
  "workflow_run": {
    "name": "dispatch-watchdog",
    "id": 610001,
    "run_attempt": 1,
    "conclusion": "success",
    "head_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

Exact issue-comment body:

```text
workflow_receipt · channel=FLY-001 · workflow=dispatch-watchdog · run_id=610001 · attempt=1 · conclusion=success · head=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa · provenance[inference_provider=openai ; model=gpt-6 ; doe_pool_tournament_arm=arm-b ; context_available=available ; routing=provider-invoke ; prompt_tool_refs=prompt:dispatch-v2;tools:provider-invoke]

<!-- workflow-receipt:610001:1 -->
```

### failure

Payload:

```json
{
  "workflow_run": {
    "name": "dispatch-watchdog",
    "id": 610002,
    "run_attempt": 1,
    "conclusion": "failure",
    "head_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

Exact issue-comment body:

```text
workflow_receipt · channel=FLY-001 · workflow=dispatch-watchdog · run_id=610002 · attempt=1 · conclusion=failure · head=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb · provenance[inference_provider=openai ; model=gpt-6 ; doe_pool_tournament_arm=arm-b ; context_available=available ; routing=provider-invoke ; prompt_tool_refs=prompt:dispatch-v2;tools:provider-invoke]

<!-- workflow-receipt:610002:1 -->
```

### cancelled

Payload:

```json
{
  "workflow_run": {
    "name": "dispatch-watchdog",
    "id": 610003,
    "run_attempt": 1,
    "conclusion": "cancelled",
    "head_sha": "cccccccccccccccccccccccccccccccccccccccc"
  }
}
```

Exact issue-comment body:

```text
workflow_receipt · channel=FLY-001 · workflow=dispatch-watchdog · run_id=610003 · attempt=1 · conclusion=cancelled · head=cccccccccccccccccccccccccccccccccccccccc · provenance[inference_provider=openai ; model=gpt-6 ; doe_pool_tournament_arm=arm-b ; context_available=available ; routing=provider-invoke ; prompt_tool_refs=prompt:dispatch-v2;tools:provider-invoke]

<!-- workflow-receipt:610003:1 -->
```

## FLY-003 — flywheel-comms-feed

Destination: `ops/tracking/backup-relays.jsonl`. The persisted line is a compact JSON object with `kind=workflow_receipt`.

### success

Payload:

```json
{
  "workflow_run": {
    "name": "flywheel-comms-feed",
    "id": 630001,
    "run_attempt": 1,
    "conclusion": "success",
    "head_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

Exact JSONL line:

```json
{"at":"2026-12-03T20:00:00Z","conclusion":"success","head":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","kind":"workflow_receipt","provenance":{"context_available":"available","doe_pool_tournament_arm":"arm-b","inference_provider":"openai","model":"gpt-6","prompt_tool_refs":"prompt:dispatch-v2;tools:provider-invoke","routing":"provider-invoke"},"run_attempt":1,"run_id":630001,"workflow":"flywheel-comms-feed"}
```

### failure

Payload:

```json
{
  "workflow_run": {
    "name": "flywheel-comms-feed",
    "id": 630002,
    "run_attempt": 1,
    "conclusion": "failure",
    "head_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

Exact JSONL line:

```json
{"at":"2026-12-03T20:00:00Z","conclusion":"failure","head":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","kind":"workflow_receipt","provenance":{"context_available":"available","doe_pool_tournament_arm":"arm-b","inference_provider":"openai","model":"gpt-6","prompt_tool_refs":"prompt:dispatch-v2;tools:provider-invoke","routing":"provider-invoke"},"run_attempt":1,"run_id":630002,"workflow":"flywheel-comms-feed"}
```

### cancelled

Payload:

```json
{
  "workflow_run": {
    "name": "flywheel-comms-feed",
    "id": 630003,
    "run_attempt": 1,
    "conclusion": "cancelled",
    "head_sha": "cccccccccccccccccccccccccccccccccccccccc"
  }
}
```

Exact JSONL line:

```json
{"at":"2026-12-03T20:00:00Z","conclusion":"cancelled","head":"cccccccccccccccccccccccccccccccccccccccc","kind":"workflow_receipt","provenance":{"context_available":"available","doe_pool_tournament_arm":"arm-b","inference_provider":"openai","model":"gpt-6","prompt_tool_refs":"prompt:dispatch-v2;tools:provider-invoke","routing":"provider-invoke"},"run_attempt":1,"run_id":630003,"workflow":"flywheel-comms-feed"}
```

## FLY-013 — Provider invoke (inference batch)

Destination: `docs/ops/flywheel-comms/channels/doe-stress-test.jsonl`. The persisted line is a compact JSON object with `event=workflow_receipt` and the formatted receipt in `body`.

### success

Payload:

```json
{
  "workflow_run": {
    "name": "Provider invoke (inference batch)",
    "id": 613001,
    "run_attempt": 1,
    "conclusion": "success",
    "head_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

Exact JSONL line:

```json
{"body":"workflow_receipt \u00b7 channel=FLY-013 \u00b7 workflow=Provider invoke (inference batch) \u00b7 run_id=613001 \u00b7 attempt=1 \u00b7 conclusion=success \u00b7 head=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa \u00b7 provenance[inference_provider=openai ; model=gpt-6 ; doe_pool_tournament_arm=arm-b ; context_available=available ; routing=provider-invoke ; prompt_tool_refs=prompt:dispatch-v2;tools:provider-invoke]","conclusion":"success","event":"workflow_receipt","from":"github-actions-workflows","head":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","provenance":{"context_available":"available","doe_pool_tournament_arm":"arm-b","inference_provider":"openai","model":"gpt-6","prompt_tool_refs":"prompt:dispatch-v2;tools:provider-invoke","routing":"provider-invoke"},"run_attempt":1,"run_id":613001,"ts":"2026-12-03T20:00:00Z","workflow":"Provider invoke (inference batch)"}
```

### failure

Payload:

```json
{
  "workflow_run": {
    "name": "Provider invoke (inference batch)",
    "id": 613002,
    "run_attempt": 1,
    "conclusion": "failure",
    "head_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

Exact JSONL line:

```json
{"body":"workflow_receipt \u00b7 channel=FLY-013 \u00b7 workflow=Provider invoke (inference batch) \u00b7 run_id=613002 \u00b7 attempt=1 \u00b7 conclusion=failure \u00b7 head=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb \u00b7 provenance[inference_provider=openai ; model=gpt-6 ; doe_pool_tournament_arm=arm-b ; context_available=available ; routing=provider-invoke ; prompt_tool_refs=prompt:dispatch-v2;tools:provider-invoke]","conclusion":"failure","event":"workflow_receipt","from":"github-actions-workflows","head":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","provenance":{"context_available":"available","doe_pool_tournament_arm":"arm-b","inference_provider":"openai","model":"gpt-6","prompt_tool_refs":"prompt:dispatch-v2;tools:provider-invoke","routing":"provider-invoke"},"run_attempt":1,"run_id":613002,"ts":"2026-12-03T20:00:00Z","workflow":"Provider invoke (inference batch)"}
```

### cancelled

Payload:

```json
{
  "workflow_run": {
    "name": "Provider invoke (inference batch)",
    "id": 613003,
    "run_attempt": 1,
    "conclusion": "cancelled",
    "head_sha": "cccccccccccccccccccccccccccccccccccccccc"
  }
}
```

Exact JSONL line:

```json
{"body":"workflow_receipt \u00b7 channel=FLY-013 \u00b7 workflow=Provider invoke (inference batch) \u00b7 run_id=613003 \u00b7 attempt=1 \u00b7 conclusion=cancelled \u00b7 head=cccccccccccccccccccccccccccccccccccccccc \u00b7 provenance[inference_provider=openai ; model=gpt-6 ; doe_pool_tournament_arm=arm-b ; context_available=available ; routing=provider-invoke ; prompt_tool_refs=prompt:dispatch-v2;tools:provider-invoke]","conclusion":"cancelled","event":"workflow_receipt","from":"github-actions-workflows","head":"cccccccccccccccccccccccccccccccccccccccc","provenance":{"context_available":"available","doe_pool_tournament_arm":"arm-b","inference_provider":"openai","model":"gpt-6","prompt_tool_refs":"prompt:dispatch-v2;tools:provider-invoke","routing":"provider-invoke"},"run_attempt":1,"run_id":613003,"ts":"2026-12-03T20:00:00Z","workflow":"Provider invoke (inference batch)"}
```

## Behavior matrix

| Conclusion | FLY-001 | FLY-003 | FLY-013 |
|---|---|---|---|
| `success` | Post receipt comment to #5641 | Append one JSONL receipt | Append one JSONL receipt |
| `failure` | Post receipt comment to #5641 | Append one JSONL receipt | Append one JSONL receipt |
| `cancelled` | Post receipt comment to #5641 | Append one JSONL receipt | Append one JSONL receipt |

All nine receipts use the same schema and routing logic; only workflow name, run ID, conclusion, head SHA, and destination channel vary. Each run-attempt key (`run_id:run_attempt`) is idempotent: a retry reports `duplicate` and emits no second line/comment.

## Implementation notes

- FLY-001 issue comment body includes the receipt line and HTML idempotency marker; the marker is not part of the human-readable receipt line.
- FLY-003 JSONL uses `kind`, `at`, and the common receipt fields.
- FLY-013 JSONL uses `ts`, `from`, `event`, `body`, and the common receipt fields.
- Timestamp `2026-12-03T20:00:00Z` is fixed solely for this deterministic fixture. Production uses the poster's runtime UTC timestamp.
- The six provenance stamp values are fixture declarations, not claims about the actual execution environment.
- The existing poster does not suppress failure/cancelled runs or add a separate failure action. It records their conclusion and routes them identically.
- Validation: run `python3 -m pytest tests/test_workflow_receipt_poster.py -q` and `python3 -m py_compile scripts/dispatch/workflow_receipt_poster.py scripts/dispatch/write_workflow_provenance.py`.
