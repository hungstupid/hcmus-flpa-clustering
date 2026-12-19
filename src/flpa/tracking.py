"""Log verified benchmark CSVs and figures to a shared W&B project."""

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path

import pandas as pd


def track_bundle(
    directory: Path, mode: str, project: str, *, entity=None, historical: bool = False,
) -> dict:
    """Log the verified benchmark bundle in ``directory`` to W&B ``project``.

    Use ``mode='offline'`` to stage files or ``mode='online'`` with an explicit
    ``entity`` to publish. ``historical`` records the import provenance. Return
    the run identity, mode, provenance and URL (``None`` offline). Online,
    reuse a run with the same raw CSV hash if it already exists. A missing or
    corrupted bundle fails before W&B is contacted.
    """
    import wandb

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    plan = manifest["plan"]
    name = f"{plan['experiment_id']}-{plan['profile']}"
    provenance = "historical_csv_import" if historical else "benchmark_bundle"
    required = {"raw.csv", "summary.csv", "paired.csv"}
    if not required.issubset(manifest["sha256"]):
        raise ValueError("missing CSV checksums")
    for filename, expected in manifest["sha256"].items():
        if directory.resolve() not in (directory / filename).resolve().parents:
            raise ValueError(f"invalid artifact path: {filename}")
        if sha256((directory / filename).read_bytes()).hexdigest() != expected:
            raise ValueError(f"bundle checksum mismatch: {filename}")
    digest = manifest["sha256"]["raw.csv"]
    identity = {"project": project, "entity": entity, "mode": mode, "name": name,
                "provenance": provenance, "raw_csv_sha256": digest}
    if mode == "online":
        if not entity:
            raise ValueError("online tracking requires the confirmed W&B entity")
        api = wandb.Api()
        if any(candidate.name == project for candidate in api.projects(entity)):
            # Early offline runs predate raw_csv_sha256. Never publish a second
            # run for the same experiment until its original artifact is checked.
            filters = {"$or": [{"config.raw_csv_sha256": digest}, {"displayName": name},
                               {"name": digest[:16]}]}
            existing = iter(api.runs(f"{entity}/{project}", filters=filters))
            prior = next(existing, None)
            if prior is not None:
                if next(existing, None) is not None:
                    raise ValueError(f"multiple runs already track {name} ({digest[:12]})")
                if prior.config.get("raw_csv_sha256") != digest:
                    raise ValueError(f"verify existing run {prior.id} before importing {name}")
                record = {**identity, "id": prior.id, "name": prior.name, "url": prior.url,
                          "provenance": prior.config.get("provenance"), "reused": True}
                print(json.dumps(record, ensure_ascii=False))
                return record
    with wandb.init(
        project=project, entity=entity, group=plan["experiment_id"], name=name,
        job_type=plan["experiment_type"], mode=mode, save_code=False, id=digest[:16],
        resume="never" if mode == "online" else None,
        config={"plan": plan, "environment": manifest["environment"], "provenance": provenance,
                "raw_csv_sha256": digest},
        settings=wandb.Settings(disable_git=True, console="off"),
    ) as run:
        tables = {
            key: wandb.Table(dataframe=pd.read_csv(directory / filename))
            for key, filename in (("trials", "raw.csv"), ("summary", "summary.csv"), ("paired", "paired.csv"))
        }
        run.log(tables)
        run.summary.update(manifest["counts"])
        artifact = wandb.Artifact(f"{name}-benchmark", type="benchmark-results")
        artifact.add_file(str(directory / "manifest.json"), name="manifest.json")
        for filename in manifest["sha256"]:
            artifact.add_file(str(directory / filename), name=filename)
        run.log_artifact(artifact)
        record = {**identity, "entity": run.entity or entity, "id": run.id, "url": run.url, "reused": False}

    print(json.dumps(record, ensure_ascii=False))
    return record


def main():
    """Read the bundle path and W&B options from the command line.

    Track the bundle offline by default, optionally write the tracking
    record to a new JSON file and return None.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mode", choices=("offline", "online"), default="offline")
    parser.add_argument("--project", default=os.environ.get("WANDB_PROJECT", "hcmus-flpa-clustering"))
    parser.add_argument("--entity", default=os.environ.get("WANDB_ENTITY"))
    parser.add_argument("--historical", action="store_true", help="label this as an import of old measurements")
    parser.add_argument("--record", type=Path, help="save the new tracking record to a fresh file")
    args = parser.parse_args()
    if args.record is not None and args.record.exists():
        parser.error("--record already exists")
    record = track_bundle(args.directory, args.mode, args.project, entity=args.entity, historical=args.historical)
    if args.record is not None:
        with args.record.open("x", encoding="utf-8") as file:
            json.dump(record, file, indent=2)
            file.write("\n")


if __name__ == "__main__":
    main()
