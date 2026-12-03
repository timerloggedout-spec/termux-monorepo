import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BASELINE_G4F_REFERENCE_IDS = {
    "g4f.agenttools", "g4f.airforce", "g4f.antigravity", "g4f.arena",
    "g4f.bingcreateimages", "g4f.blackboxpro", "g4f.blackforestlabs_flux1dev",
    "g4f.blackforestlabs_flux1kontextdev", "g4f.bravesearch", "g4f.cachedsearch",
    "g4f.cerebras", "g4f.chatgpt", "g4f.claude", "g4f.cloudflare",
    "g4f.cohereforai_c4ai_command", "g4f.copilot", "g4f.copilotapp",
    "g4f.deepinfra", "g4f.deepseek", "g4f.elevenlabs", "g4f.g4fspace",
    "g4f.gemini", "g4f.geminicli", "g4f.geminipro", "g4f.githubcopilot",
    "g4f.glm", "g4f.googleaimode", "g4f.googlesearch", "g4f.grok",
    "g4f.groq", "g4f.hailuoai", "g4f.huggingchat", "g4f.huggingface",
    "g4f.huggingfacemedia", "g4f.huggingspace", "g4f.kilocode", "g4f.llm7",
    "g4f.markitdown", "g4f.metaai", "g4f.metaaiaccount", "g4f.microsoftdesigner",
    "g4f.nvidia", "g4f.ollama", "g4f.omniroute", "g4f.openaifm",
    "g4f.openrouterfree", "g4f.operaaria", "g4f.perplexity", "g4f.pi",
    "g4f.pollinations", "g4f.pollinationsaudio", "g4f.pollinationsimage",
    "g4f.puter", "g4f.qwen", "g4f.relayrouter", "g4f.stabilityai_sd35large",
    "g4f.teachanything", "g4f.whiterabbitneo", "g4f.you", "g4f.yqcloud",
}


def test_provider_quota_registry_preserves_floor_and_all_g4f_reference_rows():
    registry = json.loads(
        (ROOT / "ops" / "quota" / "registry.json").read_text(encoding="utf-8")
    )
    services = registry["services"]
    assert len(services) >= 172

    by_id = {row["id"]: row for row in services}
    assert BASELINE_G4F_REFERENCE_IDS <= by_id.keys()
    for service_id in BASELINE_G4F_REFERENCE_IDS:
        live = str(by_id[service_id].get("live", ""))
        assert "REFERENCE_ONLY" in live
        assert "runtime_eligible=false" in live
