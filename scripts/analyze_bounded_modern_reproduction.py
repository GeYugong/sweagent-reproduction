#!/usr/bin/env python3
"""Finalize the preregistered 828-cell bounded modern SWE-agent study."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import re
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "conf" / "bounded_modern_reproduction.yaml"
TRACE_ROOT = ROOT / "outputs" / "traces"
LOG_ROOT = ROOT / "outputs" / "logs"
MANIFEST_ROOT = ROOT / "data" / "manifests"
DERIVED_ROOT = ROOT / "data" / "derived"
BASELINE_PATH = MANIFEST_ROOT / "modern_dev20_baseline_analysis.json"
NONRETRY_PATH = MANIFEST_ROOT / "nonretry_after_model_response.json"
RETRY_PATH = MANIFEST_ROOT / "zero_model_response_retries.json"
LEDGER_PATH = MANIFEST_ROOT / "bounded_modern_budget_ledger.json"
TERMINAL_PATH = MANIFEST_ROOT / "bounded_modern_terminal_scorecards.json"
ARTIFACT_INDEX_PATH = MANIFEST_ROOT / "bounded_modern_artifact_index.json"
ANALYSIS_PATH = MANIFEST_ROOT / "bounded_modern_final_analysis.json"
COST_FAILURE_PATH = MANIFEST_ROOT / "bounded_modern_cost_failure_ledger.json"
CELL_CSV_PATH = DERIVED_ROOT / "bounded_modern_cell_results.csv"
SUMMARY_CSV_PATH = DERIVED_ROOT / "bounded_modern_configuration_summary.csv"
PAIRWISE_CSV_PATH = DERIVED_ROOT / "bounded_modern_pairwise_comparisons.csv"
FAILURE_CSV_PATH = DERIVED_ROOT / "bounded_modern_failure_summary.csv"
REPORT_PATH = ROOT / "docs" / "reports" / "bounded_modern_reproduction_report.md"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected YAML object: {path}")
    return value


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def file_record(path: Path) -> dict[str, Any]:
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Cannot compute percentile of an empty collection")
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def exact_mcnemar_p(variant_wins: int, default_wins: int) -> float:
    discordant = variant_wins + default_wins
    if discordant == 0:
        return 1.0
    tail = sum(
        math.comb(discordant, index)
        for index in range(min(variant_wins, default_wins) + 1)
    ) / (2**discordant)
    return min(1.0, 2.0 * tail)


def holm_adjust(rows: list[dict[str, Any]]) -> None:
    ordered = sorted(enumerate(rows), key=lambda item: item[1]["p_value"])
    running = 0.0
    count = len(rows)
    for rank, (original_index, row) in enumerate(ordered, start=1):
        adjusted = min(1.0, row["p_value"] * (count - rank + 1))
        running = max(running, adjusted)
        rows[original_index]["holm_adjusted_p"] = running
        rows[original_index]["holm_reject_0_05"] = running < 0.05


def parse_usage(log_path: Path | None) -> dict[str, int]:
    if log_path is None or not log_path.is_file():
        return {"api_calls": 0, "input_tokens": 0, "output_tokens": 0}
    text = log_path.read_text(encoding="utf-8", errors="replace")
    patterns = {
        "api_calls": r"total_api_calls=([0-9_]+)",
        "input_tokens": r"total_tokens_sent=([0-9_]+)",
        "output_tokens": r"total_tokens_received=([0-9_]+)",
    }
    usage = {}
    for key, pattern in patterns.items():
        matches = re.findall(pattern, text)
        usage[key] = int(matches[-1].replace("_", "")) if matches else 0
    return usage


def trajectory_usage(path: Path | None) -> dict[str, int]:
    if path is None or not path.is_file():
        return {"api_calls": 0, "input_tokens": 0, "output_tokens": 0}
    payload = load_json(path)
    stats = payload.get("info", {}).get("model_stats", {})
    return {
        "api_calls": int(stats.get("api_calls", 0)),
        "input_tokens": int(stats.get("tokens_sent", 0)),
        "output_tokens": int(stats.get("tokens_received", 0)),
    }


def scorecard_outcome(scorecard: dict[str, Any]) -> str:
    statuses = set(scorecard.get("statuses", []))
    for outcome in ("RESOLVED_FULL", "RESOLVED_PARTIAL", "RESOLVED_NO"):
        if outcome in statuses:
            return outcome
    if "generated" not in statuses:
        return "NOT_GENERATED"
    if "applied" not in statuses:
        return "PATCH_APPLY_FAILED"
    return "EVALUATOR_TERMINAL_OTHER"


def run_id_for(batch_id: str, instance_id: str) -> str:
    return f"{batch_id}_{instance_id.replace('__', '_')}"


def find_trace_artifacts(trace_dir: Path, instance_id: str) -> dict[str, Path]:
    candidates = {
        "trajectory": trace_dir / f"{instance_id}.traj",
        "predictions": trace_dir / "all_preds.jsonl",
        "scorecard": trace_dir / "scorecards.json",
        "results": trace_dir / "results.json",
        "run_manifest": trace_dir / "run_manifest.txt",
        "args": trace_dir / "args.yaml",
    }
    return {name: path for name, path in candidates.items() if path.is_file()}


def outcome_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(row["outcome"] for row in rows).items()))


def numeric_summary(values: list[int]) -> dict[str, float | int]:
    if not values:
        return {
            "sum": 0,
            "mean": 0.0,
            "median": 0.0,
            "minimum": 0,
            "maximum": 0,
        }
    return {
        "sum": sum(values),
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "minimum": min(values),
        "maximum": max(values),
    }


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row.get(field) for field in fields} for row in rows)


def main() -> int:
    config = load_yaml(CONFIG_PATH)
    configurations = config["experiment"]["configuration_ids"]
    retry_payload = load_json(RETRY_PATH)
    nonretry_payload = load_json(NONRETRY_PATH)
    baseline_payload = load_json(BASELINE_PATH)
    ledger = load_json(LEDGER_PATH)

    cells: dict[tuple[str, int, str], dict[str, Any]] = {}
    batch_metadata: dict[str, dict[str, Any]] = {}
    batch_to_key: dict[str, tuple[str, int]] = {}
    plan_records = []
    for repetition in range(1, 5):
        stage = f"R{repetition}"
        plan_path = MANIFEST_ROOT / f"bounded_modern_r{repetition}_plan.json"
        plan = load_json(plan_path)
        plan_records.append(file_record(plan_path))
        for batch in plan["batches"]:
            batch_id = batch["batch_id"]
            batch_metadata[batch_id] = batch
            batch_to_key[batch_id] = (batch["configuration_id"], repetition)
        for cell in plan["cells"]:
            key = (
                cell["configuration_id"],
                int(cell["repetition"]),
                cell["instance_id"],
            )
            if key in cells:
                raise ValueError(f"Duplicate planned cell: {key}")
            cells[key] = {**cell, "stage": stage}
    if len(cells) != 828:
        raise ValueError(f"Expected 828 planned cells, found {len(cells)}")

    retry_by_cell = {
        (entry["batch_id"], entry["instance_id"]): entry
        for entry in retry_payload["entries"]
    }
    nonretry_by_cell = {
        (entry["batch_id"], entry["instance_id"]): entry
        for entry in nonretry_payload["entries"]
    }
    if len(nonretry_by_cell) != len(nonretry_payload["entries"]):
        raise ValueError("Nonretry manifest contains duplicate cell entries")

    sorted_batch_ids = sorted(batch_to_key, key=len, reverse=True)
    scored_candidates: dict[tuple[str, int, str], list[dict[str, Any]]] = defaultdict(list)
    for scorecard_path in sorted(TRACE_ROOT.glob("bounded_r*_*/*scorecards.json")):
        run_id = scorecard_path.parent.name
        matched_batch = next(
            (
                batch_id
                for batch_id in sorted_batch_ids
                if run_id.startswith(f"{batch_id}_")
            ),
            None,
        )
        if matched_batch is None:
            continue
        configuration_id, repetition = batch_to_key[matched_batch]
        for scorecard in json.loads(scorecard_path.read_text(encoding="utf-8")):
            instance_id = scorecard.get("instance_id")
            key = (configuration_id, repetition, instance_id)
            if key not in cells:
                raise ValueError(f"Scorecard does not map to a planned cell: {key}")
            scored_candidates[key].append(
                {
                    "run_id": run_id,
                    "trace_dir": scorecard_path.parent,
                    "scorecard": scorecard,
                }
            )

    duplicate_scorecards = {
        key: values for key, values in scored_candidates.items() if len(values) > 1
    }
    if duplicate_scorecards:
        raise ValueError(
            "Multiple evaluator scorecards map to one cell: "
            + ", ".join(map(str, duplicate_scorecards))
        )

    baseline_by_instance = {
        row["instance_id"]: row for row in baseline_payload["observations"]
    }
    terminal_rows = []
    artifact_rows = []
    bounded_evaluator_count = 0
    protocol_terminal_count = 0
    credited_count = 0

    for key in sorted(
        cells,
        key=lambda item: (
            item[1],
            configurations.index(item[0]),
            item[2],
        ),
    ):
        configuration_id, repetition, instance_id = key
        planned = cells[key]
        batch_id = planned.get("batch_id")
        artifacts: dict[str, Path] = {}
        protocol_note = None
        scorecard = None
        exit_status = None
        turns = None

        if planned["status"] == "CREDITED_EXISTING_BASELINE":
            credited = baseline_by_instance.get(instance_id)
            if credited is None:
                raise ValueError(f"Credited baseline row is missing: {instance_id}")
            source = "CREDITED_EXISTING_BASELINE"
            outcome = credited["outcome"]
            resolved = bool(credited["resolved"])
            exit_status = credited.get("exit_status")
            usage = {
                "api_calls": int(credited.get("persisted_api_calls", 0)),
                "input_tokens": int(credited.get("persisted_input_tokens", 0)),
                "output_tokens": int(credited.get("persisted_output_tokens", 0)),
            }
            for name, record in credited["raw_files"].items():
                if record is None:
                    continue
                path = ROOT / record["path"]
                if not path.is_file():
                    raise FileNotFoundError(path)
                artifacts[name] = path
            run_id = credited["run_directory"]
            credited_count += 1
        elif key in scored_candidates:
            candidate = scored_candidates[key][0]
            run_id = candidate["run_id"]
            scorecard = candidate["scorecard"]
            source = "EVALUATOR_SCORECARD"
            outcome = scorecard_outcome(scorecard)
            resolved = outcome == "RESOLVED_FULL"
            exit_status = scorecard.get("exit_status")
            turns = scorecard.get("stats", {}).get("traj_num_steps")
            artifacts = find_trace_artifacts(candidate["trace_dir"], instance_id)
            required = {"trajectory", "predictions", "scorecard"}
            if not required.issubset(artifacts):
                raise ValueError(
                    f"Evaluated cell lacks raw artifacts {required - set(artifacts)}: {key}"
                )
            usage = trajectory_usage(artifacts["trajectory"])
            bounded_evaluator_count += 1
            manifest_entry = nonretry_by_cell.get((batch_id, instance_id))
            if manifest_entry is not None:
                protocol_note = manifest_entry["classification"]
        else:
            manifest_entry = nonretry_by_cell.get((batch_id, instance_id))
            if manifest_entry is None:
                raise ValueError(f"Planned cell has no terminal evidence: {key}")
            source = "PROTOCOL_TERMINAL"
            protocol_note = manifest_entry["classification"]
            resolved = False
            original_run_id = run_id_for(batch_id, instance_id)
            candidate_run_ids = [original_run_id]
            retry_entry = retry_by_cell.get((batch_id, instance_id))
            if retry_entry is not None:
                candidate_run_ids.append(retry_entry["retry_run_id"])
            available_logs = [
                (candidate_run_id, LOG_ROOT / f"{candidate_run_id}.log")
                for candidate_run_id in candidate_run_ids
                if (LOG_ROOT / f"{candidate_run_id}.log").is_file()
            ]
            if not available_logs:
                available_logs = [
                    (
                        candidate_run_id,
                        LOG_ROOT / f"{candidate_run_id}_runtime_setup.log",
                    )
                    for candidate_run_id in candidate_run_ids
                    if (
                        LOG_ROOT / f"{candidate_run_id}_runtime_setup.log"
                    ).is_file()
                ]
            if not available_logs:
                raise FileNotFoundError(
                    "Protocol terminal evidence log is missing for all retained "
                    "run IDs: " + ", ".join(candidate_run_ids)
                )
            run_id, log_path = max(
                available_logs,
                key=lambda item: (
                    parse_usage(item[1])["api_calls"],
                    candidate_run_ids.index(item[0]),
                ),
            )
            artifacts["terminal_log"] = log_path
            trace_dir = TRACE_ROOT / run_id
            if trace_dir.is_dir():
                artifacts.update(find_trace_artifacts(trace_dir, instance_id))
            usage = trajectory_usage(artifacts.get("trajectory"))
            if usage["api_calls"] == 0:
                usage = parse_usage(log_path)
            if "EVALUATOR_FAILURE" in protocol_note and "predictions" in artifacts:
                outcome = "EVALUATOR_FAILURE"
            elif "NO_PREDICTION" in protocol_note:
                outcome = "NOT_GENERATED"
            elif protocol_note == "ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY":
                outcome = "NOT_GENERATED"
            else:
                outcome = "PROTOCOL_TERMINAL_FAILURE"
            protocol_terminal_count += 1

        batch = batch_metadata.get(batch_id) if batch_id else None
        config_record = batch.get("config") if batch else None
        if config_record is None:
            config_record = {
                "path": "code/SWE-agent/config/default.yaml",
                "bytes": (ROOT / "code/SWE-agent/config/default.yaml").stat().st_size,
                "sha256": sha256_file(ROOT / "code/SWE-agent/config/default.yaml"),
            }
        else:
            config_path = ROOT / config_record["path"]
            if config_record["sha256"] != sha256_file(config_path):
                raise ValueError(f"Configuration hash drift: {config_path}")

        terminal = {
            "configuration_id": configuration_id,
            "repetition": repetition,
            "instance_id": instance_id,
            "stage": planned["stage"],
            "batch_id": batch_id or "credited_dev20_baseline",
            "run_id": run_id,
            "terminal_source": source,
            "outcome": outcome,
            "resolved_full": resolved,
            "evaluator_scorecard_present": scorecard is not None
            or source == "CREDITED_EXISTING_BASELINE",
            "protocol_classification": protocol_note,
            "exit_status": exit_status,
            "turns": turns,
            **usage,
        }
        terminal_rows.append(terminal)
        artifact_rows.append(
            {
                "configuration_id": configuration_id,
                "repetition": repetition,
                "instance_id": instance_id,
                "run_id": run_id,
                "terminal_source": source,
                "configuration": config_record,
                "artifacts": {
                    name: file_record(path)
                    for name, path in sorted(artifacts.items())
                },
            }
        )

    if not (
        len(terminal_rows) == 828
        and credited_count == 20
        and bounded_evaluator_count == 697
        and protocol_terminal_count == 111
    ):
        raise ValueError(
            "Unexpected terminal accounting: "
            f"rows={len(terminal_rows)}, credited={credited_count}, "
            f"bounded_evaluator={bounded_evaluator_count}, "
            f"protocol={protocol_terminal_count}"
        )

    rows_by_configuration = defaultdict(list)
    rows_by_key = {}
    for row in terminal_rows:
        rows_by_configuration[row["configuration_id"]].append(row)
        rows_by_key[
            (row["configuration_id"], row["repetition"], row["instance_id"])
        ] = row

    configuration_summary = []
    for configuration_id in configurations:
        rows = rows_by_configuration[configuration_id]
        if len(rows) != 92:
            raise ValueError(f"Configuration denominator is not 92: {configuration_id}")
        resolved = sum(row["resolved_full"] for row in rows)
        configuration_summary.append(
            {
                "configuration_id": configuration_id,
                "episode_cells": len(rows),
                "resolved_full": resolved,
                "resolve_rate": resolved / len(rows),
                "evaluator_scorecards": sum(
                    row["evaluator_scorecard_present"] for row in rows
                ),
                "protocol_terminals": sum(
                    row["terminal_source"] == "PROTOCOL_TERMINAL" for row in rows
                ),
                "api_calls": sum(row["api_calls"] for row in rows),
                "input_tokens": sum(row["input_tokens"] for row in rows),
                "output_tokens": sum(row["output_tokens"] for row in rows),
                "outcome_counts": outcome_counts(rows),
            }
        )

    instances = config["experiment"]["instances"]
    if instances != 23:
        raise ValueError("Frozen instance count is not 23")
    instance_ids = sorted({row["instance_id"] for row in terminal_rows})
    if len(instance_ids) != 23:
        raise ValueError(f"Observed instance count is not 23: {len(instance_ids)}")
    rng = random.Random(config["analysis_preregistration"]["bootstrap_seed"])
    resamples = [
        [rng.randrange(len(instance_ids)) for _ in instance_ids]
        for _ in range(10_000)
    ]

    pairwise = []
    for variant in configurations[1:]:
        variant_wins = 0
        default_wins = 0
        both_resolved = 0
        neither_resolved = 0
        cluster_differences: dict[str, list[int]] = defaultdict(list)
        for repetition in range(1, 5):
            for instance_id in instance_ids:
                default_value = int(
                    rows_by_key[("default_aci", repetition, instance_id)][
                        "resolved_full"
                    ]
                )
                variant_value = int(
                    rows_by_key[(variant, repetition, instance_id)]["resolved_full"]
                )
                difference = variant_value - default_value
                cluster_differences[instance_id].append(difference)
                if difference == 1:
                    variant_wins += 1
                elif difference == -1:
                    default_wins += 1
                elif default_value == 1:
                    both_resolved += 1
                else:
                    neither_resolved += 1
        observed = sum(map(sum, cluster_differences.values())) / 92
        bootstrapped = []
        for sample in resamples:
            total = sum(
                sum(cluster_differences[instance_ids[index]]) for index in sample
            )
            bootstrapped.append(total / 92)
        pairwise.append(
            {
                "variant": variant,
                "default_resolve_rate": next(
                    row["resolve_rate"]
                    for row in configuration_summary
                    if row["configuration_id"] == "default_aci"
                ),
                "variant_resolve_rate": next(
                    row["resolve_rate"]
                    for row in configuration_summary
                    if row["configuration_id"] == variant
                ),
                "resolve_rate_difference": observed,
                "cluster_bootstrap_ci_low": percentile(bootstrapped, 0.025),
                "cluster_bootstrap_ci_high": percentile(bootstrapped, 0.975),
                "variant_wins": variant_wins,
                "default_wins": default_wins,
                "both_resolved": both_resolved,
                "neither_resolved": neither_resolved,
                "discordant_pairs": variant_wins + default_wins,
                "p_value": exact_mcnemar_p(variant_wins, default_wins),
                "bootstrap_resamples": 10_000,
                "bootstrap_seed": 42,
            }
        )
    holm_adjust(pairwise)

    failure_counter = Counter()
    for row in terminal_rows:
        if row["resolved_full"]:
            failure_counter["RESOLVED_FULL"] += 1
        elif row["protocol_classification"]:
            failure_counter[row["protocol_classification"]] += 1
        else:
            failure_counter[row["outcome"]] += 1
    failure_summary = [
        {"classification": key, "count": value}
        for key, value in sorted(failure_counter.items())
    ]

    terminal_document = {
        "schema_version": 1,
        "as_of": date.today().isoformat(),
        "status": "COMPLETE_828_CANONICAL_TERMINAL_SCORECARDS",
        "primary_outcome": "RESOLVED_FULL",
        "rows": terminal_rows,
    }
    write_json(TERMINAL_PATH, terminal_document)

    artifact_digest = hashlib.sha256()
    for row in artifact_rows:
        for artifact in row["artifacts"].values():
            artifact_digest.update(
                f"{artifact['path']}\0{artifact['sha256']}\n".encode("utf-8")
            )
    artifact_index = {
        "schema_version": 1,
        "as_of": date.today().isoformat(),
        "status": "COMPLETE_RAW_ARTIFACT_HASH_INDEX",
        "summary": {
            "cell_count": len(artifact_rows),
            "credited_baseline_cells": credited_count,
            "bounded_evaluator_cells": bounded_evaluator_count,
            "protocol_terminal_cells": protocol_terminal_count,
            "artifact_file_count": sum(
                len(row["artifacts"]) for row in artifact_rows
            ),
            "trajectory_hash_count": sum(
                "trajectory" in row["artifacts"] for row in artifact_rows
            ),
            "prediction_hash_count": sum(
                "predictions" in row["artifacts"] for row in artifact_rows
            ),
            "scorecard_hash_count": sum(
                "scorecard" in row["artifacts"] for row in artifact_rows
            ),
            "protocol_log_hash_count": sum(
                "terminal_log" in row["artifacts"] for row in artifact_rows
            ),
            "path_hash_root_sha256": artifact_digest.hexdigest(),
        },
        "inputs": {
            "plans": plan_records,
            "nonretry_manifest": file_record(NONRETRY_PATH),
            "zero_response_retry_manifest": file_record(RETRY_PATH),
            "baseline_analysis": file_record(BASELINE_PATH),
        },
        "cells": artifact_rows,
    }
    write_json(ARTIFACT_INDEX_PATH, artifact_index)

    write_csv(
        CELL_CSV_PATH,
        terminal_rows,
        [
            "configuration_id",
            "repetition",
            "instance_id",
            "stage",
            "batch_id",
            "run_id",
            "terminal_source",
            "outcome",
            "resolved_full",
            "evaluator_scorecard_present",
            "protocol_classification",
            "exit_status",
            "turns",
            "api_calls",
            "input_tokens",
            "output_tokens",
        ],
    )
    flat_configuration_summary = [
        {
            **{key: value for key, value in row.items() if key != "outcome_counts"},
            "outcome_counts_json": json.dumps(
                row["outcome_counts"], ensure_ascii=False, sort_keys=True
            ),
        }
        for row in configuration_summary
    ]
    write_csv(
        SUMMARY_CSV_PATH,
        flat_configuration_summary,
        [
            "configuration_id",
            "episode_cells",
            "resolved_full",
            "resolve_rate",
            "evaluator_scorecards",
            "protocol_terminals",
            "api_calls",
            "input_tokens",
            "output_tokens",
            "outcome_counts_json",
        ],
    )
    write_csv(
        PAIRWISE_CSV_PATH,
        pairwise,
        [
            "variant",
            "default_resolve_rate",
            "variant_resolve_rate",
            "resolve_rate_difference",
            "cluster_bootstrap_ci_low",
            "cluster_bootstrap_ci_high",
            "variant_wins",
            "default_wins",
            "both_resolved",
            "neither_resolved",
            "discordant_pairs",
            "p_value",
            "holm_adjusted_p",
            "holm_reject_0_05",
            "bootstrap_resamples",
            "bootstrap_seed",
        ],
    )
    write_csv(FAILURE_CSV_PATH, failure_summary, ["classification", "count"])

    total_usage = {
        key: sum(row[key] for row in terminal_rows)
        for key in ("api_calls", "input_tokens", "output_tokens")
    }
    baseline_usage = {
        "api_calls": int(
            baseline_payload["summary"]["resource_audited_api_calls"]
        ),
        "input_tokens": int(baseline_payload["summary"]["persisted_input_tokens"]),
        "output_tokens": int(
            baseline_payload["summary"]["persisted_output_tokens"]
        ),
    }
    bounded_usage = {
        key: total_usage[key]
        - (
            int(baseline_payload["summary"]["persisted_api_calls"])
            if key == "api_calls"
            else baseline_usage[key]
        )
        for key in total_usage
    }
    bounded_multiples = {
        key: bounded_usage[key] / baseline_usage[key] for key in bounded_usage
    }
    conservative_multiple = max(bounded_multiples.values())
    cost_failure_ledger = {
        "schema_version": 1,
        "as_of": date.today().isoformat(),
        "status": "COMPLETE_COST_AND_FAILURE_LEDGER_WITH_PRICE_UNVERIFIED",
        "scope": "808 new bounded modern episode cells",
        "usage": {
            "persisted_or_log_recovered": bounded_usage,
            "baseline_C0_resource_denominators": baseline_usage,
            "relative_usage_multiples_C0": bounded_multiples,
            "conservative_usage_multiple_C0": conservative_multiple,
            "trajectory_only_checkpoint": {
                "trajectory_count": len(ledger["observations"]),
                "totals": ledger["totals"],
                "conservative_usage_multiple_C0": ledger[
                    "conservative_usage_multiple_C0"
                ],
            },
        },
        "failure_summary_all_828_cells": failure_summary,
        "retry_accounting": {
            "zero_model_response_retry_authorizations": len(
                retry_payload["entries"]
            ),
            "nonretry_manifest_entries": len(nonretry_payload["entries"]),
            "unique_protocol_terminal_cells": protocol_terminal_count,
            "entries_overlapping_evaluator_scorecards": len(
                nonretry_payload["entries"]
            )
            - protocol_terminal_count,
        },
        "budget": {
            "normal_ceiling_multiple_C0": 50.0,
            "absolute_hard_stop_multiple_C0": 80.0,
            "within_normal_ceiling": conservative_multiple < 50.0,
            "within_absolute_hard_stop": conservative_multiple < 80.0,
        },
        "pricing": {
            "dollar_price_verified": False,
            "unknown_price_reported_as_zero": False,
            "failure_request_billing_verified": False,
        },
    }
    write_json(COST_FAILURE_PATH, cost_failure_ledger)

    analysis = {
        "schema_version": 1,
        "as_of": date.today().isoformat(),
        "status": "COMPLETE_BOUNDED_MODERN_REPRODUCTION_ANALYSIS",
        "completion_marker": "BOUNDED_MODERN_REPRODUCTION_COMPLETE",
        "claim_boundary": config["claim_boundary"],
        "design": {
            "model": config["experiment"]["model"],
            "dataset": config["experiment"]["dataset"],
            "dataset_revision": config["experiment"]["dataset_revision"],
            "configurations": 9,
            "instances": 23,
            "repetitions": 4,
            "episode_cells": 828,
            "primary_outcome": "RESOLVED_FULL",
        },
        "terminal_accounting": {
            "episode_cells": len(terminal_rows),
            "credited_baseline_cells": credited_count,
            "bounded_evaluator_cells": bounded_evaluator_count,
            "protocol_terminal_cells": protocol_terminal_count,
            "evaluator_scorecard_cells_total": credited_count
            + bounded_evaluator_count,
            "nonretry_manifest_entries": len(nonretry_payload["entries"]),
            "nonretry_entries_overlapping_evaluator_scorecards": len(
                nonretry_payload["entries"]
            )
            - protocol_terminal_count,
            "zero_response_retry_authorizations": len(retry_payload["entries"]),
        },
        "configuration_summary": configuration_summary,
        "pairwise_comparisons": pairwise,
        "failure_summary": failure_summary,
        "usage": {
            "all_828_persisted_or_log_recovered": total_usage,
            "new_808_persisted_or_log_recovered": bounded_usage,
            "baseline_C0_resource_denominators": baseline_usage,
            "new_relative_usage_multiples_C0": bounded_multiples,
            "new_conservative_usage_multiple_C0": conservative_multiple,
            "trajectory_only_budget_ledger": {
                "trajectory_count": len(ledger["observations"]),
                "totals": ledger["totals"],
                "conservative_usage_multiple_C0": ledger[
                    "conservative_usage_multiple_C0"
                ],
                "status": ledger["status"],
            },
            "dollar_pricing_status": "UNVERIFIED_NOT_REPORTED_AS_ZERO",
        },
        "secondary_numeric_summaries": {
            "api_calls": numeric_summary(
                [int(row["api_calls"]) for row in terminal_rows]
            ),
            "input_tokens": numeric_summary(
                [int(row["input_tokens"]) for row in terminal_rows]
            ),
            "output_tokens": numeric_summary(
                [int(row["output_tokens"]) for row in terminal_rows]
            ),
            "turns_with_scorecard": numeric_summary(
                [
                    int(row["turns"])
                    for row in terminal_rows
                    if row["turns"] is not None
                ]
            ),
        },
        "inputs": {
            "completion_config": file_record(CONFIG_PATH),
            "plans": plan_records,
            "baseline_analysis": file_record(BASELINE_PATH),
            "nonretry_manifest": file_record(NONRETRY_PATH),
            "zero_response_retry_manifest": file_record(RETRY_PATH),
            "budget_ledger": file_record(LEDGER_PATH),
        },
        "outputs": {
            "terminal_scorecards": file_record(TERMINAL_PATH),
            "artifact_index": file_record(ARTIFACT_INDEX_PATH),
            "cell_csv": file_record(CELL_CSV_PATH),
            "configuration_csv": file_record(SUMMARY_CSV_PATH),
            "pairwise_csv": file_record(PAIRWISE_CSV_PATH),
            "failure_csv": file_record(FAILURE_CSV_PATH),
            "cost_failure_ledger": file_record(COST_FAILURE_PATH),
        },
        "completion": {
            "all_828_cells_terminal": len(terminal_rows) == 828,
            "all_configurations_have_92_cells": all(
                row["episode_cells"] == 92 for row in configuration_summary
            ),
            "eight_primary_comparisons_complete": len(pairwise) == 8,
            "mcnemar_complete": all("p_value" in row for row in pairwise),
            "holm_complete": all("holm_adjusted_p" in row for row in pairwise),
            "cluster_bootstrap_complete": all(
                row["bootstrap_resamples"] == 10_000 for row in pairwise
            ),
            "artifact_hash_index_complete": artifact_index["status"]
            == "COMPLETE_RAW_ARTIFACT_HASH_INDEX",
            "budget_below_absolute_hard_stop": conservative_multiple < 80.0,
            "bounded_modern_reproduction_complete": True,
            "exact_model_rerun_complete": False,
            "strict_full_paper_reproduction_complete": False,
        },
    }
    write_json(ANALYSIS_PATH, analysis)

    def percent(value: float) -> str:
        return f"{100 * value:.1f}%"

    summary_lines = []
    for row in configuration_summary:
        summary_lines.append(
            "| {configuration_id} | {resolved_full}/92 | {rate} | "
            "{evaluator_scorecards} | {protocol_terminals} |".format(
                configuration_id=row["configuration_id"],
                resolved_full=row["resolved_full"],
                rate=percent(row["resolve_rate"]),
                evaluator_scorecards=row["evaluator_scorecards"],
                protocol_terminals=row["protocol_terminals"],
            )
        )
    pairwise_lines = []
    for row in pairwise:
        pairwise_lines.append(
            "| {variant} | {difference:+.1%} | [{low:+.1%}, {high:+.1%}] | "
            "{wins}/{losses} | {p:.4g} | {holm:.4g} | {reject} |".format(
                variant=row["variant"],
                difference=row["resolve_rate_difference"],
                low=row["cluster_bootstrap_ci_low"],
                high=row["cluster_bootstrap_ci_high"],
                wins=row["variant_wins"],
                losses=row["default_wins"],
                p=row["p_value"],
                holm=row["holm_adjusted_p"],
                reject="是" if row["holm_reject_0_05"] else "否",
            )
        )
    failure_lines = [
        f"| {row['classification']} | {row['count']} |" for row in failure_summary
    ]

    report = f"""# SWE-agent 有界现代复现最终报告

