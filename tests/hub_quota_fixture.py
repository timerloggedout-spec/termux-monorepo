"""Test-only canonical quota records; fake providers still traverse real admission."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from fastapi.testclient import TestClient
from llm_api_hub.server.admission import QuotaAdmission


def seed_quota(path: Path, models, *, remaining=1000, remaining_tokens=1000000,
               token_quota_models=None):
    now = datetime.now(timezone.utc)
    # Stable reset window allows refresh/in-flight accounting to be exercised.
    reset = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = []
    for model in sorted(set(models)):
        provider = model.split("/", 1)[0] if "/" in model else "openrouter"
        row = {"account": "fixture-free-account", "provider": provider,
               "model": model, "scope": "fixture-account-requests",
               "free_account_verified": True, "evidence_status": "confirmed", "horizon": "H0",
               "observed_at": now.isoformat(), "reset_at": reset.isoformat(),
               "remaining": remaining}
        if remaining_tokens is not None and (token_quota_models is None or model in token_quota_models):
            row["remaining_tokens"] = remaining_tokens
        rows.append(row)
    path.write_text(json.dumps({"schema_version": 1, "records": rows}), encoding="utf-8")
    return QuotaAdmission(records_path=path, db_path=path.with_suffix(".sqlite"))


class SeededQuotaClient(TestClient):
    """Install explicit fake quota for each requested test model, never skip reserve."""
    def __init__(self, module, directory):
        self.quota_path = Path(directory) / "quota.json"
        self.models = set()
        module.admission = seed_quota(self.quota_path, [])
        module.runtime.preflight_wrapper = lambda: None
        super().__init__(module.app)

    def request(self, method, url, **kwargs):
        body = kwargs.get("json")
        if method.upper() == "POST" and str(url).endswith("/v1/chat/completions") and isinstance(body, dict):
            model = body.get("model")
            if isinstance(model, str):
                self.models.add(model)
                token_quota_models = {item for item in self.models if not item.startswith("wrapper/")}
                seed_quota(self.quota_path, self.models, token_quota_models=token_quota_models)
        return super().request(method, url, **kwargs)
