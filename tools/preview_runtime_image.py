"""Verify an isolated Docker image of one complete database set without deployment."""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from urllib.request import urlopen

from infinity_db.database_set import COMPLETE_RUNTIME_FILES, validate_database_set
from tools.operations.deployment_resources import ResourceCaptureError, capture_resources
from tools.operations.receipt_output import require_new_receipt, write_new_json_receipt
from tools.performance.capacity_test import (
    FIRST_ACCESS_CASES,
    _render_summary,
    capacity_test,
)
from tools.runtime_semantic_baseline import CURRENT_BASELINE, capture, check

ROOT = Path(__file__).resolve().parents[1]

_IMAGE_VERIFY = """
from importlib.metadata import distribution
from pathlib import Path
from infinity_db.web import create_app_from_database_set
from infinity_db.database_set import validate_database_set
package = distribution("infinity-db")
expected = {"LICENSE", "THIRD_PARTY_NOTICES.md"}
assert package.metadata.get("License-Expression") == "MIT"
assert set(package.metadata.get_all("License-File", [])) == expected
for name in expected:
    matches = [p for p in package.files or [] if str(p).endswith(".dist-info/licenses/" + name)]
    assert len(matches) == 1
    assert matches[0].locate().read_bytes() == (Path("/app") / name).read_bytes()
print("Container installed license metadata and files: PASS")
d = Path('/app/data')
report = validate_database_set(d, require_complete=True)
assert set(report['sha256']) == {'army.db', 'rules_n5.db', 'its_17.db', 'its_18.db'}
assert {p.name for p in d.iterdir()} == set(report['sha256'])
app = create_app_from_database_set(d)
assert len(app.deployed_objects['objects']) == 17
assert len(app.variant_usage['variants']) == 150
assert len(app.weapon_profile_citations) == 69
print('Runtime immutable image artifacts: PASS')
"""

_HTTP_FETCH = """
import base64,json,sys
from urllib.request import urlopen
from urllib.error import HTTPError
try:
    response = urlopen('http://127.0.0.1:8000' + sys.argv[1], timeout=15)
except HTTPError as error:
    response = error
with response:
    print(json.dumps([response.status, list(response.headers.items()),
                      base64.b64encode(response.read()).decode('ascii')]))
"""


def _copy_build_context(context: Path, selected: Path) -> None:
    """Copy current tracked source bytes, overriding only the explicitly selected set."""
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    for name in names:
        if not name or name.startswith("data/generated/"):
            continue
        source = ROOT / name
        if source.is_file():
            destination = context / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    output = context / "data/generated"
    output.mkdir(parents=True, exist_ok=True)
    for name in sorted(COMPLETE_RUNTIME_FILES):
        shutil.copyfile(selected / name, output / name)


def _loopback_url(container: str, container_port: int) -> str:
    binding = subprocess.check_output(
        ["docker", "port", container, f"{container_port}/tcp"], text=True,
    ).strip()
    host, separator, port = binding.rpartition(":")
    if host != "127.0.0.1" or not separator or not port.isdecimal():
        raise ValueError("Preview capacity port is not bound to IPv4 loopback")
    return f"http://127.0.0.1:{port}"


def _measure_capacity(
    container: str, output: Path, *, case: str = "unit-explorer",
    resources: Path | None = None, steady_seconds: int = 60, burst_seconds: int = 10,
    container_port: int = 8000, container_ids: list[str] | None = None,
) -> None:
    """Run the existing capacity workload through the private published port."""
    base_url = _loopback_url(container, container_port)
    print(f"Running {case} workload ({steady_seconds}s steady, {burst_seconds}s burst)", flush=True)
    first_access = case if case in FIRST_ACCESS_CASES else None
    scenario = "general" if first_access is not None else case
    if resources is not None:
        command = [
            sys.executable, "-m", "tools.performance.capacity_test", base_url,
            "--steady-seconds", str(steady_seconds), "--burst-seconds", str(burst_seconds),
            "--output", str(output.resolve()),
        ]
        if first_access is not None:
            command.extend(("--first-access-case", first_access))
        else:
            command.extend(("--scenario", scenario))
        resource_report, exit_code = capture_resources(
            ROOT, duration_seconds=steady_seconds + burst_seconds, interval_seconds=2,
            container_ids=container_ids or [container], command=command,
        )
        write_new_json_receipt(resources, resource_report)
        print(f"Resource report: {resources}")
        for name, summary in resource_report["containers"].items():
            print(f"Container {name} resources: {json.dumps(summary, sort_keys=True)}")
        if exit_code:
            raise ValueError("Preview capacity workload failed")
        if container_ids is not None:
            print(f"Host resources: {json.dumps(resource_report['host'], sort_keys=True)}")
            if case == "general":
                report = json.loads(output.read_text(encoding="utf-8"))
                for phase in report["phases"]:
                    for item in phase.get("cases", []):
                        print(f"{phase['name']} {item['name']}: {json.dumps(item['latency'])}")
        return
    report = capacity_test(
        base_url, timeout=10, warmup_passes=2, steady_seconds=steady_seconds,
        steady_concurrency=8, burst_seconds=burst_seconds, burst_concurrency=32,
        scenario=scenario, first_access_case=first_access,
    )
    write_new_json_receipt(output, report)
    print(_render_summary(report))
    print(f"Report: {output}")
    if any(phase["errors"] for phase in report["phases"]):
        raise ValueError("Preview capacity workload reported HTTP errors")


