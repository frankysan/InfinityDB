"""Explicit cross-repository source preparation; never build or publish runtime data."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from infinity_db.army_snapshot_source import verify_pinned_army_build_source
from infinity_db.snapshot_provenance import sha256_file
from tools.data.import_acquisition_snapshot import import_snapshot
from tools.symbols.export_symbol_override_lookups import build_override_lookup_plan
from tools.symbols.export_symbol_source_plan import build_source_plan, write_source_plan
from tools.symbols.prepare_symbol_publication import load_publication_inputs, producer_run_inputs

ROOT = Path(__file__).resolve().parents[2]


def _pin(path: Path) -> dict[str, str]:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    return {"path": str(path.resolve()), "sha256": sha256_file(path)}


def _verify_pin(pin: dict[str, str]) -> Path:
    path = Path(pin["path"])
    if _pin(path) != pin:
        raise ValueError(f"Pinned source changed: {path}")
    return path


def _load(path: Path) -> dict[str, Any]:
    if path.is_symlink():
        raise ValueError(f"Refusing linked run record: {path}")
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"Expected a run record: {path}")
    return document


def _python(repository: Path, selected: Path | None) -> Path:
    if selected is not None:
        return (repository / selected).resolve()
    candidates = (
        repository / ".venv/Scripts/python.exe",
        repository / ".venv/bin/python",
    )
    for path in candidates:
        if path.is_file():
            return path
    raise ValueError(f"No producer virtual environment at {repository}; select its Python")


def _invoke(repository: Path, python: Path, module: str, args: list[str]) -> None:
    print(f"Running {repository.name}: {module}", flush=True)
    subprocess.run([str(python), "-m", module, *args], cwd=repository, check=True)


def _army_pair(data: Path, stem: str) -> tuple[Path, Path]:
    if not re.fullmatch(r"JSON [A-Za-z0-9][A-Za-z0-9 ._-]{0,120}", stem):
        raise ValueError("Expected an exact Army ZIP stem")
    return data / "raw/army" / f"{stem}.zip", data / "manifests/snapshots" / f"{stem}.json"


def _army_selection(
    run: Path, producer: Path, python: Path | None, stem: str | None,
) -> dict[str, Any]:
    record = run / "army-selection.json"
    if record.exists():
        selection = _load(record)
        archive = _verify_pin(selection["archive"])
        manifest = _verify_pin(selection["manifest"])
        if (archive, manifest) != _army_pair(Path(selection["dataRoot"]), archive.stem):
            raise ValueError("Army selection does not match its producer data directory")
        if stem is not None and archive.stem != stem:
            raise ValueError("Army selection differs from requested snapshot")
        verify_pinned_army_build_source(archive, manifest)
        return selection
    if stem is None:
        if python is None:
            raise ValueError("Army acquisition requires its producer interpreter")
        attempts = producer / "local/work/army" / run.name
        attempts.mkdir(parents=True, exist_ok=True)
        data = Path(tempfile.mkdtemp(prefix="acquire-", dir=attempts))
        _invoke(producer, python, "infinity_army_acquisition.cli", [
            str(data / "raw/army"), "--manifest-dir",
            str(data / "manifests/snapshots"), "--language", "en",
        ])
        archives = list((data / "raw/army").glob("*.zip"))
        if len(archives) != 1:
            raise ValueError("Acquisition must return exactly one ZIP in its fresh directory")
        stem = archives[0].stem
    else:
        data = producer / "local/data"
    archive, manifest = _army_pair(data, stem)
    verify_pinned_army_build_source(archive, manifest)
    selection = {
        "formatVersion": 1, "dataRoot": str(data),
        "archive": _pin(archive), "manifest": _pin(manifest),
    }
    write_source_plan(record, selection)
    return selection


def _symbol_caches(
    args: argparse.Namespace, symbol_root: Path, previous: dict[str, Any] | None,
) -> dict[str, str]:
    """Select reusable processing caches, preserving legacy/resumed selections."""
    prior = previous.get("symbolCaches", {}) if previous is not None else {}
    processing = getattr(args, "symbol_cache", None)
    if processing is None:
        processing = previous is None or "compression" in prior
    http = getattr(args, "symbol_http_cache", None)
    if http is None:
        http = "http" in prior
    if http and not args.acquire_symbols:
        raise ValueError("--symbol-http-cache requires --acquire-symbols")
    if not (args.acquire_symbols or args.raw_archive is not None):
        return {}
    directory = symbol_root / "local/cache/symbols"
    caches = {}
    if processing:
        caches.update({
            name: str((directory / name).resolve()) for name in ("duplicates", "compression")
        })
    if http:
        caches["http"] = str((directory / "raw-http").resolve())
    return caches


def prepare_sources(args: argparse.Namespace, *, root: Path = ROOT) -> Path:
    """Return the immutable run receipt, after verified producer handoffs."""
    root = root.resolve()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.run):
        raise ValueError("Expected an explicit run ID")
    if args.jobs < 1:
        raise ValueError("Jobs must be positive")
    army_root = (args.army_root or root.parent / "InfinityDB-army-acquisition").resolve()
    symbol_root = (args.symbol_root or root.parent / "InfinityDB-symbol-tools").resolve()
    run = root / "local/work/updates" / args.run
    symbol_run = symbol_root / "local/work/symbols" / args.run
    symbols = args.acquire_symbols or args.raw_archive is not None
    army_python = (
        _python(army_root, args.army_python)
        if args.acquire_army or args.army_python is not None else None
    )
    symbol_python = _python(symbol_root, args.symbol_python) if symbols else None
    overrides = (symbol_root / (args.overrides or Path("local/image_overrides"))).resolve()
    raw = (symbol_root / args.raw_archive).resolve() if args.raw_archive else None
    raw_files = (
        [_pin(path) for path in (
            raw, raw.with_suffix(".json"), raw.with_suffix(".raw-report.json"),
        )]
        if raw is not None else []
    )
    if run.is_symlink():
        raise ValueError("Update run cannot be a symbolic link")
    previous = _load(run / "settings.json") if args.resume else None
    caches = _symbol_caches(args, symbol_root, previous)
    settings = {
        "formatVersion": 1, "run": args.run, "snapshot": args.snapshot,
        "acquireArmy": args.acquire_army, "acquireSymbols": args.acquire_symbols,
        "armyRoot": str(army_root), "symbolRoot": str(symbol_root),
        "armyPython": str(army_python) if army_python is not None else None,
        "symbolPython": str(symbol_python) if symbol_python is not None else None,
        "overrides": str(overrides), "raw": raw_files, "jobs": args.jobs,
    }
    if symbols and (previous is None or "symbolCaches" in previous or caches):
        settings["symbolCaches"] = caches
    if args.resume:
        if previous != settings:
            raise ValueError("Update selection/settings changed; choose a new run")
    else:
        if symbols and symbol_run.exists():
            raise ValueError("Symbol producer run already exists; choose a new run ID")
        run.mkdir(parents=True, exist_ok=False)
        write_source_plan(run / "settings.json", settings)

    selection = _army_selection(run, army_root, army_python, args.snapshot)
    archive = _verify_pin(selection["archive"])
    manifest = _verify_pin(selection["manifest"])
    print(import_snapshot(
        root, "army", archive.stem, apply=True,
        source_data_root=Path(selection["dataRoot"]),
    ), flush=True)
    army, army_manifest = _army_pair(root / "local/data", archive.stem)
    for incoming, imported in ((archive, army), (manifest, army_manifest)):
        if sha256_file(incoming) != sha256_file(imported):
            raise ValueError(f"Imported snapshot differs from its selected source: {imported}")
    _verify_pin(selection["archive"])
    _verify_pin(selection["manifest"])
    verify_pinned_army_build_source(army, army_manifest)
    receipt: dict[str, Any] = {
        "formatVersion": 1, "settings": _pin(run / "settings.json"),
        "armySelection": _pin(run / "army-selection.json"),
        "army": _pin(army), "armyManifest": _pin(army_manifest),
    }
    if symbols:
        if symbol_python is None:
            raise ValueError("Symbol processing requires its producer interpreter")
        source = build_source_plan(army, army_manifest, project_root=root)
        lookups = build_override_lookup_plan(army, army_manifest, source, project_root=root)
        source_path = write_source_plan(run / "source-plan.json", source)
        lookups_path = write_source_plan(run / "override-lookups.json", lookups)
        command = [
            "--source-plan", str(source_path), "--override-lookups", str(lookups_path),
            "--army", str(army), "--army-manifest", str(army_manifest),
            "--overrides", str(overrides), "--output", str(symbol_run),
            "--jobs", str(args.jobs),
        ]
        for name, flag in (("duplicates", "--duplicate-cache"),
                           ("compression", "--compression-cache"), ("http", "--http-cache")):
            if name in caches:
                command.extend((flag, caches[name]))
        if raw is not None:
            command.extend(("--raw-archive", str(raw)))
        else:
            command.append("--acquire")
        if args.resume and symbol_run.exists():
            command.append("--resume")
        _invoke(symbol_root, symbol_python, "tools.run_pipeline", command)
        inputs = producer_run_inputs(symbol_root, args.run)
        handoff, aliases = load_publication_inputs(inputs)
        if (handoff.army, handoff.army_manifest, handoff.source_plan, handoff.override_lookups) != (
            army, army_manifest, source_path, lookups_path,
        ):
            raise ValueError("Symbol handoff differs from the selected Army and plans")
        receipt["symbolInputs"] = _pin(inputs)
        receipt["symbolFiles"] = {
            name: _pin(path) for name, path in {**handoff.files(), "font_aliases": aliases}.items()
        }
        for pin in raw_files:
            _verify_pin(pin)
        _verify_pin(receipt["army"])
        _verify_pin(receipt["armyManifest"])
    return write_source_plan(run / "sources.json", receipt)


def add_source_options(parser: argparse.ArgumentParser) -> argparse._MutuallyExclusiveGroup:
    parser.add_argument("--run", required=True)
    army = parser.add_mutually_exclusive_group(required=True)
    army.add_argument("--snapshot", help="Exact existing Army producer ZIP stem")
    army.add_argument("--acquire-army", action="store_true")
    symbols = parser.add_mutually_exclusive_group()
    symbols.add_argument("--raw-archive", type=Path, help="Raw ZIP relative to the symbol producer")
    symbols.add_argument("--acquire-symbols", action="store_true")
    parser.add_argument("--army-root", type=Path)
    parser.add_argument("--symbol-root", type=Path)
    parser.add_argument("--army-python", type=Path)
    parser.add_argument("--symbol-python", type=Path)
    parser.add_argument(
        "--overrides", type=Path, help="Override directory relative to the symbol producer",
    )
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--no-symbol-cache", dest="symbol_cache", action="store_false",
                        default=None, help="Disable cross-run duplicate and compression reuse")
    parser.add_argument("--symbol-http-cache", action="store_true", default=None,
                        help="Opt in to strong ETag revalidation during live symbol acquisition")
    return army


def resume_source_options(run: Path) -> argparse.Namespace:
    """Reconstruct the original selection without choosing new input paths."""
    record = _load(run / "settings.json")
    if record["formatVersion"] != 1 or record["run"] != run.name:
        raise ValueError("Unsupported or disconnected source settings")
    return argparse.Namespace(
        run=record["run"], snapshot=record["snapshot"], acquire_army=record["acquireArmy"],
        acquire_symbols=record["acquireSymbols"],
        raw_archive=Path(record["raw"][0]["path"]) if record["raw"] else None,
        army_root=Path(record["armyRoot"]), symbol_root=Path(record["symbolRoot"]),
        army_python=Path(record["armyPython"]) if record["armyPython"] else None,
        symbol_python=Path(record["symbolPython"]) if record["symbolPython"] else None,
        overrides=Path(record["overrides"]), jobs=record["jobs"], resume=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    add_source_options(parser)
    parser.add_argument("--resume", action="store_true", help="Repeat the exact selected run")
    args = parser.parse_args(argv)
    try:
        result = prepare_sources(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Source preparation failed: {exc}\n")
    print(f"Verified source handoff: {result}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
