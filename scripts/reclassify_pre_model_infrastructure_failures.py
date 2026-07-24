#!/usr/bin/env python3
"""Requeue retained attempts that failed before receiving any model response."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path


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


def immutable_run_log(log_dir: Path, run_id: str) -> Path | None:
    exact_name = re.compile(rf"^{re.escape(run_id)}_\d{{8}}T\d{{6}}Z\.log$")
    candidates = [
        path
        for path in log_dir.glob(f"{run_id}_*.log")
        if exact_name.fullmatch(path.name)
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime_ns)


def classify_pre_model_failure(text: str) -> str | None:
    clone_tls_markers = (
        "gnutls_handshake() failed",
        "GnuTLS recv error",
        "unexpected disconnect while reading sideband packet",
        "fatal: early EOF",
    )
    if "Failed to clone repository" in text and any(
        marker in text for marker in clone_tls_markers
    ):
        return "GIT_TLS_CLONE_FAILURE_BEFORE_MODEL"

    dependency_markers = (
        "Failed to install build-essential",
        "Failed to install pip packages",
        "Install command failed to execute successfully",
        "Timeout reached while reading from subprocess",
        "Read timed out.",
    )
    if any(marker in text for marker in dependency_markers) and any(
        marker in text.lower() for marker in ("apt", "pip", "conda")
    ):
        return "DEPENDENCY_SETUP_NETWORK_FAILURE_BEFORE_MODEL"

    if "Error code: 502" in text and "Upstream access forbidden" in text:
        return "MODEL_RELAY_502_BEFORE_RESPONSE"
    return None


def has_model_response(log_dir: Path, run_id: str) -> bool:
    for path in log_dir.glob(f"{run_id}*.log"):
        if path.name.endswith("_runtime_setup.log"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "total_api_calls=" in text:
            return True
    return False


def has_agent_artifact(trace_dir: Path, run_id: str) -> bool:
    root = trace_dir / run_id
    return (root / "all_preds.jsonl").is_file() or any(root.glob("*.traj"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--repair-audit", action="store_true")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    manifest_dir = repo_root / "data" / "manifests"
    log_dir = repo_root / "outputs" / "logs"
    trace_dir = repo_root / "outputs" / "traces"
    retry_path = manifest_dir / "zero_model_response_retries.json"
    nonretry_path = manifest_dir / "nonretry_after_model_response.json"
    audit_path = manifest_dir / "pre_model_infrastructure_failure_reclassification.json"
    archive_dir = log_dir / "pre_model_infrastructure_failure_archive"

    retries = read_json(retry_path)
    nonretries = read_json(nonretry_path)
    terminal_index = {
        (entry.get("batch_id"), entry.get("instance_id")): entry
        for entry in nonretries.get("entries", [])
    }

    candidates: list[dict] = []
    for entry in retries.get("entries", []):
        batch_id = entry.get("batch_id", "")
        instance_id = entry.get("instance_id")
        key = (batch_id, instance_id)
        terminal = terminal_index.get(key)
        if not batch_id.startswith("bounded_r4_"):
            continue
        if not terminal or terminal.get("classification") != "ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY":
            continue

        run_ids = [entry["original_run_id"], entry["retry_run_id"]]
        if any(has_model_response(log_dir, run_id) for run_id in run_ids):
            continue
        if any(has_agent_artifact(trace_dir, run_id) for run_id in run_ids):
            continue

        run_logs = [immutable_run_log(log_dir, run_id) for run_id in run_ids]
        if any(path is None for path in run_logs):
            continue
        causes = [
            classify_pre_model_failure(path.read_text(encoding="utf-8", errors="replace"))
            for path in run_logs
            if path is not None
        ]
        if len(causes) != 2 or any(cause is None for cause in causes):
            continue

        log_hashes = {
            path.name: sha256(path)
            for path in run_logs
            if path is not None
        }
        candidates.append(
            {
                "batch_id": batch_id,
                "instance_id": instance_id,
                "invalid_attempt_run_ids": run_ids,
                "root_causes": causes,
                "run_log_sha256": log_hashes,
                "reclassification": "PRE_MODEL_INFRASTRUCTURE_FAILURE_NOT_AN_EPISODE_ATTEMPT",
                "reason": (
                    "Both retained attempts ended before any model response because of "
                    "documented repository, dependency-network, or relay infrastructure failure."
                ),
            }
        )

    if args.repair_audit:
        if not audit_path.is_file():
            raise SystemExit("Cannot repair a missing audit manifest.")
        prior_audit = read_json(audit_path)
        repaired: list[dict] = []
        for prior in prior_audit.get("entries", []):
            run_ids = prior["invalid_attempt_run_ids"]
            run_logs = [immutable_run_log(log_dir, run_id) for run_id in run_ids]
            if any(path is None for path in run_logs):
                raise SystemExit(
                    f"Missing immutable run log for {prior['batch_id']} {prior['instance_id']}."
                )
            causes = [
                classify_pre_model_failure(
                    path.read_text(encoding="utf-8", errors="replace")
                )
                for path in run_logs
                if path is not None
            ]
            if len(causes) != 2 or any(cause is None for cause in causes):
                raise SystemExit(
                    f"Unclassified retained attempt for {prior['batch_id']} {prior['instance_id']}."
                )
            repaired.append(
                {
                    **prior,
                    "root_causes": causes,
                    "run_log_sha256": {
                        path.name: sha256(path)
                        for path in run_logs
                        if path is not None
                    },
                }
            )
        candidates = repaired

    cause_counts = Counter(
        cause
        for candidate in candidates
        for cause in candidate["root_causes"]
    )
    print(f"reclassifiable_cells={len(candidates)}")
    for cause, count in sorted(cause_counts.items()):
        print(f"{cause}={count}")
    if not args.apply:
        print("mode=dry-run")
        return 0

    keys = {
        (candidate["batch_id"], candidate["instance_id"])
        for candidate in candidates
    }
    archive_dir.mkdir(parents=True, exist_ok=True)
    for candidate in candidates:
        for log_name, expected_hash in candidate["run_log_sha256"].items():
            source = log_dir / log_name
            target = archive_dir / log_name
            if not target.is_file() or sha256(target) != expected_hash:
                shutil.copy2(source, target)

    if not args.repair_audit:
        retries["entries"] = [
            entry
            for entry in retries.get("entries", [])
            if (entry.get("batch_id"), entry.get("instance_id")) not in keys
        ]
        nonretries["entries"] = [
            entry
            for entry in nonretries.get("entries", [])
            if (entry.get("batch_id"), entry.get("instance_id")) not in keys
        ]
    audit = {
        "schema_version": 1,
        "as_of": date.today().isoformat(),
        "status": "REQUEUED_AFTER_PRE_MODEL_INFRASTRUCTURE_REPAIR",
        "cell_count": len(candidates),
        "attempt_cause_counts": dict(sorted(cause_counts.items())),
        "archive_directory": "outputs/logs/pre_model_infrastructure_failure_archive",
        "entries": candidates,
    }
    if not args.repair_audit:
        write_json_atomic(retry_path, retries)
        write_json_atomic(nonretry_path, nonretries)
    write_json_atomic(audit_path, audit)
    print("mode=audit-repaired" if args.repair_audit else "mode=applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
