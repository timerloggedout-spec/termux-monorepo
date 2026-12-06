import json
import pathlib
import subprocess
import sys

TOOL = pathlib.Path(__file__).resolve().parents[1] / "matrice_search.py"


def run(args, seed):
    return subprocess.run([sys.executable, str(TOOL), "--seed", str(seed), *args],
                          capture_output=True, text=True)


def seed_file(tmp_path):
    seed = {
        "schema_version": 1,
        "sources": [{"source_id": "s", "title": "source", "url": "https://example.org",
                     "source_type": "test", "authority": "fixture"}],
        "concepts": [{"concept_id": "demo.alpha", "domain_id": "demo", "preferred_label": "alpha",
                      "definition": "first", "status": "candidate", "version": 1, "source_ids": ["s"]}],
        "labels": [{"label_id": "lbl-alpha", "concept_id": "demo.alpha", "text": "alp",
                    "label_type": "symbolic_notation", "language": "en", "audience": "expert",
                    "register": "formal", "status": "candidate", "source_ids": ["s"]}],
        "mappings": []
    }
    path = tmp_path / "seed.json"
    path.write_text(json.dumps(seed), encoding="utf-8")
    return path


def test_search(tmp_path):
    result = run(["search", "alp"], seed_file(tmp_path))
    assert result.returncode == 0 and "demo.alpha" in result.stdout


def test_screen_collision(tmp_path):
    seed = seed_file(tmp_path)
    entry = tmp_path / "entry.json"
    entry.write_text(json.dumps({"concept_id": "demo.alpha", "domain_id": "demo"}), encoding="utf-8")
    assert run(["screen", str(entry)], seed).returncode == 1


def test_add_and_validate(tmp_path):
    seed = seed_file(tmp_path)
    entry = tmp_path / "entry.json"
    entry.write_text(json.dumps({"concept": {"concept_id": "demo.beta", "domain_id": "demo",
                                             "preferred_label": "beta", "definition": "second",
                                             "version": 1, "source_ids": ["s"]}}), encoding="utf-8")
    assert run(["add", str(entry)], seed).returncode == 0
    assert run(["validate"], seed).returncode == 0


def test_batch_import_is_idempotent(tmp_path):
    seed = seed_file(tmp_path)
    catalog = tmp_path / "catalog.json"
    payload = {
        "catalog_version": 1,
        "sources": [{"source_id": "math-source", "title": "Math", "url": "https://example.org/math",
                     "source_type": "reference", "authority": "fixture"}],
        "entries": [{
            "concept": {"concept_id": "calculus.derivative", "domain_id": "calculus",
                        "preferred_label": "derivative", "definition": "rate of change",
                        "status": "candidate", "version": 1, "source_ids": ["math-source"]},
            "labels": [{"label_id": "lbl-derivative-symbol", "concept_id": "calculus.derivative",
                        "text": "f′(x)", "label_type": "symbolic_notation", "language": "en",
                        "audience": "expert", "register": "formal", "status": "candidate",
                        "source_ids": ["math-source"]}]
        }]
    }
    catalog.write_text(json.dumps(payload), encoding="utf-8")
    assert run(["import-catalog", str(catalog)], seed).returncode == 0
    first = json.loads(seed.read_text(encoding="utf-8"))
    assert len(first["concepts"]) == 2 and len(first["labels"]) == 2
    assert run(["import-catalog", str(catalog)], seed).returncode == 0
    assert json.loads(seed.read_text(encoding="utf-8")) == first


def test_batch_import_rejects_in_domain_symbol_collision_atomically(tmp_path):
    seed = seed_file(tmp_path)
    catalog = tmp_path / "catalog.json"
    payload = {
        "catalog_version": 1,
        "sources": [],
        "entries": [{
            "concept": {"concept_id": "demo.beta", "domain_id": "demo",
                        "preferred_label": "beta", "definition": "second",
                        "status": "candidate", "version": 1, "source_ids": ["s"]},
            "labels": [{"label_id": "lbl-beta-symbol", "concept_id": "demo.beta",
                        "text": "alp", "label_type": "symbolic_notation", "language": "en",
                        "audience": "expert", "register": "formal", "status": "candidate",
                        "source_ids": ["s"]}]
        }]
    }
    catalog.write_text(json.dumps(payload), encoding="utf-8")
    original = seed.read_text(encoding="utf-8")
    assert run(["import-catalog", str(catalog)], seed).returncode == 1
    assert seed.read_text(encoding="utf-8") == original