def _compose_capacity(
    context: Path, output: Path, resources: Path, *,
    case: str, steady_seconds: int, burst_seconds: int,
) -> None:
    """Run the tracked Compose stack in a disposable, loopback-only project."""
    project = "infinitydb-preview-" + uuid.uuid4().hex[:12]
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("COMPOSE_")
    }
    environment.update(
        DOMAIN="127.0.0.1", BIND_ADDRESS="127.0.0.1", HTTP_PORT="0",
        METRICS_BIND_ADDRESS="127.0.0.1", METRICS_PORT="0",
        IMAGE_TAG=project, METRICS_HISTORY_IMAGE_TAG=project,
    )
    compose = [
        "docker", "compose", "--project-name", project,
        "--project-directory", str(context), "--file", str(context / "compose.yaml"),
    ]

    def service_id(service: str) -> str:
        ids = subprocess.check_output(
            [*compose, "ps", "-q", service], env=environment, text=True,
        ).splitlines()
        if len(ids) != 1 or not ids[0]:
            raise ValueError(f"Expected one running preview service: {service}")
        return ids[0]

    try:
        subprocess.run(
            [*compose, "up", "-d", "--build", "--wait", "--wait-timeout", "120"],
            env=environment, check=True,
        )
        app, caddy, metrics = (service_id(s) for s in ("app", "caddy", "metrics-history"))
        health_url = _loopback_url(caddy, 9090) + "/health"
        for _ in range(30):
            try:
                with urlopen(health_url, timeout=2) as response:
                    if response.status == 200:
                        break
            except OSError:
                pass
            time.sleep(1)
        else:
            raise ValueError("Compose preview did not become healthy through Caddy")
        _measure_capacity(
            caddy, output, case=case, resources=resources,
            steady_seconds=steady_seconds, burst_seconds=burst_seconds,
            container_port=80, container_ids=[app, caddy, metrics],
        )
    finally:
        subprocess.run([*compose, "down", "--volumes"], env=environment, check=True)
        for image in ("infinity-db", "infinity-db-metrics-history"):
            subprocess.run(["docker", "image", "rm", f"{image}:{project}"], check=False)


def preview_image(
    selected: Path, tag: str, baseline: Path = CURRENT_BASELINE,
    *, capacity_output: Path | None = None, capacity_case: str = "unit-explorer",
    capacity_resources: Path | None = None, steady_seconds: int = 60, burst_seconds: int = 10,
    lazy_indexes: bool = False, compose_capacity: bool = False,
) -> None:
    """Build/start/check/remove a private preview; never modify the serving directory."""
    if not shutil.which("docker"):
        raise ValueError("Docker CLI is unavailable")
    if compose_capacity and (capacity_output is None or capacity_resources is None or lazy_indexes):
        raise ValueError("Compose capacity requires HTTP and resource outputs with normal indexes")
    if capacity_resources is not None:
        if capacity_output is None or capacity_resources.resolve() == capacity_output.resolve():
            raise ValueError("Resource capture requires a separate capacity output")
        if sys.platform != "linux":
            raise ValueError("Preview resource capture requires Linux")
        require_new_receipt(capacity_resources)
    require_new_receipt(capacity_output)
    selected = selected.resolve()
    before = validate_database_set(selected, require_complete=True)["sha256"]
    subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True)
    if subprocess.run(["docker", "image", "inspect", tag], capture_output=True).returncode == 0:
        raise ValueError("Preview tag already exists; choose a new disposable tag")
    container = "infinitydb-preview-" + uuid.uuid4().hex[:12]
    built = running = False
    local = ROOT / "local"
    local.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="image-preview-", dir=local) as directory:
        context = Path(directory).resolve()
        assert context.is_relative_to(local.resolve())
        _copy_build_context(context, selected)
        if compose_capacity:
            assert capacity_output is not None and capacity_resources is not None
            _compose_capacity(
                context, capacity_output, capacity_resources, case=capacity_case,
                steady_seconds=steady_seconds, burst_seconds=burst_seconds,
            )
            if validate_database_set(selected, require_complete=True)["sha256"] != before:
                raise ValueError("Selected database files changed during preview")
            return
        try:
            subprocess.run(["docker", "build", "--tag", tag, str(context)], check=True)
            built = True
            if capacity_output is None:
                subprocess.run([
                    "docker", "run", "--rm", "--entrypoint", "python", tag, "-c", _IMAGE_VERIFY,
                ], check=True)
            publish = ["--publish", "127.0.0.1::8000"] if capacity_output is not None else []
            environment = ["--env", "INFINITY_DB_PRELOAD_INDEXES=0"] if lazy_indexes else []
            started = time.perf_counter()
            subprocess.run([
                "docker", "run", "-d", "--rm", "--read-only", "--tmpfs", "/tmp",
                "--security-opt", "no-new-privileges", *publish, *environment,
                "--name", container, tag,
            ], check=True)
            running = True
            for _ in range(30):
                response = subprocess.run([
                    "docker", "exec", container, "python", "-c", _HTTP_FETCH, "/internal/health",
                ], capture_output=True, text=True)
                if response.returncode == 0 and json.loads(response.stdout)[0] == 200:
                    break
                time.sleep(1)
            else:
                subprocess.run(["docker", "logs", container], check=False)
                raise ValueError("Preview did not become healthy")

            print(f"Preview health readiness: {time.perf_counter() - started:.3f} s", flush=True)
            if capacity_output is not None:
                _measure_capacity(
                    container, capacity_output, case=capacity_case, resources=capacity_resources,
                    steady_seconds=steady_seconds, burst_seconds=burst_seconds,
                )
            else:
                _verify_semantic_preview(container, baseline)
        finally:
            if running:
                subprocess.run(["docker", "stop", container], check=False)
            if built:
                subprocess.run(["docker", "image", "rm", tag], check=False)
    if validate_database_set(selected, require_complete=True)["sha256"] != before:
        raise ValueError("Selected database files changed during preview")


