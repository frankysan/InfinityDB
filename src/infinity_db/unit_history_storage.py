"""Deterministic, snapshot-bound Unit history publication and lookup."""

from __future__ import annotations

import importlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from typing import Any

from .build_provenance import file_sha256
from .database.publication import PUBLISHED_CONTENT_SHA256_KEY, published_content_sha256
from .database.schema import DATABASE_COMPATIBILITY_KEY, METADATA_TABLE, Table
from .sqlite_determinism import normalize_sqlite_header, vacuum_deterministic_sqlite
from .unit_input_storage import ARMY_SCHEMA_VERSION as PREVIOUS_SCHEMA_VERSION
from .unit_input_storage import ARMY_V34_PUBLISHED_TABLES

ARMY_SCHEMA_VERSION = 35
ARMY_COMPATIBILITY_VERSION = 44
ARMY_V35_PUBLISHED_TABLES = {
    **ARMY_V34_PUBLISHED_TABLES,
    "unit_history_payloads": Table(("unit_id",), ("body",)),
}
# Accepted research inputs; refresh deliberately when the corpus is extended.
HISTORY_ARCHIVE_SHA256 = "08978b9bbf3fffa3184f6153fa4dd05a1931482742f08ee5de7a6df4f4a3c5c5"
HISTORY_DATABASE_SHA256 = "631eee9a821132f5f16dd4989a8631908f5e1d2cad6eacd4dca49b9ba2b42795"


HISTORY_RECEIPT_SHA256 = "da15fe82f910228ebd43b12eb74c47a365346fb9c4070b9768e0ed1cb59089d3"
HISTORY_SELECTION = "data/manifests/army-history.json"


def history_selection(root: Path) -> dict[str, str]:
    """Read the accepted selection for the canonical local/data/history directory."""
    manifest = root.absolute().parents[2] / HISTORY_SELECTION
    if not manifest.exists():
        return {
            "archiveSha256": HISTORY_ARCHIVE_SHA256,
            "databaseSha256": HISTORY_DATABASE_SHA256,
            "receiptSha256": HISTORY_RECEIPT_SHA256,
        }
    value = json.loads(manifest.read_text(encoding="utf-8"))
    keys = {"archiveSha256", "databaseSha256", "receiptSha256"}
    if (not isinstance(value, dict) or value.get("formatVersion") != 1
            or set(value) != keys | {"formatVersion"}
            or any(not isinstance(value[key], str)
                   or not re.fullmatch(r"[0-9a-f]{64}", value[key]) for key in keys)):
        raise ValueError("Invalid accepted Army history selection")
    return {key: value[key] for key in keys}


def history_inputs(root: Path, selection: dict[str, str] | None = None) -> tuple[Path, Path]:
    pins = history_selection(root) if selection is None else selection
    archive, database = pins["archiveSha256"], pins["databaseSha256"]
    return (
        root / ("archive/army-history-v1.zip" if archive == HISTORY_ARCHIVE_SHA256
                else f"archive/army-history-{archive}.zip"),
        root / ("generated/army_history_n5.db" if database == HISTORY_DATABASE_SHA256
                else f"generated/army_history_n5-{database}.db"),
    )


def history_input_identity(root: Path) -> dict[str, str]:
    selection = history_selection(root)
    archive, database = history_inputs(root, selection)
    pins = {key: selection[key] for key in ("archiveSha256", "databaseSha256")}
    for path, expected in ((archive, pins["archiveSha256"]), (database, pins["databaseSha256"])):
        if not path.is_file():
            raise ValueError(f"Required Army history input is missing: {path}")
        if file_sha256(path) != expected:
            raise ValueError(
                f"Selected Army history inputs differ from the accepted corpus: {path}"
            )
    return pins


def validate_unit_history(db: sqlite3.Connection) -> None:
    if db.execute(
        "SELECT 1 FROM unit_history_payloads h LEFT JOIN logical_units u ON u.id=h.unit_id "
        "WHERE u.id IS NULL OR NOT json_valid(h.body) OR json_type(h.body) != 'object' "
        "OR json_type(h.body,'$.general') IS NOT 'object' "
        "OR json_type(h.body,'$.armies') IS NOT 'object' "
        "OR json_type(h.body,'$.unmatched') IS NOT 'array' LIMIT 1"
    ).fetchone() is not None:
        raise ValueError("Invalid Unit history projection")


def read_unit_history(db: sqlite3.Connection, unit_id: int) -> dict[str, Any] | None:
    row = db.execute(
        "SELECT body FROM unit_history_payloads WHERE unit_id=?", (unit_id,),
    ).fetchone()
    return json.loads(row[0]) if row is not None else None


