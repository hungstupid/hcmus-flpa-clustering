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
    manifest = {"plan": {"experiment_id": "e4", "profile": "main"}, "sha256": {raw.name: digest}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    existing = SimpleNamespace(id="run-original", name="e4-main", url="https://example.org/run-original",
                               config={"provenance": "benchmark_bundle"})

    class Api:
        @staticmethod
        def projects(entity):
            assert entity == "team"
            return [SimpleNamespace(name="project")]

        @staticmethod
        def runs(path, *, filters):
            assert path == "team/project" and filters == {"config.raw_csv_sha256": digest}
            return [existing]

    def unexpected_init(**kwargs):
        pytest.fail("an exact historical run already exists")

    monkeypatch.setattr(wandb, "Api", Api)
    monkeypatch.setattr(wandb, "init", unexpected_init)
    reused = track_bundle(tmp_path, "online", "project", entity="team", historical=True)
    assert reused["id"] == "run-original" and reused["reused"]
    assert reused["provenance"] == "benchmark_bundle"
    raw.write_text("status\nerror\n", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum mismatch"):
        track_bundle(tmp_path, "online", "project", entity="team", historical=True)
