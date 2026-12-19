"""Benchmark configurations, execution and paired summaries."""

import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from typing import Iterator

import pandas as pd

from .algorithms import PYTHON_ALGORITHMS, DetectionResult, detect_communities, labels_are_maximal
from .baselines import run_author_reference, run_leiden, to_igraph
from .data import generate_graph, graph_statistics
from .metrics import evaluate_partition


RAW_COLUMNS = (
    "run_id", "experiment_id", "experiment_type", "profile", "case_id", "dataset",
    "algorithm", "order_position", "n_nodes", "n_edges", "n_isolates", "n_communities_true",
    "target_average_degree", "average_degree", "mixing_mu", "mixing_mu_realized",
    "graph_seed", "algorithm_seed", "graph_sha256", "graph_preparation_seconds",
    "timeout_seconds", "runtime_seconds", "nmi", "ari", "acc", "modularity",
    "n_predicted_clusters", "node_visits", "update_visits", "check_visits", "label_updates",
    "neighbor_examinations", "sweeps", "requeues", "final_maximality", "status", "backend", "error",
)
GROUP = ["case_id", "dataset", "n_nodes", "target_average_degree", "mixing_mu"]
MEASURES = [
    "runtime_seconds", "nmi", "ari", "acc", "modularity", "n_predicted_clusters",
    "node_visits", "update_visits", "check_visits", "label_updates", "neighbor_examinations", "requeues",
]


def load_plan(path: Path, profile: str) -> dict:
    """Expand ``profile`` in the JSON at ``path`` into a benchmark plan.

    Return the experiment identifiers, canonical case IDs, allowed algorithms,
    timeout in seconds and ordered pairs of graph and algorithm seeds. Email
    cases share one topology. Missing profiles raise ``KeyError`` and invalid
    settings raise ``ValueError``.
    """
    config = json.loads(path.read_text(encoding="utf-8"))
    settings = config["profiles"][profile]
    cases = []
    for scenario in config["scenarios"]:
        name = scenario["dataset"]
        degree = scenario.get("average_degree")
        mixing_values = scenario.get("mixing_values", [None])
        if name == "sbm":
            mixing_values = settings.get("mixing_values", mixing_values)
        for size in settings.get("sizes", scenario["sizes"]):
            for mu in mixing_values:
                case_id = f"{name}-{size}"
                if degree is not None:
                    case_id += f"-d{degree:g}"
                if mu is not None:
                    case_id += f"-mu{mu:g}"
                cases.append({
                    "case_id": case_id, "dataset": name, "n_nodes": size, "average_degree": degree,
                    "mixing_mu": mu, "n_communities": scenario.get("n_communities"),
                })
    algorithms = settings.get("algorithms", config["algorithms"])
    if not algorithms or set(algorithms).difference((*PYTHON_ALGORITHMS, "leiden")):
        raise ValueError("the configuration contains an unsupported algorithm")
    if len(set(algorithms)) != len(algorithms) or len({c["case_id"] for c in cases}) != len(cases):
        raise ValueError("duplicate algorithms or cases")
    graph_seed_step = 0 if all(case["dataset"] == "email_eu_core" for case in cases) else 1
    seed_pairs = [
        [config["graph_seed_start"] + repeat * graph_seed_step, config["algorithm_seed_start"] + repeat]
        for repeat in range(settings["repeats"])
    ]
    if not cases or not seed_pairs or config["timeout_seconds"] <= 0:
        raise ValueError("the experiment must have cases, seeds and a positive timeout")
    return {
        "experiment_id": config["experiment_id"], "experiment_type": config["experiment_type"],
        "profile": profile, "algorithms": algorithms, "cases": cases, "seed_pairs": seed_pairs,
        "timeout_seconds": config["timeout_seconds"],
    }


