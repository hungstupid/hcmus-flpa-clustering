"""Log verified benchmark CSVs and figures to a shared W&B project."""

import argparse
import json
import os
from pathlib import Path

import pandas as pd


def track_bundle(
    directory: Path, mode: str, project: str, *, entity=None, historical: bool = False,
) -> dict:
    """Log saved trials, optionally marking a historical import in W&B metadata."""
    import wandb

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    plan = manifest["plan"]
    name = f"{plan['experiment_id']}-{plan['profile']}"
    provenance = "historical_csv_import" if historical else "benchmark_bundle"
    with wandb.init(
        project=project, entity=entity, group=plan["experiment_id"], name=name,
        job_type=plan["experiment_type"], mode=mode, save_code=False,
        config={"plan": plan, "environment": manifest["environment"], "provenance": provenance,
                "raw_csv_sha256": manifest["sha256"]["raw.csv"]},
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
        record = {
            "project": project, "entity": run.entity or entity, "mode": mode, "id": run.id,
            "name": name, "url": run.url, "provenance": provenance,
        }

    print(json.dumps(record, ensure_ascii=False))
    return record


def main():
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
