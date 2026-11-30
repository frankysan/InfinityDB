"""Source-preparation handoffs preserve the selected run and producer boundaries."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import pytest
from test_export_symbol_source_plan import _inputs

from tools.data import prepare_update_sources as updates
from tools.symbols.prepare_symbol_publication import SymbolPublicationHandoff


@pytest.fixture
def selected(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive, manifest, static = _inputs(source)
    root = tmp_path / "consumer"
    root.mkdir()
    producer = tmp_path / "army"
    symbols = tmp_path / "symbols"
    symbols.mkdir()
    data = producer / "local/data"
    target, provenance = updates._army_pair(data, archive.stem)
    for incoming, outgoing in ((archive, target), (manifest, provenance)):
        outgoing.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(incoming, outgoing)
    return root, producer, symbols, target, provenance, static


def _args(selected, **changes):
    _, producer, symbols, archive, _, _ = selected
    args = {
        "run": "run-1", "snapshot": archive.stem, "acquire_army": False,
        "acquire_symbols": False, "raw_archive": None, "army_root": producer,
        "symbol_root": symbols, "army_python": Path("python"),
        "symbol_python": Path("python"), "overrides": None, "jobs": 4, "resume": False,
    }
    return argparse.Namespace(**(args | changes))


def test_import_exact_retained_army_and_resume(selected, monkeypatch):
    root, _, _, archive, manifest, _ = selected
    monkeypatch.setattr(
        updates, "_invoke", lambda *a: pytest.fail("Unexpected producer invocation"),
    )
    args = _args(selected)
    result = updates.prepare_sources(args, root=root)
    record = json.loads(result.read_text())
    assert Path(record["army"]["path"]).read_bytes() == archive.read_bytes()
    assert Path(record["armyManifest"]["path"]).read_bytes() == manifest.read_bytes()
    assert "symbolInputs" not in record
    original = result.read_bytes()
    args = updates.resume_source_options(result.parent)
    assert args.resume
    assert updates.prepare_sources(args, root=root).read_bytes() == original
    args.jobs = 2
    with pytest.raises(ValueError, match="settings changed"):
        updates.prepare_sources(args, root=root)


def test_resume_refuses_changed_source(selected):
    root, _, _, _, manifest, _ = selected
    args = _args(selected)
    updates.prepare_sources(args, root=root)
    manifest.write_bytes(manifest.read_bytes() + b" ")
    args.resume = True
    with pytest.raises(ValueError, match="Pinned source changed"):
        updates.prepare_sources(args, root=root)


def test_acquisition_uses_isolated_directory_and_reuses_exact_result(selected, monkeypatch):
    root, producer, _, archive, manifest, _ = selected
    calls = []

    def invoke(repository, python, module, arguments):
        assert repository == producer
        assert module == "infinity_army_acquisition.cli"
        target = Path(arguments[0])
        provenance = Path(arguments[2])
        assert target.is_relative_to(producer / "local/work/army/run-1")
        for directory, incoming in ((target, archive), (provenance, manifest)):
            directory.mkdir(parents=True)
            shutil.copyfile(incoming, directory / incoming.name)
        calls.append(target)

    monkeypatch.setattr(updates, "_invoke", invoke)
    args = _args(selected, snapshot=None, acquire_army=True)
    result = updates.prepare_sources(args, root=root)
    args.resume = True
    updates.prepare_sources(args, root=root)
    assert len(calls) == 1
    assert Path(json.loads(result.read_text())["army"]["path"]).name == archive.name


@pytest.mark.parametrize("cache_policy", ["default", "disabled", "legacy"])
def test_symbol_producer_receives_exact_consumer_plans(selected, monkeypatch, cache_policy):
    root, _, symbols, archive, _, static = selected
    raw = symbols / "local/raw.zip"
    raw.parent.mkdir()
    for path in (raw, raw.with_suffix(".json"), raw.with_suffix(".raw-report.json")):
        path.write_bytes(b"raw fixture")
    build_source, build_lookups = updates.build_source_plan, updates.build_override_lookup_plan

    def source(*args, **kwargs):
        return build_source(*args, **kwargs, static_symbols_path=static, legacy_armies_path=None)

    def lookups(*args, **kwargs):
        return build_lookups(*args, **kwargs, static_symbols_path=static, legacy_armies_path=None)

    monkeypatch.setattr(updates, "build_source_plan", source)
    monkeypatch.setattr(updates, "build_override_lookup_plan", lookups)
    calls = []

    def invoke(repository, python, module, arguments):
        assert repository == symbols
        assert module == "tools.run_pipeline"
        options = dict(zip(arguments[::2], arguments[1::2], strict=False))
        calls.append(arguments)
        output = Path(options["--output"])
        assert Path(options["--raw-archive"]) == raw
        expected = cache_policy == "default"
        for flag, name in (("--duplicate-cache", "duplicates"),
                           ("--compression-cache", "compression")):
            assert (flag in options) == expected
            if expected:
                assert Path(options[flag]) == symbols / "local/cache/symbols" / name
        assert "--http-cache" not in arguments
        assert Path(options["--army"]).name == archive.name
        plan = Path(options["--source-plan"])
        lookup = Path(options["--override-lookups"])
        assert json.loads(plan.read_text())["inputArtifact"]["name"] == archive.name
        assert json.loads(lookup.read_text())["lookups"]
        if "--resume" in arguments:
            return
        handoff = SymbolPublicationHandoff(
            plan, lookup, Path(options["--army"]), Path(options["--army-manifest"]),
            output / "raw/SYMBOLS fixture.zip", output / "effective/EFFECTIVE-SYMBOLS fixture.zip",
            output / "handoff/reports", output / "handoff/processed",
        )
        aliases = output / "aliases.json"
        for file in (*handoff.files().values(), aliases):
            if not file.exists():
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b"fixture")
        inputs = updates.producer_run_inputs(symbols, "run-1")
        inputs.write_text(json.dumps({
            "format": "InfinityDB symbol publication promotion inputs", "formatVersion": 1,
            **{name: str(value) for name, value in vars(handoff).items()},
            "font_aliases": str(aliases),
        }), encoding="utf-8")

    monkeypatch.setattr(updates, "_invoke", invoke)
    args = _args(selected, raw_archive=Path("local/raw.zip"),
                 symbol_cache=None if cache_policy == "default" else False)
    result = updates.prepare_sources(args, root=root)
    if cache_policy == "legacy":
        settings = result.parent / "settings.json"
        record = json.loads(settings.read_text())
        record.pop("symbolCaches")
        settings.unlink()
        updates.write_source_plan(settings, record)
        result.unlink()
        args = updates.resume_source_options(settings.parent)
        result = updates.prepare_sources(args, root=root)
    settings = json.loads((result.parent / "settings.json").read_text())
    assert ("symbolCaches" in settings) == (cache_policy != "legacy")
    if cache_policy == "disabled":
        assert settings["symbolCaches"] == {}
    original = result.read_bytes()
    receipt = json.loads(original)
    assert receipt["symbolFiles"]["army"] == receipt["army"]
    assert "compressed_archive" in receipt["symbolFiles"]
    args.resume = True
    assert updates.prepare_sources(args, root=root).read_bytes() == original
    assert calls[-1][-1] == "--resume"
    raw.write_bytes(b"changed raw fixture")
    with pytest.raises(ValueError, match="settings changed"):
        updates.prepare_sources(args, root=root)


def test_preexisting_symbol_run_is_not_adopted(selected):
    root, _, symbols, _, _, _ = selected
    (symbols / "local/work/symbols/run-1").mkdir(parents=True)
    with pytest.raises(ValueError, match="already exists"):
        updates.prepare_sources(_args(selected, acquire_symbols=True), root=root)
    assert not (root / "local/work/updates/run-1").exists()


def test_http_cache_explicit_selection_and_resume(selected):
    _, _, symbols, _, _, _ = selected
    args = _args(selected, acquire_symbols=True, symbol_http_cache=True)
    caches = updates._symbol_caches(args, symbols, None)
    assert caches["http"] == str(symbols / "local/cache/symbols/raw-http")
    assert set(caches) == {"duplicates", "compression", "http"}
    resumed = _args(selected, acquire_symbols=True, resume=True)
    assert updates._symbol_caches(resumed, symbols, {"symbolCaches": caches}) == caches
    assert updates._symbol_caches(resumed, symbols, {}) == {}
    disabled = _args(selected, acquire_symbols=True, symbol_cache=False, symbol_http_cache=True)
    assert set(updates._symbol_caches(disabled, symbols, None)) == {"http"}
    with pytest.raises(ValueError, match="requires --acquire-symbols"):
        updates._symbol_caches(_args(selected, symbol_http_cache=True), symbols, None)