def run_id(plan: dict, case: dict, algorithm: str, graph_seed: int, algorithm_seed: int) -> str:
    """Return a stable trial identifier for CSV, tracking and verification.

    Combine the experiment and profile in ``plan``, the scenario in ``case``,
    the ``algorithm`` name and both ``graph_seed`` and ``algorithm_seed``.
    """
    return f"{plan['experiment_id']}-{plan['profile']}-{case['case_id']}-{algorithm}-g{graph_seed}-a{algorithm_seed}"


def _leiden_worker(graph, seed, pipe, n_iterations):
    """Prepare graph, then send readiness and a seeded Leiden result via pipe.

    Pass n_iterations to the optimiser. Report exceptions through the pipe,
    close it and return None in the child process.
    """
    with pipe:
        try:
            prepared = to_igraph(graph)
            pipe.send(("ready", None))
            pipe.send(("result", run_leiden(prepared, seed, n_iterations=n_iterations)))
        except Exception as exc:
            pipe.send(("error", f"{type(exc).__name__}: {exc}"))


def _run_leiden_with_timeout(graph, seed, timeout, n_iterations):
    """Run seeded Leiden for n_iterations in a disposable process.

    Return a DetectionResult, with empty labels on timeout (seconds after
    readiness). Raise RuntimeError on setup or reported worker failure.
    Always reap the started process.
    """
    import multiprocessing as mp

    context = mp.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=_leiden_worker, args=(graph, seed, sender, n_iterations))
    with receiver, sender:
        process.start()
        sender.close()
        try:
            if not receiver.poll(60):
                raise RuntimeError("Leiden graph preparation exceeded 60 seconds")
            stage, payload = receiver.recv()
            if stage != "ready":
                raise RuntimeError(payload)
            start = perf_counter()
            if not receiver.poll(timeout):
                return DetectionResult((), perf_counter() - start, "timeout", "leidenalg+igraph")
            stage, payload = receiver.recv()
            if stage != "result":
                raise RuntimeError(payload)
            if payload.runtime_seconds >= timeout:
                return DetectionResult((), payload.runtime_seconds, "timeout", payload.backend)
            return payload
        finally:
            if process.is_alive():
                process.terminate()
            process.join(2)
            if process.is_alive():
                process.kill()
                process.join()
            process.close()


def run_trial(graph, truth, algorithm, algorithm_seed, timeout, *, reference=None,
              include_labels=False, leiden_iterations=2) -> dict:
    """Evaluate a seeded ``algorithm`` on ``graph`` with a timeout in seconds.

    ``truth`` supplies evaluation labels in node order, or ``None`` for an
    unlabeled graph. ``reference`` optionally selects the external C binary.
    ``leiden_iterations`` controls the library Leiden iteration budget.
    Return status, runtime and counters when available, with metrics on
    successful runs and membership only when ``include_labels`` is true.
    A timeout, visit limit, invariant failure or execution error omits metrics.
    """
    try:
        if reference is not None:
            result = run_author_reference(reference, graph, algorithm, algorithm_seed, timeout)
        elif algorithm == "leiden":
            result = _run_leiden_with_timeout(graph, algorithm_seed, timeout, leiden_iterations)
        else:
            result = detect_communities(graph, algorithm, algorithm_seed, timeout=timeout)
        scores = {key: getattr(result, key) for key in (
            "runtime_seconds", "status", "backend", "node_visits", "update_visits", "check_visits",
            "label_updates", "neighbor_examinations", "sweeps", "requeues",
        )}
        if result.status != "ok":
            return scores
        if algorithm in PYTHON_ALGORITHMS:
            scores["final_maximality"] = labels_are_maximal(graph, result.labels)
            if not scores["final_maximality"]:
                scores.update(status="invariant_failed", error="final label is not maximal")
                return scores
        scores.update(evaluate_partition(graph, result.labels, truth))
        if include_labels:
            scores["labels"] = result.labels
        return scores
    except Exception as exc:
        backend = "leidenalg+igraph" if algorithm == "leiden" else "python"
        return {
            "status": "error", "backend": "igraph-author-reference" if reference else backend,
            "error": f"{type(exc).__name__}: {exc}",
        }