## 研究范围与完成边界

本研究完成了冻结 SWE-agent 快照上的九配置、23 个 SWE-bench Lite dev 实例、四重复配对实验，共 828 个预注册单元。主要结局为 `RESOLVED_FULL`。本报告支持“公开工件与预算约束的现代模型 ACI 研究复现完成”，不支持“论文原模型严格复现完成”；论文使用的退役模型、未公开配置和私有运行工件仍构成 exact reproduction 的边界。

唯一完成标志为：

`BOUNDED_MODERN_REPRODUCTION_COMPLETE`

## 数据完整性

- 预注册实验单元：828/828；
- 既有默认 ACI 基线：20；
- 新增、带原始 evaluator scorecard 的单元：{bounded_evaluator_count}；
- 按冻结不可重试协议登记的终态：{protocol_terminal_count}；
- 总 canonical evaluator/协议终态：828；
- 原始轨迹：{artifact_index['summary']['trajectory_hash_count']} 份；
- 原始 predictions：{artifact_index['summary']['prediction_hash_count']} 份；
- 原始 evaluator scorecards：{artifact_index['summary']['scorecard_hash_count']} 份；
- 协议终态日志：{artifact_index['summary']['protocol_log_hash_count']} 份；
- 工件路径—哈希根：`{artifact_index['summary']['path_hash_root_sha256']}`。

