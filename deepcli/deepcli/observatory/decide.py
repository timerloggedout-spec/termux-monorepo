"""Decision stage — verify text with a typed decision provider.

System One endpoints return native Choice / Score / Noul answers.
Gemini uses schema-constrained JSON generation through a separate,
training-free adapter; its numeric outputs remain uncalibrated model estimates.
"""
from __future__ import annotations

DEFAULT_RUBRIC = {
    "quality": "0..1 overall quality of the response",
    "grounding": "0..1 factual grounding; penalize fabrication",
}

SUPPORTED_INSTRUCTIONS = (
    "Is the text free of fabricated claims — every claim supported "
    "rather than invented?")


def rubric_questions(rubric: dict) -> dict:
    questions = {
        field: {"type": "score", "instructions": str(desc),
                "criteria": ["0", "1"]}
        for field, desc in rubric.items()
    }
    questions["supported"] = {
        "type": "noul", "instructions": SUPPORTED_INSTRUCTIONS}
    return questions


async def decide_check(state: str, rubric: dict | None = None,
                       base_url: str = "", model: str = "",
                       transport=None, provider: str = "systemone") -> dict:
    rubric = rubric or DEFAULT_RUBRIC
    if provider == "gemini":
        from ..llm.adapters.gemini import Adapter
        client = Adapter(transport=transport)
        role = "gemini-decision"
        calibration = "uncalibrated-model-estimate"
    elif provider == "systemone":
        from ..llm.adapters.systemone import Adapter
        client = Adapter(transport=transport, base_url=base_url or None)
        role = "systemone"
        calibration = "provider-defined"
    else:
        return {"role": "decision", "provider": provider, "ok": False,
                "error": f"unsupported decision provider: {provider}"}
    if model:
        client.model = model
    try:
        dec = await client.decide(state, rubric_questions(rubric))
    except Exception as e:  # stage failures become recorded results
        return {"role": role, "provider": provider, "ok": False,
                "model": model or client.model,
                "base_url": getattr(client, "base_url", ""),
                "calibration": calibration,
                "tokens_in": getattr(e, "tokens_in", None),
                "tokens_out": getattr(e, "tokens_out", None),
                "latency_ms": getattr(e, "latency_ms", None),
                "error": f"{type(e).__name__}: {e}"}
    scores = {}
    for field in rubric:
        ans = dec.answers.get(field, {})
        if isinstance(ans, dict) and "score" in ans:
            scores[field] = ans["score"]
    supported = dec.answers.get("supported", {})
    return {
        "role": role,
        "provider": provider,
        "ok": bool(dec.answers),
        "model": dec.model,
        "base_url": getattr(client, "base_url", ""),
        "calibration": calibration,
        "scores": scores,
        "supported": supported.get("noul") if isinstance(
            supported, dict) else None,
        "answers": dec.answers,
        "tokens_in": dec.tokens_in,
        "tokens_out": dec.tokens_out,
        "latency_ms": dec.latency_ms,
    }
