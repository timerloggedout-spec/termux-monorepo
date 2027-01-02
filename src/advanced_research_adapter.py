"""Opt-in, fork-isolated adapter for immutable AdvancedResearch source pin.

The fork boundary is containment for this pinned runtime, not an OS sandbox.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing
import os
import tempfile
import threading
import time
from pathlib import Path
from queue import Empty
from typing import Any, Callable

PIN = "a262cb9d9703681c5a5066f03eb9fb89ad4d9cae"
MAX_QUERY, MAX_QUERIES, MAX_AGENTS, MAX_TOKENS, MAX_SECONDS, MAX_OUTPUT = 500, 3, 3, 2048, 60, 8000
SOURCE_HASHES = {
    "LICENSE": "187603d159fb72abba3b51626d70758b1fdcc7c8ecd3db99235aca8c28d6e6c6",
    "pyproject.toml": "f16bdf7d3b35e53c28518805e26652bc974ec490c0e191e5b81af9d1be10968f",
    "requirements.txt": "6859af53cb7d7f0169ceb1be9ef64ee73c7e57bcc89d202f8ba0de5fae194a75",
    "advanced_research/main.py": "80ffc55c595eddab36f211dea1896efa324f9d9fe3a094f0535cb71df840d9c3",
    "advanced_research/prompts.py": "5e73fe4d937204720eccd2f5c1e132fe25d7004b4bb880ada8832d0aff3e11ff",
}


def verify_source(root: Path) -> None:
    root = Path(root).resolve()
    for rel, digest in SOURCE_HASHES.items():
        path = (root / rel).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("pinned source verification failed")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("pinned source verification failed")
    initializer = root / "advanced_research" / "__init__.py"
    if initializer.exists() and initializer.stat().st_size:
        raise ValueError("unexpected package initializer")


def validate(*, query: str, enabled: bool, agents: int, tokens: int,
             deadline_seconds: float, tools: tuple[str, ...]) -> None:
    if enabled is not True:
        raise PermissionError("AdvancedResearch execution is opt-in")
    if not isinstance(query, str) or not query.strip() or len(query) > MAX_QUERY:
        raise ValueError("query must contain 1..500 characters")
    if type(agents) is not int or not 1 <= agents <= MAX_AGENTS:
        raise ValueError("agent budget exceeds policy")
    if type(tokens) is not int or not agents + 1 <= tokens <= MAX_TOKENS:
        raise ValueError("token budget must cover director and each worker")
    if (isinstance(deadline_seconds, bool)
            or not isinstance(deadline_seconds, (int, float))
            or not 0 < deadline_seconds <= MAX_SECONDS):
        raise ValueError("deadline exceeds policy")
    if not tools or any(tool != "search" for tool in tools):
        raise ValueError("only injected search tool is permitted")


def _worker(root, workdir, query, agents, tokens, callbacks, correlation, ids, model, worker_contract, out):
    import sys
    import types
    import concurrent.futures

    os.chdir(workdir)
    verify_source(Path(root))
    search, inference = callbacks
    counts = {"search": 0, "inference": 0}
    count_lock = threading.Lock()
    per = tokens // (agents + 1)
    os.environ.clear()
    os.environ["PYTHONIOENCODING"] = "utf-8"
    stub_names = (
        "dotenv", "swarms", "swarms.prompts", "swarms.prompts.agent_conversation_aggregator",
        "swarms.structs", "swarms.structs.agent", "swarms.structs.conversation",
        "swarms.utils", "swarms.utils.history_output_formatter", "swarms_tools",
        "pydantic", "orjson", "loguru",
    )
    for name in stub_names:
        sys.modules[name] = types.ModuleType(name)
    sys.modules["dotenv"].load_dotenv = lambda *a, **k: False
    sys.modules["swarms.prompts.agent_conversation_aggregator"].AGGREGATOR_SYSTEM_PROMPT = ""

    class Conversation:
        def __init__(self, *a, **k):
            self.history = []

        def add(self, name, output):
            self.history.append((name, output))

        def get_history(self):
            return self.history

        def get_final_message(self):
            return self.history[-1][1] if self.history else ""

    sys.modules["swarms.structs.conversation"].Conversation = Conversation
    formatter = sys.modules["swarms.utils.history_output_formatter"]
    formatter.HistoryOutputType = list
    formatter.history_output_formatter = lambda conversation, type: conversation.get_final_message()
    sys.modules["pydantic"].BaseModel = type("BaseModel", (), {"__init__": lambda self, **kw: None})
    sys.modules["pydantic"].Field = lambda default=None, **kw: default
    sys.modules["orjson"].dumps = lambda *a, **k: b"{}"
    sys.modules["orjson"].OPT_INDENT_2 = 0
    sys.modules["loguru"].logger = types.SimpleNamespace(info=lambda *a, **k: None)

    def request_correlation(index: int) -> dict[str, str]:
        request_id = f"{correlation}-request-{index}"
        return {
            "run_id": ids[0] or correlation,
            "job_id": ids[1] or correlation,
            "request_id": request_id,
            "attempt_id": f"{request_id}-attempt-1",
            "parent_id": ids[2] or correlation,
            "adapter": "advanced-research",
            "source_revision": PIN,
        }

    class Agent:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def run(self, task=None, img=None, **kwargs):
            toolset = self.kwargs.get("tools", [])
            if toolset and toolset[0] is not fake_search:
                return execute_tool(task)
            evidence = fake_search(task)
            with count_lock:
                counts["inference"] += 1
            agent_name = str(self.kwargs.get("agent_name", "worker-1"))
            index = int(agent_name.rsplit("-", 1)[-1]) + 1
            system_prompt = str(self.kwargs.get("system_prompt", ""))[:1000]
            if worker_contract:
                system_prompt += "\n\nFrozen task contract:\n" + worker_contract
            return inference(
                model,
                [{"role": "system", "content": system_prompt},
                 {"role": "user", "content": str(task)[:MAX_QUERY] + "\nEvidence:\n" + str(evidence)[:2000]}],
                per,
                correlation=request_correlation(index),
            )

    class PolicyError(ValueError):
        pass

    def execute_tool(raw):
        with count_lock:
            counts["inference"] += 1
        response = inference(
            model,
            [{"role": "system", "content": f"Director: return JSON with a queries array containing 1..{agents} bounded research queries."},
             {"role": "user", "content": str(raw)[:MAX_QUERY]}],
            per,
            correlation=request_correlation(0),
        )
        try:
            data = json.loads(response)
        except Exception:
            raise PolicyError("director response invalid") from None
        queries = data.get("queries") if isinstance(data, dict) else None
        if (not isinstance(queries, list) or not 1 <= len(queries) <= agents
                or any(not isinstance(item, str) or not item.strip() or len(item) > MAX_QUERY for item in queries)):
            raise PolicyError("director query policy violation")
        return upstream.execute_worker_search_agents(queries)

    sys.modules["swarms.structs.agent"].Agent = Agent

    def fake_search(text):
        with count_lock:
            counts["search"] += 1
            count = counts["search"]
        if count > agents or not isinstance(text, str) or len(text) > MAX_QUERY:
            raise PolicyError("search budget exceeded")
        result = search(text)
        return (result if isinstance(result, str) else str(result))[:2000]

    sys.modules["swarms_tools"].exa_search = fake_search
    try:
        verify_source(Path(root))
        package_dir = Path(workdir) / "verified-source" / "advanced_research"
        package_dir.mkdir(parents=True, mode=0o700)
        for relative, expected in SOURCE_HASHES.items():
            if not relative.startswith("advanced_research/"):
                continue
            source = Path(root) / relative
            data = source.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("pinned source verification failed")
            destination = package_dir / Path(relative).name
            destination.write_bytes(data)
            if hashlib.sha256(destination.read_bytes()).hexdigest() != expected:
                raise ValueError("pinned source copy verification failed")
        sys.dont_write_bytecode = True
        package = types.ModuleType("advanced_research")
        package.__path__ = [str(package_dir)]
        sys.modules.pop("advanced_research", None)
        sys.modules.pop("advanced_research.main", None)
        sys.modules.pop("advanced_research.prompts", None)
        sys.modules["advanced_research"] = package
        from advanced_research import main as upstream

        # Private futures facade for the pinned runtime: capped workers plus
        # submission-order completion, scoped to the upstream module. Callback
        # code keeps the standard library module and its full API surface.
        real_futures = concurrent.futures
        futures_facade = types.ModuleType("advanced_research_futures_facade")
        futures_facade.__dict__.update(vars(real_futures))
        futures_facade.ThreadPoolExecutor = lambda max_workers=None, **kw: real_futures.ThreadPoolExecutor(
            max_workers=min(agents, max_workers or agents), **kw
        )
        futures_facade.as_completed = lambda futures, **kw: iter(list(futures))
        concurrent_facade = types.ModuleType("advanced_research_concurrent_facade")
        concurrent_facade.futures = futures_facade
        upstream.concurrent = concurrent_facade

        upstream.schema.worker_max_tokens = per
        runtime = upstream.AdvancedResearch(
            worker_model_name=model,
            director_model_name=model,
            director_max_tokens=per,
            max_loops=1,
            director_max_loops=1,
            export_on=False,
        )
        result = runtime.run(task=query)
        out.put({"ok": True, "result": str(result)[:MAX_OUTPUT], "calls": counts})
    except PolicyError as exc:
        out.put({"ok": False, "error": str(exc), "calls": counts})
    except BaseException:
        out.put({"ok": False, "error": "pinned runtime failed", "calls": counts})


def execute(*, query: str, enabled: bool = False, agents: int = 1,
            tokens: int = 1024, deadline_seconds: float = 30,
            tools: tuple[str, ...] = ("search",), source_root: Path,
            inference: Callable[..., Any], search: Callable[..., Any],
            correlation_id: str, model: str | None = None,
            worker_contract: str | None = None,
            research_class: type | None = None,
            cancel: threading.Event | None = None, run_id: str | None = None,
            job_id: str | None = None, parent_id: str | None = None) -> dict[str, Any]:
    validate(query=query, enabled=enabled, agents=agents, tokens=tokens,
             deadline_seconds=deadline_seconds, tools=tools)
    if not callable(inference) or not callable(search):
        raise ValueError("inference and search callbacks must be callable")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("an explicit model is required")
    if worker_contract is not None and (
            not isinstance(worker_contract, str) or not worker_contract.strip() or len(worker_contract) > MAX_QUERY * 4):
        raise ValueError("worker_contract must contain at most 2000 characters")
    worker_contract = worker_contract.strip() if worker_contract is not None else None
    def valid_identifier(value: object, limit: int = 160) -> bool:
        return (isinstance(value, str) and 1 <= len(value) <= limit
                and all(c.isascii() and (c.isalnum() or c in "_.:-") for c in value))

    if not valid_identifier(correlation_id, 100):
        raise ValueError("valid correlation_id required")
    for name, value in (("run_id", run_id), ("job_id", job_id), ("parent_id", parent_id)):
        if value is not None and not valid_identifier(value):
            raise ValueError(f"valid {name} required")
    if research_class is not None:
        raise ValueError("custom research classes are forbidden")
    root = Path(source_root).resolve()
    verify_source(root)
    if cancel and cancel.is_set():
        raise InterruptedError("cancelled before execution")
    ctx = multiprocessing.get_context("fork")
    queue = ctx.Queue(maxsize=1)
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="advanced-research-") as workdir:
        process = ctx.Process(
            target=_worker,
            args=(str(root), workdir, query, agents, tokens, (search, inference),
                  correlation_id, (run_id, job_id, parent_id), model, worker_contract, queue),
            daemon=True,
        )
        try:
            process.start()
            deadline = started + deadline_seconds
            data = None
            def ensure_live():
                if cancel and cancel.is_set():
                    raise InterruptedError("cancelled")
                if time.monotonic() >= deadline:
                    raise TimeoutError("research process exceeded deadline and was terminated")

            while process.is_alive() and time.monotonic() < deadline:
                ensure_live()
                try:
                    data = queue.get(timeout=min(0.05, max(0, deadline - time.monotonic())))
                except Empty:
                    pass
                else:
                    ensure_live()
                    break
            if data is None and process.is_alive():
                raise TimeoutError("research process exceeded deadline and was terminated")
            if data is None:
                ensure_live()
                try:
                    data = queue.get(timeout=min(0.2, max(0, deadline - time.monotonic())))
                except Exception:
                    ensure_live()
                    raise RuntimeError("isolated pinned runtime failed") from None
                ensure_live()
            process.join(min(0.05, max(0, deadline - time.monotonic())))
            ensure_live()
            if not data.get("ok"):
                raise RuntimeError(f"isolated pinned runtime failed: {data.get('error')}")
            result = {"status": "completed", "correlation_id": correlation_id,
                      "source_revision": PIN, "result": data["result"],
                      "search_calls": data["calls"]["search"],
                      "inference_calls": data["calls"]["inference"],
                      "elapsed_seconds": round(time.monotonic() - started, 6)}
            ensure_live()
            return result
        finally:
            if process.is_alive():
                process.terminate()
                process.join(0.2)
                if process.is_alive():
                    process.kill()
                    process.join(0.5)
            queue.close()
            queue.join_thread()
