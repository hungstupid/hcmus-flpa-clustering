import json
from hashlib import sha256
from types import SimpleNamespace

import pytest
import wandb

from flpa.tracking import track_bundle


def test_online_tracking_reuses_exact_raw_digest(tmp_path, monkeypatch):
    raw = tmp_path / "raw.csv"
    raw.write_text("status\nok\n", encoding="utf-8")
    digest = sha256(raw.read_bytes()).hexdigest()
    checksums = {raw.name: digest}
    for name in ("summary.csv", "paired.csv"):
        (tmp_path / name).write_bytes(raw.read_bytes())
        checksums[name] = digest
    manifest = {"plan": {"experiment_id": "e4", "profile": "main"}, "sha256": checksums}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    existing = SimpleNamespace(id="run-original", name="e4-main", url="https://example.org/run-original",
                               config={"provenance": "benchmark_bundle", "raw_csv_sha256": digest})

    class Api:
        @staticmethod
        def projects(entity):
            assert entity == "team"
            return [SimpleNamespace(name="project")]

        @staticmethod
        def runs(path, *, filters):
            assert path == "team/project"
            assert {"config.raw_csv_sha256": digest} in filters["$or"]
            assert {"displayName": "e4-main"} in filters["$or"]
            return [existing]

    def unexpected_init(**kwargs):
        pytest.fail("an exact historical run already exists")

    monkeypatch.setattr(wandb, "Api", Api)
    monkeypatch.setattr(wandb, "init", unexpected_init)
    reused = track_bundle(tmp_path, "online", "project", entity="team", historical=True)
    assert reused["id"] == "run-original" and reused["reused"]
    assert reused["provenance"] == "benchmark_bundle"
    existing.config.pop("raw_csv_sha256")
    with pytest.raises(ValueError, match="verify existing run"):
        track_bundle(tmp_path, "online", "project", entity="team", historical=True)
    raw.write_text("status\nerror\n", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum mismatch"):
        track_bundle(tmp_path, "online", "project", entity="team", historical=True)


def test_historical_import_stages_tables_and_preserves_timeout(tmp_path, monkeypatch):
    from pathlib import Path

    directory = Path(__file__).resolve().parents[1] / "results/robustness/e2_leiden_iterations"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WANDB_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("WANDB_CACHE_DIR", str(tmp_path / "cache"))
    record = track_bundle(directory, "offline", "hcmus-flpa-clustering", historical=True)
    assert record["provenance"] == "historical_csv_import"
    assert record["id"] == sha256((directory / "raw.csv").read_bytes()).hexdigest()[:16]
    assert not record["url"]
    tables = {p.name.split("_")[0]: json.loads(p.read_bytes())
              for p in (tmp_path / "wandb").glob("offline-run-*/files/media/table/*.json")}
    assert tables.keys() == {"trials", "summary", "paired"}
    trials = tables["trials"]
    assert len(trials["data"]) == 20 and len(tables["paired"]["data"]) == 4
    assert sum(row[trials["columns"].index("status")] == "timeout" for row in trials["data"]) == 6