def iter_runs(plan: dict, *, reference=None, email_dataset=None) -> Iterator[dict]:
    """Yield one raw result dictionary per case, seed pair and algorithm.

    ``plan`` supplies the cases, paired seeds, algorithms and time budget.
    ``reference`` optionally selects the external C executable. E4 requires
    a prepared ``email_dataset``, reused across seeds. Synthetic graphs are
    generated once per case and seed pair and shared by all algorithms.
    """
    algorithms = plan["algorithms"]
    timeout = plan["timeout_seconds"]
    for case in plan["cases"]:
        fixed_graph = case["dataset"] == "email_eu_core"
        if fixed_graph:
            if email_dataset is None or email_dataset.graph.n_nodes != case["n_nodes"]:
                raise ValueError("E4 requires its prepared email-Eu-core graph")
            stats = graph_statistics(email_dataset)
        for repeat, (graph_seed, algorithm_seed) in enumerate(plan["seed_pairs"]):
            if fixed_graph:
                dataset, preparation = email_dataset, None
            else:
                start = perf_counter()
                dataset = generate_graph(case, graph_seed)
                preparation = perf_counter() - start
                stats = graph_statistics(dataset)
            offset = repeat % len(algorithms)
            order = algorithms[offset:] + algorithms[:offset]
            for position, algorithm in enumerate(order):
                row = dict.fromkeys(RAW_COLUMNS)
                row.update({
                    "run_id": run_id(plan, case, algorithm, graph_seed, algorithm_seed),
                    "experiment_id": plan["experiment_id"], "experiment_type": plan["experiment_type"],
                    "profile": plan["profile"], "case_id": case["case_id"], "dataset": case["dataset"],
                    "algorithm": algorithm, "order_position": position, "graph_seed": graph_seed,
                    "algorithm_seed": algorithm_seed, "target_average_degree": case["average_degree"],
                    "mixing_mu": case["mixing_mu"], "graph_preparation_seconds": preparation,
                    "timeout_seconds": timeout,
                })
                row.update(stats)
                options = {"reference": reference} if reference is not None else {}
                row.update(run_trial(dataset.graph, dataset.truth, algorithm, algorithm_seed, timeout, **options))
                yield row


def summarize(raw: pd.DataFrame) -> pd.DataFrame:
    """Summarise the trial DataFrame ``raw`` by configuration and algorithm.

    Return a DataFrame with counts for all attempts, including timeouts.
    Performance means and sample standard deviations use successful trials
    only. Graph statistics use all attempts.
    """
    rows = []
    for keys, group in raw.groupby(GROUP + ["algorithm"], dropna=False):
        row = dict(zip(GROUP + ["algorithm"], keys))
        valid = group[group.status == "ok"]
        maximal = valid.final_maximality.dropna()
        checked = group.final_maximality.dropna()
        row.update(
            n_attempted=len(group), n_ok=len(valid), n_timeout=int((group.status == "timeout").sum()),
            n_other_failure=int((~group.status.isin(["ok", "timeout"])).sum()),
            completion_rate=len(valid) / len(group),
            n_maximal_checked=len(checked), n_final_maximal=int(maximal.sum()),
            average_degree_mean=group.average_degree.mean(), mixing_mu_realized_mean=group.mixing_mu_realized.mean(),
        )
        for metric in MEASURES:
            values = pd.to_numeric(valid[metric], errors="raise")
            row[f"{metric}_mean"] = values.mean()
            row[f"{metric}_sd"] = values.std(ddof=1)
        rows.append(row)
    return pd.DataFrame(rows)