117 条不可重试清单记录中，有 {len(nonretry_payload['entries']) - protocol_terminal_count} 条同时存在 evaluator scorecard；canonical 分析以 evaluator scorecard 为优先，只计一次。其余 {protocol_terminal_count} 条按预注册协议进入92单元配置分母并计为未解决，不因基础设施或格式失败而从分母中删除。

## 配置结果

| 配置 | RESOLVED_FULL | 解决率 | evaluator scorecards | 协议终态 |
|---|---:|---:|---:|---:|
{chr(10).join(summary_lines)}

## 预注册配对检验

每个变体与默认 ACI 按“实例 × repetition”形成92个二元配对。p 值为双侧 exact McNemar；八个主要比较使用 Holm family-wise 校正。效应区间使用按实例聚类的10,000次 bootstrap，四个 repetition 始终保留在同一 cluster 内，随机种子为42。

| 变体 | 解决率差 | 95% cluster-bootstrap CI | 变体胜/默认胜 | 原始 p | Holm p | 0.05显著 |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(pairwise_lines)}

完成判定与效应方向或统计显著性无关；没有因结果追加第五轮、模型、prompt、配置或 Lite test 样本。

## 失败与终态分解

| 分类 | 单元数 |
|---|---:|
{chr(10).join(failure_lines)}

