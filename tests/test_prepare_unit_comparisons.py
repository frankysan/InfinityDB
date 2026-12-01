"""Focused checks for source-pinned Unit comparison preparation."""

from __future__ import annotations

import hashlib
import io
import json
import sqlite3
from contextlib import closing
from typing import Any
from zipfile import ZipFile

import pytest

from tools.data.prepare_unit_comparisons import build_index, index_text, profile_hints


def test_hints_preserve_profile_and_loadout_scope() -> None:
    group = {
        "category": 9,
        "profiles": [
            {"type": 1, "s": 2, "str": False, "skills": [{"id": 29, "extra": [43]}]},
            {"type": 5, "s": 3, "str": True},
        ],
        "options": [
            {"equip": [{"id": 10}]},
            {"disabled": True, "skills": [{"id": 30}]},
        ],
    }
    names = {
        "skills": {29: "Camouflage", 30: "Doctor"},
        "equip": {10: "Repeater"},
    }
    hints = [json.loads(hint) for hint in profile_hints(group, names)]
    assert ["profile", 1, "skills", 29, [43], "Camouflage"] in hints
    assert ["loadout", 9, "equip", 10, [], "Repeater"] in hints
    assert ["profile-shape", 5, 3, True] in hints
    assert not any(hint[-1] == "Doctor" for hint in hints)
    assert not any(hint[0] == "profile" and hint[1] == 5 for hint in hints)


def source_unit(unit_id: int, ava: int) -> dict[str, Any]:
    return {
        "id": unit_id, "slug": f"unit-{unit_id}",
        "profileGroups": [{
            "id": 1, "category": 2,
            "profiles": [{"id": 1, "type": 1, "s": 2, "str": False, "ava": ava}],
            "options": [{"id": 1, "points": 10, "orders": [{"type": "REGULAR"}]}],
        }],
    }


@pytest.mark.parametrize("mismatch", ["", "hash", "position", "identity"])
def test_source_mapping_and_variant_retention(mismatch: str) -> None:
    with closing(sqlite3.connect(":memory:")) as db, ZipFile(io.BytesIO(), "w") as archive:
        db.executescript("""
            CREATE TABLE logical_units(id, name, main_army_id);
            CREATE TABLE application_domain_slugs(domain, application_id, slug, status);
            CREATE TABLE logical_unit_sources(source_unit_id, logical_unit_id);
            CREATE TABLE army_lists(id, kind, source_file, source_sha256);
            CREATE TABLE army_units(army_id, unit_id, position, availability_kind);
            CREATE TABLE skills(id, name);
            CREATE TABLE equipment(id, name);
            INSERT INTO logical_units VALUES (101,'First',1), (102,'Second',1);
            INSERT INTO application_domain_slugs VALUES
                ('units',101,'first','resolved'), ('units',102,'second','resolved');
            INSERT INTO logical_unit_sources VALUES (11,101), (12,102);
        """)
        for army_id, kind, ava in ((1, "army", 2), (2, "army", 2),
                                   (3, "reinforcement", 3)):
            units = [source_unit(11, ava), source_unit(12, ava)]
            raw = json.dumps({"units": units}).encode()
            member = f"{army_id}-source.json"
            archive.writestr(member, raw)
            sha = hashlib.sha256(raw).hexdigest()
            if mismatch == "hash" and army_id == 1:
                sha = "0" * 64
            db.execute("INSERT INTO army_lists VALUES (?,?,?,?)", (army_id, kind, member, sha))
            for position, unit in enumerate(units, start=1):
                source_id = unit["id"]
                if army_id == 1 and position == 1:
                    if mismatch == "position":
                        position = 0
                    if mismatch == "identity":
                        source_id = 99
                db.execute(
                    "INSERT INTO army_units VALUES (?,?,?,?)",
                    (army_id, source_id, position, "standard" if army_id == 1 else "mercenary"),
                )
        report = {"items": [
            {"domain": "Unit", "href": f"/units/{slug}", "id": f"search:{slug}",
             "status": "pending", "reviewFingerprint": slug}
            for slug in ("first", "second")
        ]}
        if mismatch:
            with pytest.raises(ValueError, match="differs"):
                build_index(db, archive, report)
            return
        index = build_index(db, archive, report)
    assert index["counts"]["units"] == 2
    assert index["counts"]["sourceOccurrences"] == 6
    assert index["counts"]["distinctUnitVariants"] == 4
    first = index["units"][0]
    assert first["logicalId"] == 101
    assert sorted(len(variant["sources"]) for variant in first["variants"]) == [1, 2]
    ordinary = next(variant for variant in first["variants"] if len(variant["sources"]) == 2)
    assert [source["pointer"] for source in ordinary["sources"]] == ["/units/0"] * 2
    assert {source["availabilityKind"] for source in ordinary["sources"]} == {
        "standard", "mercenary",
    }
    assert {group["key"][0] for group in index["groups"]} == {"army", "reinforcement"}


@pytest.mark.parametrize("groups", [[], [{"key": ["army"], "logicalIds": [1, 2]}]])
def test_directory_lines_are_exact(groups: list[dict[str, Any]]) -> None:
    units = [{"logicalId": 1, "slug": "one"}, {"logicalId": 2, "slug": "two"}]
    output = index_text({"formatVersion": 1}, {"groups": groups, "units": units})
    report = json.loads(output)
    for logical_id, (slug, line) in report["unitDirectory"].items():
        row = json.loads(output.splitlines()[line - 1].removesuffix(","))
        assert row == {"logicalId": int(logical_id), "slug": slug}
