#!/usr/bin/env python3
"""Validate every frozen gate for bounded modern reproduction completion."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "conf" / "bounded_modern_reproduction.yaml"
MATRIX_PATH = ROOT / "conf" / "full_paper_matrix.yaml"
STUDY_PATH = ROOT / "conf" / "study.yaml"
ANALYSIS_PATH = ROOT / "data" / "manifests" / "bounded_modern_final_analysis.json"
TERMINAL_PATH = (
    ROOT / "data" / "manifests" / "bounded_modern_terminal_scorecards.json"
)
ARTIFACT_PATH = (
    ROOT / "data" / "manifests" / "bounded_modern_artifact_index.json"
)
COVERAGE_PATH = ROOT / "data" / "manifests" / "full_reproduction_coverage.json"
STATIC_PATH = ROOT / "data" / "manifests" / "modern_aci_variant_validation.json"
RUNTIME_PATH = ROOT / "data" / "manifests" / "modern_aci_runtime_validation.json"
LEDGER_PATH = ROOT / "data" / "manifests" / "bounded_modern_budget_ledger.json"
COST_FAILURE_PATH = (
    ROOT / "data" / "manifests" / "bounded_modern_cost_failure_ledger.json"
)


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


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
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


def close(left: float, right: float, tolerance: float = 1e-12) -> bool:
    return abs(left - right) <= tolerance


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args()
    errors: list[str] = []

    required_paths = [
        CONFIG_PATH,
        MATRIX_PATH,
        STUDY_PATH,
        ANALYSIS_PATH,
        TERMINAL_PATH,
        ARTIFACT_PATH,
        COVERAGE_PATH,
        STATIC_PATH,
        RUNTIME_PATH,
        LEDGER_PATH,
        COST_FAILURE_PATH,
        ROOT / "docs" / "reports" / "bounded_modern_reproduction_report.md",
        ROOT / "docs" / "reports" / "reproduction_report.md",
        ROOT / "data" / "derived" / "bounded_modern_cell_results.csv",
        ROOT / "data" / "derived" / "bounded_modern_configuration_summary.csv",
        ROOT / "data" / "derived" / "bounded_modern_pairwise_comparisons.csv",
        ROOT / "data" / "derived" / "bounded_modern_failure_summary.csv",
    ]
    for path in required_paths:
        if not path.is_file():
            errors.append(f"required file is missing: {path.relative_to(ROOT)}")
    if errors:
        print(json.dumps({"valid": False, "errors": errors}, indent=2))
        return 1

    config = load_yaml(CONFIG_PATH)
    matrix = load_yaml(MATRIX_PATH)
    study = load_yaml(STUDY_PATH)
    analysis = load_json(ANALYSIS_PATH)
    terminal = load_json(TERMINAL_PATH)
    artifact = load_json(ARTIFACT_PATH)
    coverage = load_json(COVERAGE_PATH)
    static = load_json(STATIC_PATH)
    runtime = load_json(RUNTIME_PATH)
    ledger = load_json(LEDGER_PATH)
    cost_failure = load_json(COST_FAILURE_PATH)

    if config.get("status") != "COMPLETE_BOUNDED_MODERN_REPRODUCTION_PRICE_UNVERIFIED":
        errors.append("bounded completion config status is not final")
    completion = config.get("completion", {})
    if not (
        completion.get("marker") == "BOUNDED_MODERN_REPRODUCTION_COMPLETE"
        and completion.get("episode_cells_terminal") == 828
        and completion.get("new_episode_cells_terminal") == 808
        and completion.get("bounded_modern_reproduction_complete") is True
        and completion.get("exact_model_rerun_complete") is False
        and completion.get("strict_full_paper_reproduction_complete") is False
    ):
        errors.append("bounded completion config gates are inconsistent")
    if config.get("completion_contract", {}).get("completion_flag_final") is not True:
        errors.append("bounded final completion flag is not true")

    matrix_completion = matrix.get("completion_contract", {})
    study_completion = study.get("full_reproduction", {})
    for name, value in (
        ("matrix", matrix_completion),
        ("study", study_completion),
    ):
        if not (
            value.get("public_artifact_reproduction_complete") is True
            and value.get("modern_replication_complete") is True
            and value.get("exact_model_rerun_complete") is False
            and value.get("strict_full_paper_reproduction_complete") is False
        ):
            errors.append(f"{name} completion flags violate the evidence boundary")

    if analysis.get("status") != "COMPLETE_BOUNDED_MODERN_REPRODUCTION_ANALYSIS":
        errors.append("final analysis status is incomplete")
    analysis_completion = analysis.get("completion", {})
    required_true = [
        "all_828_cells_terminal",
        "all_configurations_have_92_cells",
        "eight_primary_comparisons_complete",
        "mcnemar_complete",
        "holm_complete",
        "cluster_bootstrap_complete",
        "artifact_hash_index_complete",
        "budget_below_absolute_hard_stop",
        "bounded_modern_reproduction_complete",
    ]
    for field in required_true:
        if analysis_completion.get(field) is not True:
            errors.append(f"final analysis completion field is not true: {field}")
    if not (
        analysis_completion.get("exact_model_rerun_complete") is False
        and analysis_completion.get("strict_full_paper_reproduction_complete")
        is False
    ):
        errors.append("final analysis overclaims exact or strict completion")

    rows = terminal.get("rows", [])
    if terminal.get("status") != "COMPLETE_828_CANONICAL_TERMINAL_SCORECARDS":
        errors.append("canonical terminal scorecard status is incomplete")
    if len(rows) != 828:
        errors.append(f"canonical terminal row count is {len(rows)}, expected 828")
    keys = [
        (row.get("configuration_id"), row.get("repetition"), row.get("instance_id"))
        for row in rows
    ]
    if len(keys) != len(set(keys)):
        errors.append("canonical terminal keys are not unique")
    configuration_counts = Counter(row.get("configuration_id") for row in rows)
    if len(configuration_counts) != 9 or set(configuration_counts.values()) != {92}:
        errors.append(f"configuration denominators are invalid: {configuration_counts}")
    repetition_counts = Counter(row.get("repetition") for row in rows)
    if repetition_counts != Counter({1: 207, 2: 207, 3: 207, 4: 207}):
        errors.append(f"repetition denominators are invalid: {repetition_counts}")
    if len({row.get("instance_id") for row in rows}) != 23:
        errors.append("canonical instance count is not 23")
    source_counts = Counter(row.get("terminal_source") for row in rows)
    expected_sources = Counter(
        {
            "CREDITED_EXISTING_BASELINE": 20,
            "EVALUATOR_SCORECARD": 697,
            "PROTOCOL_TERMINAL": 111,
        }
    )
    if source_counts != expected_sources:
        errors.append(f"terminal source accounting is invalid: {source_counts}")
    if sum(bool(row.get("resolved_full")) for row in rows) != 285:
        errors.append("resolved-full total is not 285")

    summary = analysis.get("configuration_summary", [])
    if len(summary) != 9:
        errors.append("configuration summary does not contain nine rows")
    summary_by_config = {row.get("configuration_id"): row for row in summary}
    for configuration_id, count in configuration_counts.items():
        observed = sum(
            bool(row.get("resolved_full"))
            for row in rows
            if row.get("configuration_id") == configuration_id
        )
        summary_row = summary_by_config.get(configuration_id, {})
        if not (
            summary_row.get("episode_cells") == count
            and summary_row.get("resolved_full") == observed
            and close(float(summary_row.get("resolve_rate", -1)), observed / count)
        ):
            errors.append(f"configuration summary is stale: {configuration_id}")

    by_key = {
        (row["configuration_id"], row["repetition"], row["instance_id"]): row
        for row in rows
    }
    instance_ids = sorted({row["instance_id"] for row in rows})
    comparisons = analysis.get("pairwise_comparisons", [])
    if len(comparisons) != 8:
        errors.append("pairwise comparison count is not eight")
    rng = random.Random(42)
    resamples = [
        [rng.randrange(len(instance_ids)) for _ in instance_ids]
        for _ in range(10_000)
    ]
    recalculated = []
    for comparison in comparisons:
        variant = comparison["variant"]
        wins = 0
        losses = 0
        clusters: dict[str, list[int]] = defaultdict(list)
        for repetition in range(1, 5):
            for instance_id in instance_ids:
                default_value = int(
                    by_key[("default_aci", repetition, instance_id)]["resolved_full"]
                )
                variant_value = int(
                    by_key[(variant, repetition, instance_id)]["resolved_full"]
                )
                difference = variant_value - default_value
                clusters[instance_id].append(difference)
                wins += difference == 1
                losses += difference == -1
        effect = sum(map(sum, clusters.values())) / 92
        bootstrap = [
            sum(sum(clusters[instance_ids[index]]) for index in sample) / 92
            for sample in resamples
        ]
        p_value = exact_mcnemar_p(wins, losses)
        recalculated.append(
            {
                "variant": variant,
                "p_value": p_value,
                "effect": effect,
                "low": percentile(bootstrap, 0.025),
                "high": percentile(bootstrap, 0.975),
                "row": comparison,
            }
        )
        if not (
            comparison.get("variant_wins") == wins
            and comparison.get("default_wins") == losses
            and close(comparison.get("resolve_rate_difference"), effect)
            and close(comparison.get("p_value"), p_value)
            and close(comparison.get("cluster_bootstrap_ci_low"), recalculated[-1]["low"])
            and close(
                comparison.get("cluster_bootstrap_ci_high"),
                recalculated[-1]["high"],
            )
            and comparison.get("bootstrap_resamples") == 10_000
            and comparison.get("bootstrap_seed") == 42
        ):
            errors.append(f"pairwise statistics are stale: {variant}")
    ordered = sorted(recalculated, key=lambda item: item["p_value"])
    running = 0.0
    for rank, item in enumerate(ordered, start=1):
        running = max(
            running,
            min(1.0, item["p_value"] * (len(ordered) - rank + 1)),
        )
        if not close(item["row"].get("holm_adjusted_p"), running):
            errors.append(f"Holm adjustment is stale: {item['variant']}")

    if artifact.get("status") != "COMPLETE_RAW_ARTIFACT_HASH_INDEX":
        errors.append("raw artifact hash index status is incomplete")
    artifact_cells = artifact.get("cells", [])
    if len(artifact_cells) != 828:
        errors.append("raw artifact index does not contain 828 cells")
    artifact_keys = {
        (
            row.get("configuration_id"),
            row.get("repetition"),
            row.get("instance_id"),
        )
        for row in artifact_cells
    }
    if artifact_keys != set(keys):
        errors.append("artifact index cell keys differ from canonical scorecards")
    digest = hashlib.sha256()
    hash_checks = 0
    for row in artifact_cells:
        configuration_record = row.get("configuration", {})
        configuration_path = ROOT / str(configuration_record.get("path", ""))
        if (
            not configuration_path.is_file()
            or sha256_file(configuration_path) != configuration_record.get("sha256")
        ):
            errors.append(
                f"configuration artifact hash mismatch: {configuration_path}"
            )
        for record in row.get("artifacts", {}).values():
            path = ROOT / str(record.get("path", ""))
            if not path.is_file():
                errors.append(f"indexed raw artifact is missing: {path}")
                continue
            actual = sha256_file(path)
            if actual != record.get("sha256") or path.stat().st_size != record.get(
                "bytes"
            ):
                errors.append(f"indexed raw artifact hash mismatch: {path}")
            digest.update(f"{record['path']}\0{actual}\n".encode("utf-8"))
            hash_checks += 1
    artifact_summary = artifact.get("summary", {})
    if not (
        artifact_summary.get("cell_count") == 828
        and artifact_summary.get("trajectory_hash_count") == 717
        and artifact_summary.get("prediction_hash_count") == 717
        and artifact_summary.get("scorecard_hash_count") == 717
        and artifact_summary.get("protocol_log_hash_count") == 111
        and artifact_summary.get("artifact_file_count") == hash_checks
        and artifact_summary.get("path_hash_root_sha256") == digest.hexdigest()
    ):
        errors.append("raw artifact index summary or root hash is invalid")

    for name, record in analysis.get("outputs", {}).items():
        path = ROOT / str(record.get("path", ""))
        if (
            not path.is_file()
            or path.stat().st_size != record.get("bytes")
            or sha256_file(path) != record.get("sha256")
        ):
            errors.append(f"analysis output hash is stale: {name}")

    coverage_summary = coverage.get("summary", {})
    if not (
        coverage.get("status") == "COMPLETE_PUBLIC_ARTIFACT_REPRODUCTION"
        and coverage_summary.get("paper_output_count") == 54
        and coverage_summary.get("public_terminal_output_count") == 54
        and coverage.get("completion", {}).get("modern_replication_complete") is True
    ):
        errors.append("public artifact 54/54 audit or completion flags are stale")
    if not (
        static.get("summary", {}).get("single_factor_valid_count") == 8
        and runtime.get("summary", {}).get("parsed_variant_count") == 8
        and runtime.get("summary", {}).get("passed_behavior_test_count") == 4
    ):
        errors.append("ACI static/runtime validation gates failed")
    if not (
        ledger.get("stage") == "R4"
        and ledger.get("status") == "WITHIN_RELATIVE_BUDGET"
        and ledger.get("conservative_usage_multiple_C0", 999) < 80
        and analysis.get("usage", {}).get("new_conservative_usage_multiple_C0", 999)
        < 80
    ):
        errors.append("budget ledger exceeds the hard stop or is incomplete")
    if not (
        cost_failure.get("status")
        == "COMPLETE_COST_AND_FAILURE_LEDGER_WITH_PRICE_UNVERIFIED"
        and cost_failure.get("budget", {}).get("within_normal_ceiling") is True
        and cost_failure.get("budget", {}).get("within_absolute_hard_stop") is True
        and cost_failure.get("pricing", {}).get("dollar_price_verified") is False
        and cost_failure.get("pricing", {}).get("unknown_price_reported_as_zero")
        is False
    ):
        errors.append("cost and failure ledger is incomplete or over budget")

    plan_statuses = []
    for repetition in range(1, 5):
        plan = load_json(
            ROOT
            / "data"
            / "manifests"
            / f"bounded_modern_r{repetition}_plan.json"
        )
        plan_statuses.append(plan.get("status"))
        plan_completion = plan.get("completion", {})
        if not (
            plan_completion.get(f"r{repetition}_complete") is True
            and plan_completion.get("bounded_modern_reproduction_complete") is True
        ):
            errors.append(f"R{repetition} completion flags are not final")
    if plan_statuses != ["COMPLETE_R1", "COMPLETE_R2", "COMPLETE_R3", "COMPLETE_R4"]:
        errors.append(f"stage plan statuses are invalid: {plan_statuses}")

    tracked_status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if tracked_status and not args.allow_dirty:
        errors.append("tracked Git worktree is not clean")

    report = {
        "valid": not errors,
        "marker": "BOUNDED_MODERN_REPRODUCTION_COMPLETE",
        "cells": len(rows),
        "resolved_full": sum(bool(row.get("resolved_full")) for row in rows),
        "configurations": len(configuration_counts),
        "comparisons": len(comparisons),
        "raw_artifact_hash_checks": hash_checks,
        "conservative_C0": analysis.get("usage", {}).get(
            "new_conservative_usage_multiple_C0"
        ),
        "tracked_worktree_clean": tracked_status == "",
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