def _verify_semantic_preview(container: str, baseline: Path) -> None:
    selected_its = subprocess.run([
        "docker", "exec", container, "python", "-c", _HTTP_FETCH,
        "/api/scenarios/battleground?"
        "army_points=300&collection=its-18",
    ], capture_output=True, text=True, check=True)
    its_status, _its_headers, its_body = json.loads(selected_its.stdout)
    its_payload = json.loads(base64.b64decode(its_body))
    if (
        its_status != 200
        or its_payload.get("publication", {}).get("collection_id") != "its-18"
        or its_payload.get("selected_army_points") != 300
    ):
        raise ValueError("Docker preview did not select ITS-owned Battleground")

    def transport(environ, start_response):
        path = environ["PATH_INFO"]
        if environ.get("QUERY_STRING"):
            path += "?" + environ["QUERY_STRING"]
        result = subprocess.run([
            "docker", "exec", container, "python", "-c", _HTTP_FETCH, path,
        ], capture_output=True, text=True, check=True)
        status, headers, body = json.loads(result.stdout)
        start_response(f"{status} Preview", headers)
        return [base64.b64decode(body)]

    expected = json.loads(baseline.read_text(encoding="utf-8"))
    observed = capture(
        transport, paths=tuple(probe["path"] for probe in expected["probes"]),
        route_aliases={"/static/restrictions-reference.json": "/api/restrictions/chart"},
    )
    print(f"Container semantic parity PASS: {check(expected, observed)} pinned paths")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--tag", default="infinity-db:preview-local")
    parser.add_argument("--baseline", type=Path, default=CURRENT_BASELINE)
    parser.add_argument(
        "--capacity-output", type=Path,
        help="Run an isolated HTTP capacity workload instead of parity checks.",
    )
    parser.add_argument(
        "--capacity-case", choices=("general", "unit-explorer", *FIRST_ACCESS_CASES),
        default="unit-explorer",
    )
    parser.add_argument("--capacity-resources", type=Path, help="Capture Linux app/host resources.")
    parser.add_argument("--steady-seconds", type=int, default=60)
    parser.add_argument("--burst-seconds", type=int, default=10)
    parser.add_argument(
        "--lazy-indexes", action="store_true",
        help="Disable WSGI index warmup for an otherwise identical comparison.",
    )
    parser.add_argument(
        "--compose-capacity", action="store_true",
        help="Measure the disposable full Compose stack through Caddy (Linux resources required).",
    )
    args = parser.parse_args(argv)
    if args.steady_seconds < 1 or args.burst_seconds < 1:
        parser.error("Capacity phase durations must be positive")
    if not args.tag.startswith("infinity-db:preview-"):
        parser.error("Disposable preview tag must start with infinity-db:preview-")
    try:
        preview_image(
            args.source_dir, args.tag, args.baseline, capacity_output=args.capacity_output,
            capacity_case=args.capacity_case, capacity_resources=args.capacity_resources,
            steady_seconds=args.steady_seconds, burst_seconds=args.burst_seconds,
            lazy_indexes=args.lazy_indexes, compose_capacity=args.compose_capacity,
        )
    except (OSError, ResourceCaptureError, ValueError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
