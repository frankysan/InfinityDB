"""Independent verification of append-only historical source extensions."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from zipfile import ZipFile

import pytest
from test_army_history_source import fixture, write_archive
from test_export_symbol_source_plan import _inputs

from infinity_db.army_history_source import read_history
from tools.research.prepare_army_history_intake import digest, verify_extension


@pytest.fixture
def extension(tmp_path):
    index, members, _ = fixture()
    base = tmp_path / "base.zip"
    before = read_history(base, write_archive(base, index, members))
    archive, manifest, _ = _inputs(tmp_path)
    sha = digest(archive.read_bytes())
    manifest_bytes = manifest.read_bytes()
    manifest_sha = digest(manifest_bytes)
    acquired = json.loads(manifest_bytes)["snapshot"]["acquiredAt"]
    index = copy.deepcopy(index)
    members = dict(members)
    index["sourceScope"]["directSnapshots"].append({
        "archiveName": archive.name, "archiveSha256": sha, "manifestSha256": manifest_sha,
        "acquiredAt": acquired, "edition": "n5", "language": "en",
    })
    evidence = f"evidence/direct-{sha}.json"
    index["evidence"][evidence] = manifest_sha
    members[evidence] = manifest_bytes
    with ZipFile(archive) as snapshot:
        metadata_sha = digest(snapshot.read("metadata.json"))
        for name in snapshot.namelist():
            raw = snapshot.read(name)
            obj = digest(raw)
            members[f"objects/sha256/{obj}.json"] = raw
            index["objects"][obj] = len(raw)
            row = {
                "sourceType": "direct-api", "sourceArchiveSha256": sha,
                "edition": "n5", "member": name, "sha256": obj,
                "sizeBytes": len(raw), "acquiredAt": acquired,
            }
            if name == "metadata.json":
                row.update(kind="metadata", factionId=None)
            else:
                row.update(
                    kind="faction", factionId=101, identityStatus="direct-endpoint",
                    sourceRevision="7.26246.158", encodedRevisionDate="2026-09-03",
                    metadataSha256=metadata_sha,
                )
            index["observations"].append(row)
    index["summary"].update({
        "sourceObservations": 11, "observationsBySource": {
            "backup-zip": 3, "backup-git": 4, "direct-api": 4,
        },
        "uniqueObjects": 6, "uniqueObjectBytes": sum(index["objects"].values()),
        "referencedObjectBytes": sum(r["sizeBytes"] for r in index["observations"]),
        "uniqueFactionObjects": 4, "uniqueMetadataObjects": 2,
    })
    output = tmp_path / "extended.zip"
    after = read_history(output, write_archive(output, index, members))
    return before, after, archive, manifest


def test_append_and_repeated_source(extension):
    before, after, archive, manifest = extension
    result = verify_extension(before, after, archive, manifest)
    assert result == {
        "status": "extended", "newObservations": 2, "newObjects": 2,
        "newAmbiguousGroups": [], "expandedAmbiguousGroups": [],
    }
    assert verify_extension(after, after, archive, manifest)["status"] == "no-change"
    with pytest.raises(ValueError, match="Repeated snapshot"):
        verify_extension(after, before, archive, manifest)


@pytest.mark.parametrize("change", ["prior-row", "prior-evidence", "faction", "member", "scope"])
def test_extension_rejects_disconnected_evidence(extension, change):
    before, after, archive, manifest = extension
    index = copy.deepcopy(after.index)
    if change == "prior-row":
        index["observations"][0]["factionId"] = 999
    elif change == "prior-evidence":
        index["evidence"]["evidence/inventory.json"] = "0" * 64
    elif change == "faction":
        index["observations"][-1]["factionId"] = 999
    elif change == "member":
        index["observations"][-1]["member"] = "999-unknown.json"
    else:
        index["sourceScope"]["directSnapshots"][-1]["manifestSha256"] = "0" * 64
    with pytest.raises(ValueError, match="History extension"):
        verify_extension(before, replace(after, index=index), archive, manifest)