def paired_summary(raw: pd.DataFrame) -> pd.DataFrame:
    """Compare each alternative in trial DataFrame ``raw`` against FIFO FLPA.

    Match within each configuration on graph seed, algorithm seed and graph
    SHA-256. Return a DataFrame with total and successful pair counts. Use
    jointly successful pairs for differences (alternative minus FIFO) and
    require positive FIFO time for runtime ratios (alternative over FIFO).
    """
    rows = []
    pairing = ["graph_seed", "algorithm_seed", "graph_sha256"]
    for keys, group in raw.groupby(GROUP, dropna=False):
        control = group[group.algorithm == "flpa"]
        for algorithm, variant in group[group.algorithm != "flpa"].groupby("algorithm"):
            matched = variant.merge(control, on=pairing, suffixes=("_variant", "_fifo"), validate="one_to_one")
            valid = matched[(matched.status_variant == "ok") & (matched.status_fifo == "ok")]
            times = valid[valid.runtime_seconds_fifo > 0]
            ratios = times.runtime_seconds_variant / times.runtime_seconds_fifo
            ratio_of_means = (times.runtime_seconds_variant.mean() / times.runtime_seconds_fifo.mean()
                              if len(times) else None)
            row = dict(zip(GROUP, keys))
            row.update(algorithm=algorithm, n_pairs=len(matched), n_paired_ok=len(valid),
                       speedup_mean=ratios.mean(), speedup_sd=ratios.std(ddof=1),
                       ratio_of_paired_means=ratio_of_means)
            for metric in ("node_visits", "nmi", "ari", "acc", "n_predicted_clusters"):
                change = (pd.to_numeric(valid[f"{metric}_variant"])
                          - pd.to_numeric(valid[f"{metric}_fifo"]))
                row[f"{metric}_delta_mean"] = change.mean()
                row[f"{metric}_delta_sd"] = change.std(ddof=1)
            rows.append(row)
    return pd.DataFrame(rows)


def environment(root: Path) -> dict:
    """Collect metadata for a benchmark manifest.

    Use ``root`` as the working directory for Git and system queries. Return
    a dictionary with the UTC timestamp, platform, hardware, thread settings,
    Python and package versions, Git revision and source changes.
    """
    def command(args):
        try:
            return subprocess.check_output(args, cwd=root, stderr=subprocess.DEVNULL, text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            return None

    return {
        "utc_time": datetime.now(timezone.utc).isoformat(),
        "os": platform.platform(), "arch": platform.machine(), "logical_cpus": os.cpu_count(),
        "cpu_model": (os.environ.get("FLPA_CPU_MODEL") or
                      command(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor()),
        "memory_bytes": os.environ.get("FLPA_MEMORY_BYTES") or command(["sysctl", "-n", "hw.memsize"]),
        "thread_environment": {key: os.environ.get(key) for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")},
        "python": platform.python_version(),
        "packages": {name: version(name) for name in (
            "numpy", "scipy", "scikit-learn", "networkx", "pandas", "igraph", "leidenalg", "matplotlib", "marimo", "wandb",
        )},
        "source_commit": command(["git", "rev-parse", "HEAD"]),
        "source_changes": command([
            "git", "status", "--porcelain", "--untracked-files=all", "--", "src", "configs", "scripts",
            "pyproject.toml", "requirements.txt",
        ]),
    }


def read_saved_trials(directory: Path, plan: dict) -> pd.DataFrame:
    """Validate a saved experiment before displaying its trials.

    Read manifest.json and raw.csv from ``directory``. Return a DataFrame
    of trials only if the recorded configuration matches ``plan`` and the
    CSV bytes match the recorded SHA-256. Raise ValueError on either mismatch.
    """
    from hashlib import sha256
    from io import BytesIO

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["plan"] != plan:
        raise ValueError("saved notebook plan differs from configuration")
    data = (directory / "raw.csv").read_bytes()
    if sha256(data).hexdigest() != manifest["sha256"]["raw.csv"]:
        raise ValueError("saved notebook trials failed SHA-256 verification")
    return pd.read_csv(BytesIO(data))
