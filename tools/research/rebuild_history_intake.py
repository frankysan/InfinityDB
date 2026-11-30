"""Regenerate a private N5 research corpus from a verified history intake."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from infinity_db.army_history_catalogs import compare_definitions
from infinity_db.army_history_characterization import characterize
from infinity_db.army_history_consolidation import consolidate, identity_inventory
from infinity_db.army_history_loadouts import reconcile
from infinity_db.army_history_membership import membership
from infinity_db.army_history_pilot import pilot
from infinity_db.army_history_source import HistoricalArmySource, read_history, verify_receipt
from infinity_db.unit_history_storage import (
    history_input_identity,
    history_inputs,
    project_unit_history,
)
from tools.data.prepare_update_sources import ROOT, _load, _pin, _verify_pin
from tools.research import build_army_history_database as builder
from tools.research.prepare_army_history_intake import verify_extension
from tools.research.review_army_history_identities import review_identities
from tools.symbols.export_symbol_source_plan import write_source_plan


def identity_signature(row: dict) -> dict:
    """Compare dispositions and distinct identity scopes, not observation counts."""
    return {
        "status": row["status"], "disposition": row.get("disposition"),
        "reasons": row.get("reasons", []),
        "scopes": sorted({
            builder.encode({
                "slug": slug["slug"], "factionId": entry["factionId"],
                "canonical": entry.get("canonical"), "idArmy": entry.get("idArmy"),
                "factions": entry.get("factions"),
            })
            for slug in row.get("slugEvidence", [])
            for entry in slug["occurrences"]
        }),
    }


def identity_delta(previous: list[dict], current: list[dict]) -> dict:
    old = {row["unitId"]: row for row in previous}
    new = {row["unitId"]: row for row in current}
    if old.keys() - new.keys():
        raise ValueError("History rebuild lost previous Unit identities")
    retained = []
    findings = []
    for unit, row in sorted(new.items()):
        before = old.get(unit)
        status = row["status"]
        if before is not None and before["status"].startswith("reviewed"):
            if identity_signature(before) == identity_signature(row):
                retained.append(unit)
                continue
            kind = "reviewed-identity-changed"
        elif status == "review" and (
            before is None or identity_signature(before) != identity_signature(row)
        ):
            kind = "new-or-changed-ambiguity"
        elif before is not None and before["status"] == "review" and status != "review":
            kind = "previous-ambiguity-resolved"
        else:
            continue
        findings.append({
            "unitId": unit, "kind": kind, "before": identity_signature(before) if before else None,
            "after": identity_signature(row),
        })
    return {"retainedReviewedUnitIds": retained, "findings": findings,
            "newUnitIds": sorted(new.keys() - old.keys())}


def generate_reports(source: HistoricalArmySource, directory: Path) -> dict:
    """Generate full reports with exact dependency hashes in the existing formats."""
    selection = {}

    def save(key: str, body: dict) -> str:
        name, version, _ = builder.REPORTS[key]
        path = directory / "reports" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(body, handle, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            handle.write("\n")
        sha = _pin(path)["sha256"]
        selection[key] = (name, version, sha)
        print(f"Generated {key}", flush=True)
        return sha

    save("characterization", characterize(source))
    inventory = identity_inventory(source)
    wanted = {row["unitId"] for row in inventory["candidates"] if row["reasons"]}
    save("identityReview", review_identities(source, wanted))
    comparison = pilot(source)
    pilot_sha = save("pilot", comparison)
    consolidated = consolidate(source, comparison, inventory)
    save("consolidation", {**consolidated, "pilotSha256": pilot_sha})
    members = {**membership(source, comparison, inventory), "pilotSha256": pilot_sha}
    membership_sha = save("membership", members)
    save("loadouts", {**reconcile(source, members), "membershipSha256": membership_sha})
    save("catalogs", {**compare_definitions(source, comparison), "pilotSha256": pilot_sha})
    return selection


def prepare_rebuild(root: Path, run_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", run_id):
        raise ValueError("Expected an explicit history intake run ID")
    run = root / "local/work/history-intake" / run_id
    intake_path = run / "intake.json"
    intake = _load(intake_path)
    intake_pin = _pin(intake_path)
    base_root = root / "local/data/history"
    base_identity = history_input_identity(base_root)
    base_archive, base_db = history_inputs(base_root)
    if intake["baseArchive"] != _pin(base_archive):
        raise ValueError("Intake base differs from the accepted history corpus")
    before = read_history(_verify_pin(intake["baseArchive"]), base_identity["archiveSha256"])
    verify_receipt(before, _verify_pin(intake["baseReceipt"]), intake["baseReceipt"]["sha256"])
    source = read_history(_verify_pin(intake["archive"]), intake["archive"]["sha256"])
    verify_receipt(source, _verify_pin(intake["receipt"]), intake["receipt"]["sha256"])
    delta = verify_extension(
        before, source, _verify_pin(intake["army"]), _verify_pin(intake["armyManifest"]),
    )
    if any(intake[key] != value for key, value in delta.items()):
        raise ValueError("Intake findings differ from independent verification")
    output = run / "rebuild.json"
    base_pin = _pin(base_db)
    if output.exists():
        result = _load(output)
        if result["intake"] != intake_pin or result["baseDatabase"] != base_pin:
            raise ValueError("Existing history rebuild has different inputs")
        for pin in [result["database"], *result["reports"].values()]:
            _verify_pin(pin)
        print("Reusing verified history rebuild", flush=True)
        return output

    if delta["status"] == "no-change":
        result = {"status": "no-change", "database": base_pin, "reports": {}, "identityDelta": {}}
    else:
        directory = Path(tempfile.mkdtemp(prefix="semantic-", dir=run))
        selection = generate_reports(source, directory)
        reports = builder.selected_reports(directory, source, selection=selection)
        with closing(sqlite3.connect(base_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            previous = [json.loads(body) for body, in db.execute("SELECT body FROM unit_identity")]
        identities = identity_delta(
            previous, reports["consolidation"]["identityInventory"]["candidates"],
        )
        database = directory / "generated/army_history_n5.db"
        counts = builder.write_database(
            database, source, reports, selection=selection,
            receipt_sha256=intake["receipt"]["sha256"],
        )
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            meta = {
                key: json.loads(body) for key, body in db.execute("SELECT key,body FROM metadata")
            }
            if (meta["archiveSha256"] != source.sha256
                    or meta["receiptSha256"] != intake["receipt"]["sha256"]
                    or not any(row["edition"] == "n5"
                               and row["archiveSha256"] == intake["army"]["sha256"]
                               for row in meta["sourceScope"]["directSnapshots"])):
                raise ValueError("Regenerated history database does not bind the selected endpoint")
        result = {
            "status": "review-required", "database": _pin(database),
            "reports": {
                key: _pin(directory / "reports" / name)
                for key, (name, _, _) in selection.items()
            },
            "identityDelta": identities, "counts": counts,
        }
    for key in ("baseArchive", "baseReceipt", "army", "armyManifest", "archive", "receipt"):
        _verify_pin(intake[key])
    _verify_pin(intake_pin)
    _verify_pin(base_pin)
    return write_source_plan(output, {
        "formatVersion": 1, "intake": intake_pin, "baseDatabase": base_pin,
        "archive": intake["archive"], "receipt": intake["receipt"],
        "army": intake["army"], **result,
    })


def verify_current_projection(root: Path, rebuild: Path) -> dict:
    """Exercise the runtime projection with a candidate, without publishing it."""
    result = _load(rebuild)
    archive = _verify_pin(result["archive"])
    history = _verify_pin(result["database"])
    army = root / "data/generated/army.db"
    projection = project_unit_history(
        army, archive, history,
        {"archiveSha256": result["archive"]["sha256"],
         "databaseSha256": result["database"]["sha256"]},
        rules_directory=root / "data/curated/rules",
    )
    with closing(sqlite3.connect(army.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        previous = {str(unit): json.loads(body) for unit, body in db.execute(
            "SELECT unit_id,body FROM unit_history_payloads"
        )}
    incoming = projection["units"]
    return {
        "previousUnits": len(previous), "projectedUnits": len(incoming),
        "addedUnits": sorted(set(incoming) - set(previous), key=int),
        "removedUnits": sorted(set(previous) - set(incoming), key=int),
        "changedUnits": sorted(
            (unit for unit in previous.keys() & incoming.keys()
             if previous[unit] != incoming[unit]),
            key=int,
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--verify-current-projection", action="store_true")
    args = parser.parse_args(argv)
    try:
        path = prepare_rebuild(ROOT, args.run)
        if args.verify_current_projection:
            print(json.dumps(verify_current_projection(ROOT, path), indent=2), flush=True)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        parser.exit(1, f"History rebuild failed: {exc}\n")
    print(f"Verified history rebuild: {path}", flush=True)
    print(path.read_text(encoding="utf-8"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