`MODEL_RESPONSE_NO_PREDICTION_NO_RETRY` 等模型响应后失败未重试，以避免对已发生模型交互重采样。`ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY` 只在原始运行和唯一一次保留重试均未得到模型响应时登记。原始与恢复日志均保留在本地工件索引中。

## 资源与预算

新808单元可从 trajectory 或保留日志恢复的资源使用量为：

- API 调用：{bounded_usage['api_calls']:,}；
- input tokens：{bounded_usage['input_tokens']:,}；
- output tokens：{bounded_usage['output_tokens']:,}；
- 相对 `C0` 倍数：调用 {bounded_multiples['api_calls']:.4f}、输入 {bounded_multiples['input_tokens']:.4f}、输出 {bounded_multiples['output_tokens']:.4f}；
- 保守最大值：{conservative_multiple:.4f} × `C0`；
- trajectory-only 检查点：{ledger['conservative_usage_multiple_C0']:.4f} × `C0`。

保守使用量低于80 × `C0` 的绝对硬停线，也低于50 × `C0` 的常规预算线。中转端点的美元单价与失败请求计价未获得可核验账单，因此美元成本保持“未知”，未被写成0。

## 可复现工件

- `data/manifests/bounded_modern_terminal_scorecards.json`：828条 canonical 终态；
- `data/manifests/bounded_modern_artifact_index.json`：原始轨迹、prediction、scorecard、失败日志和配置哈希；
- `data/manifests/bounded_modern_final_analysis.json`：统计、预算与完成判定；
- `data/manifests/bounded_modern_cost_failure_ledger.json`：usage、预算、重试与失败台账；
- `data/derived/bounded_modern_cell_results.csv`：单元级结果；
- `data/derived/bounded_modern_configuration_summary.csv`：配置汇总；
- `data/derived/bounded_modern_pairwise_comparisons.csv`：McNemar、Holm和cluster bootstrap；
- `data/derived/bounded_modern_failure_summary.csv`：失败分解。

## 最终结论

公开论文工件保持54/54可审计终态，八个单因素 ACI 的静态与运行时验证保持8/8。现代模型实验的828个预注册单元已全部进入 canonical 终态，配对统计、失败分解、资源账本与工件哈希均已生成。因此预算约束的现代复现达到停止点。

论文原模型重跑与严格整篇论文复现仍为 false：

- `modern_replication_complete=true`；
- `exact_model_rerun_complete=false`；
- `strict_full_paper_reproduction_complete=false`。
"""
    REPORT_PATH.write_text(report, encoding="utf-8", newline="\n")
    analysis["outputs"]["report"] = file_record(REPORT_PATH)
    write_json(ANALYSIS_PATH, analysis)

    print(
        json.dumps(
            {
                "status": analysis["status"],
                "cells": len(terminal_rows),
                "credited": credited_count,
                "bounded_evaluator": bounded_evaluator_count,
                "protocol_terminal": protocol_terminal_count,
                "configurations": len(configuration_summary),
                "comparisons": len(pairwise),
                "conservative_C0": conservative_multiple,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
