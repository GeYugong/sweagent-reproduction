#!/usr/bin/env python3
"""Requeue attempts that never reached the agent because runtime setup failed."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path


SETUP_FAILURE_MARKERS = (
    "Failed to build `sweagent @",
    "Failed to fetch: `https://pypi.org/simple/setuptools/`",
    "operation timed out",
)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_atomic(path: Path, payload: dict) -> None:
    fd, temporary = tempfile.mkstemp(prefix=f".{path.stem}-", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def setup_failed(path: Path) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return all(marker in text for marker in SETUP_FAILURE_MARKERS)


def has_model_response(log_dir: Path, run_id: str) -> bool:
    for path in log_dir.glob(f"{run_id}*.log"):
        if path.name.endswith("_runtime_setup.log"):
            continue
        if "total_api_calls=" in path.read_text(encoding="utf-8", errors="replace"):
            return True
    return False


def has_agent_artifact(trace_dir: Path, run_id: str) -> bool:
    root = trace_dir / run_id
    return (root / "all_preds.jsonl").is_file() or any(root.glob("*.traj"))


def reconstruct_from_archive(repo_root: Path, archive_dir: Path) -> list[dict]:
    reconstructed: list[dict] = []
    for stage in ("r2", "r3", "r4"):
        plan_path = repo_root / "data" / "manifests" / f"bounded_modern_{stage}_plan.json"
        if not plan_path.is_file():
            continue
        for batch in read_json(plan_path).get("batches", []):
            manifest_path = repo_root / batch["instance_manifest"]["path"]
            for instance_id in read_json(manifest_path).get("instances", []):
                original = f"{batch['batch_id']}_{instance_id.replace('__', '_')}"
                retry = f"{original}_attempt_2"
                setup_logs = [
                    archive_dir / f"{original}_runtime_setup.log",
                    archive_dir / f"{retry}_runtime_setup.log",
                ]
                if not all(setup_failed(path) for path in setup_logs):
                    continue
                reconstructed.append(
                    {
                        "batch_id": batch["batch_id"],
                        "instance_id": instance_id,
                        "invalid_attempt_run_ids": [original, retry],
                        "setup_log_sha256": {path.name: sha256(path) for path in setup_logs},
                        "reclassification": "RUNTIME_SETUP_FAILURE_BEFORE_AGENT_NOT_AN_EPISODE_ATTEMPT",
                        "reason": "Both retained attempts failed while resolving setuptools for the editable runtime installation; the agent process and model client never started.",
                    }
                )
    return reconstructed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    manifest_dir = repo_root / "data" / "manifests"
    log_dir = repo_root / "outputs" / "logs"
    trace_dir = repo_root / "outputs" / "traces"
    retry_path = manifest_dir / "zero_model_response_retries.json"
    nonretry_path = manifest_dir / "nonretry_after_model_response.json"
    audit_path = manifest_dir / "runtime_setup_failure_reclassification.json"
    archive_dir = log_dir / "runtime_setup_failure_archive"

    retries = read_json(retry_path)
    nonretries = read_json(nonretry_path)
    nonretry_index = {
        (entry.get("batch_id"), entry.get("instance_id")): entry
        for entry in nonretries.get("entries", [])
    }
    candidates: list[dict] = []
    for entry in retries.get("entries", []):
        original = entry["original_run_id"]
        retry = entry["retry_run_id"]
        key = (entry.get("batch_id"), entry.get("instance_id"))
        terminal = nonretry_index.get(key)
        if not terminal or terminal.get("classification") != "ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY":
            continue
        setup_logs = [
            log_dir / f"{original}_runtime_setup.log",
            log_dir / f"{retry}_runtime_setup.log",
        ]
        if not all(setup_failed(path) for path in setup_logs):
            continue
        if any(has_model_response(log_dir, run_id) for run_id in (original, retry)):
            continue
        if any(has_agent_artifact(trace_dir, run_id) for run_id in (original, retry)):
            continue
        candidates.append(
            {
                "batch_id": entry["batch_id"],
                "instance_id": entry["instance_id"],
                "invalid_attempt_run_ids": [original, retry],
                "setup_log_sha256": {path.name: sha256(path) for path in setup_logs},
                "reclassification": "RUNTIME_SETUP_FAILURE_BEFORE_AGENT_NOT_AN_EPISODE_ATTEMPT",
                "reason": "Both retained attempts failed while resolving setuptools for the editable runtime installation; the agent process and model client never started.",
            }
        )

    if not candidates and archive_dir.is_dir():
        candidates = reconstruct_from_archive(repo_root, archive_dir)

    counts = Counter(item["batch_id"].split("_")[1].upper() for item in candidates)
    print(f"reclassifiable_cells={len(candidates)}")
    for stage, count in sorted(counts.items()):
        print(f"{stage}={count}")
    if not args.apply:
        print("mode=dry-run")
        return 0

    keys = {(item["batch_id"], item["instance_id"]) for item in candidates}
    archive_dir.mkdir(parents=True, exist_ok=True)
    for item in candidates:
        for run_id in item["invalid_attempt_run_ids"]:
            source = log_dir / f"{run_id}_runtime_setup.log"
            target = archive_dir / source.name
            if not target.is_file() or target.stat().st_size != source.stat().st_size:
                shutil.copy2(source, target)

    retries["entries"] = [
        entry for entry in retries.get("entries", [])
        if (entry.get("batch_id"), entry.get("instance_id")) not in keys
    ]
    nonretries["entries"] = [
        entry for entry in nonretries.get("entries", [])
        if (entry.get("batch_id"), entry.get("instance_id")) not in keys
    ]
    audit = {
        "schema_version": 1,
        "as_of": date.today().isoformat(),
        "status": "REQUEUED_AFTER_SYSTEMIC_RUNTIME_SETUP_REPAIR",
        "cell_count": len(candidates),
        "stage_counts": dict(sorted(counts.items())),
        "archive_directory": "outputs/logs/runtime_setup_failure_archive",
        "entries": candidates,
    }
    write_json_atomic(retry_path, retries)
    write_json_atomic(nonretry_path, nonretries)
    write_json_atomic(audit_path, audit)
    print("mode=applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