def write_unit_history(army: Path, projection: dict[str, Any]) -> None:
    """Bind an exact pre-publication Army generation; never overlay a serving set."""
    if (projection.get("formatVersion") != 1
            or projection.get("armyDatabaseSha256") != file_sha256(army)):
        raise ValueError("Unit history projection does not match the selected Army database")
    with closing(sqlite3.connect(army)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        if db.execute("PRAGMA user_version").fetchone()[0] != PREVIOUS_SCHEMA_VERSION:
            raise ValueError("Unit history publication requires Army v34")
        with db:
            db.execute("""CREATE TABLE unit_history_payloads (
                unit_id INTEGER PRIMARY KEY REFERENCES logical_units(id),
                body TEXT NOT NULL
            )""")
            db.executemany(
                "INSERT INTO unit_history_payloads VALUES (?,?)",
                [(int(key), json.dumps(body, ensure_ascii=False, sort_keys=True,
                                       separators=(",", ":"), allow_nan=False))
                 for key, body in sorted(projection["units"].items(), key=lambda p: int(p[0]))],
            )
            validate_unit_history(db)
            checksum = published_content_sha256(db, definitions=ARMY_V35_PUBLISHED_TABLES)
            db.executemany(
                f"UPDATE {METADATA_TABLE} SET value=? WHERE key=?",
                [(json.dumps(checksum), PUBLISHED_CONTENT_SHA256_KEY),
                 (json.dumps(ARMY_COMPATIBILITY_VERSION), DATABASE_COMPATIBILITY_KEY)],
            )
            db.execute(f"PRAGMA user_version={ARMY_SCHEMA_VERSION}")
        vacuum_deterministic_sqlite(db)
    normalize_sqlite_header(army)


def prepare_history_projection() -> None:
    """Load checkout-local history tools independently of the CLI's import path."""
    root = Path(__file__).resolve().parents[2]
    modules = (
        "tools.research.project_army_history",
        "tools.research.summarize_army_history",
        "tools.research.render_player_army_history",
    )
    # The complete builder requires the source checkout. Its console entry point
    # only exposes installed packages, while python -m and pytest expose the root.
    # Restrict the extra import path to this operation.
    sys.path.insert(0, str(root))
    try:
        for name in modules:
            expected = root.joinpath(*name.split(".")).with_suffix(".py")
            if not expected.is_file():
                raise ValueError(f"Required Unit history tool is missing: {expected}")
            module = importlib.import_module(name)
            if module.__file__ is None or Path(module.__file__).resolve() != expected.resolve():
                raise ValueError(f"Unit history tool is not loaded from the checkout: {name}")
    except ImportError as exc:
        raise ValueError(
            f"Cannot load Unit history tools from {root}: {exc}. "
            "Run the complete build from the editable project checkout."
        ) from exc
    finally:
        sys.path.remove(str(root))


def project_unit_history(
    army: Path, archive: Path, history: Path, pins: dict[str, str], *, rules_directory: Path,
) -> dict[str, Any]:
    """Compose a projection without altering the selected Army or history files."""
    prepare_history_projection()
    from tools.research.project_army_history import build as project
    from tools.research.project_army_history import read_only
    from tools.research.render_player_army_history import (
        contextual_model,
        historical_scopes,
        history_distance_signs,
        history_projection,
        model,
    )
    from tools.research.summarize_army_history import build as summarize

    from .database.repository import Database

    def verify_inputs() -> None:
        if (file_sha256(archive) != pins["archiveSha256"]
                or file_sha256(history) != pins["databaseSha256"]):
            raise ValueError("History inputs differ from the selected corpus")

    verify_inputs()
    army_sha = file_sha256(army)
    Database(army).validate()
    with closing(read_only(history)) as db, closing(read_only(army)) as current:
        archive_sha = pins["archiveSha256"]
        preview = project(db, current, archive, archive_sha256=archive_sha)
        preview.update(armyDatabaseSha256=army_sha, historyDatabaseSha256=pins["databaseSha256"])
        semantic = summarize(preview, archive, history_path=history, archive_sha256=archive_sha)
        units, _ = model(
            preview, semantic, historical_scopes(db, archive, archive_sha256=archive_sha),
        )
        contextual_model(units, db, archive, army_path=army, archive_sha256=archive_sha)
        names = dict(current.execute("SELECT id,name FROM army_lists WHERE name IS NOT NULL"))
        projection = history_projection(
            units, names, army_sha, distance_signs=history_distance_signs(rules_directory),
        )
    verify_inputs()
    if file_sha256(army) != army_sha:
        raise ValueError("Army database changed during history projection")
    return projection


def publish_unit_history(army: Path, root: Path, *, rules_directory: Path) -> None:
    """Compose from pinned offline research against the staged current Army."""
    pins = history_input_identity(root)
    archive, history = history_inputs(root)
    projection = project_unit_history(army, archive, history, pins, rules_directory=rules_directory)
    if history_input_identity(root) != pins:
        raise ValueError("History selection changed during publication")
    write_unit_history(army, projection)
