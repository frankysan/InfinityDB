"""Extend a selected history corpus with one verified local Army snapshot."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from infinity_army_data.merge import decode_document, parse_source_name
from infinity_db.army_history_source import (
    HistoricalArmySource,
    digest,
    read_history,
    verify_receipt,
)
from infinity_db.army_snapshot_source import verify_pinned_army_build_source
from infinity_db.snapshot_provenance import load_snapshot_manifest
from infinity_db.unit_history_storage import history_inputs, history_selection
from tools.data.prepare_update_sources import (
    ROOT,
    _army_pair,
    _invoke,
    _load,
    _pin,
    _python,
    _verify_pin,
)
from tools.symbols.export_symbol_source_plan import write_source_plan


def verify_extension(
    before: HistoricalArmySource, after: HistoricalArmySource, army: Path, manifest: Path,
) -> dict:
    """Verify append-only provenance and exact incoming member identity independently."""
    old, new = before.index, after.index
    archive_sha = _pin(army)["sha256"]
    manifest_sha = _pin(manifest)["sha256"]
    already_present = any(
        row["archiveSha256"] == archive_sha for row in old["sourceScope"]["directSnapshots"]
    )
    if already_present:
        if before.sha256 != after.sha256:
            raise ValueError("Repeated snapshot must reuse the historical base")
        return {"status": "no-change", "newObservations": 0, "newObjects": 0,
                "newAmbiguousGroups": [], "expandedAmbiguousGroups": []}

    count = len(old["observations"])
    if (new["observations"][:count] != old["observations"]
            or any(new["objects"].get(k) != v for k, v in old["objects"].items())
            or any(new["evidence"].get(k) != v for k, v in old["evidence"].items())
            or new["coverage"] != old["coverage"]):
        raise ValueError("History extension changed retained observations or evidence")

    acquired = load_snapshot_manifest(manifest, archive=army)["snapshot"]["acquiredAt"]
    direct = {
        "archiveName": army.name, "archiveSha256": archive_sha,
        "manifestSha256": manifest_sha, "acquiredAt": acquired,
        "edition": "n5", "language": "en",
    }
    expected_scope = {
        **old["sourceScope"],
        "directSnapshots": [*old["sourceScope"]["directSnapshots"], direct],
    }
    if (new["sourceScope"] != expected_scope
            or new["evidence"] != {
                **old["evidence"], f"evidence/direct-{archive_sha}.json": manifest_sha,
            }):
        raise ValueError("History extension does not name the exact selected snapshot")

    added = new["observations"][count:]
    with ZipFile(army) as snapshot:
        names = snapshot.namelist()
        metadata_raw = snapshot.read("metadata.json")
        metadata_sha = digest(metadata_raw)
        factions = {f["id"] for f in json.loads(metadata_raw)["factions"]}
        observed = {row["member"]: row for row in added}
        if (len(observed) != len(added) or set(observed) != set(names)
                or len(names) != len(set(names))):
            raise ValueError("History extension member inventory differs from the Army ZIP")
        seen = set()
        for name, row in observed.items():
            raw = snapshot.read(name)
            if (row["sourceType"] != "direct-api" or row["edition"] != "n5"
                    or row["sourceArchiveSha256"] != archive_sha or row["acquiredAt"] != acquired
                    or row["sha256"] != digest(raw) or row["sizeBytes"] != len(raw)):
                raise ValueError("History extension member differs from the selected source")
            if name == "metadata.json":
                if row["kind"] != "metadata" or row["factionId"] is not None:
                    raise ValueError("History extension metadata identity differs")
            else:
                identity = parse_source_name(name)
                if (identity is None or identity[0] in seen or row["kind"] != "faction"
                        or row["factionId"] != identity[0] or row["metadataSha256"] != metadata_sha
                        or row["sourceRevision"] != decode_document(raw, name).get("version")):
                    raise ValueError("History extension faction identity differs")
                seen.add(identity[0])
        if seen != factions:
            raise ValueError("History extension faction coverage differs")
    prior = Counter(key[:3] for key in before.groups)
    current = Counter(key[:3] for key in after.groups)
    new_ambiguities = [list(key) for key, n in sorted(current.items())
                       if n > 1 and prior[key] <= 1]
    expanded = [list(key) for key, n in sorted(current.items())
                if n > prior[key] > 1]
    if _pin(army)["sha256"] != archive_sha or _pin(manifest)["sha256"] != manifest_sha:
        raise ValueError("Army source changed during history intake")
    return {
        "status": "extended", "newObservations": len(added),
        "newObjects": len(new["objects"]) - len(old["objects"]),
        "newAmbiguousGroups": new_ambiguities, "expandedAmbiguousGroups": expanded,
    }


def prepare_intake(
    root: Path, run: str, army: Path, manifest: Path, producer: Path, python: Path,
) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", run):
        raise ValueError("Expected an explicit history intake run ID")
    directory = root / "local/work/history-intake" / run
    producer_run = producer / "local/work/history" / run
    directory.mkdir(parents=True, exist_ok=True)
    verify_pinned_army_build_source(army, manifest)
    history_root = root / "local/data/history"
    accepted = history_selection(history_root)
    base_archive, _ = history_inputs(history_root, accepted)
    base_receipt = base_archive.with_suffix(".acceptance.json")
    before = read_history(base_archive, accepted["archiveSha256"])
    verify_receipt(before, base_receipt, accepted["receiptSha256"])
    selection = {
        "formatVersion": 1, "baseArchive": _pin(base_archive), "baseReceipt": _pin(base_receipt),
        "army": _pin(army), "armyManifest": _pin(manifest),
    }
    selection_path = directory / "selection.json"
    if not selection_path.exists() and producer_run.exists():
        raise ValueError("History producer run already exists without its selection")
    write_source_plan(selection_path, selection)
    completed = directory / "intake.json"
    if completed.exists():
        result = _load(completed)
        if any(result[key] != value for key, value in selection.items()):
            raise ValueError("History intake selection changed")
        after = read_history(_verify_pin(result["archive"]), result["archive"]["sha256"])
        verify_receipt(after, _verify_pin(result["receipt"]), result["receipt"]["sha256"])
        findings = verify_extension(before, after, army, manifest)
        if any(result[key] != value for key, value in findings.items()):
            raise ValueError("History intake findings changed")
        return completed
    producer_run.mkdir(parents=True, exist_ok=True)
    output = producer_run / "army-history-v1.zip"
    if not output.exists():
        _invoke(producer, python, "tools.history_archive", [
            "append", "--base", str(base_archive), "--base-sha256", accepted["archiveSha256"],
            "--direct", str(army), str(manifest), "--output", str(output),
        ])
    if output.exists():
        receipt = output.with_suffix(".acceptance.json")
        pin = _pin(output)["sha256"]
        if not receipt.exists():
            _invoke(producer, python, "tools.history_handoff", [
                str(output), "--sha256", pin, "--output", str(receipt),
            ])
        after = read_history(output, pin)
        verify_receipt(after, receipt, _pin(receipt)["sha256"])
    else:
        output, receipt, after = base_archive, base_receipt, before
    result = verify_extension(before, after, army, manifest)
    for key in ("baseArchive", "baseReceipt", "army", "armyManifest"):
        _verify_pin(selection[key])
    return write_source_plan(directory / "intake.json", {
        **selection, **result,
        "archive": _pin(output), "receipt": _pin(receipt),
        "summary": after.summary,
    })


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--snapshot", required=True, help="Exact imported Army ZIP stem")
    parser.add_argument("--army-root", type=Path)
    parser.add_argument("--army-python", type=Path)
    args = parser.parse_args(argv)
    try:
        producer = (args.army_root or ROOT.parent / "InfinityDB-army-acquisition").resolve()
        army, manifest = _army_pair(ROOT / "local/data", args.snapshot)
        receipt = prepare_intake(
            ROOT, args.run, army, manifest, producer, _python(producer, args.army_python),
        )
    except (
        OSError, ValueError, KeyError, TypeError, BadZipFile, subprocess.CalledProcessError,
    ) as exc:
        parser.exit(1, f"History intake failed: {exc}\n")
    print(f"Verified historical source intake: {receipt}")
    print(receipt.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
