from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path
from subprocess import CompletedProcess
from typing import Any

import pytest

from tools.ci import identical_merge
from tools.ci import prepare_release_ci_evidence as release_ci

COMMIT = "0123456789abcdef0123456789abcdef01234567"
REPOSITORY = "example/InfinityDB"


def _run(
    requirement: release_ci.WorkflowRequirement,
    *,
    conclusion: str = "success",
    run_id: int = 100,
    run_number: int = 20,
    run_attempt: int = 1,
    updated_at: str = "2026-10-06T05:00:00Z",
    head_sha: str = COMMIT,
) -> dict[str, object]:
    return {
        "id": run_id,
        "name": requirement.name,
        "head_branch": "main",
        "head_sha": head_sha,
        "run_number": run_number,
        "event": "push",
        "status": "completed",
        "conclusion": conclusion,
        "html_url": f"https://github.com/{REPOSITORY}/actions/runs/{run_id}",
        "created_at": "2026-10-06T04:50:00Z",
        "updated_at": updated_at,
        "run_attempt": run_attempt,
    }


@pytest.mark.parametrize(
    ("tag", "required"),
    [
        ("v0.10.1", False),
        ("v1.0.0", True),
        ("v1.0.1", True),
        ("v1.0.0-rc.1", True),
        ("v1rc1", True),
        ("v1.1.0", False),
        ("v1.2.0", False),
        ("v2.0.0", False),
    ],
)
def test_browser_matrix_is_mandatory_only_for_historical_v1_0_tags(
    tag: str, required: bool,
) -> None:
    assert release_ci.requires_cross_browser(tag) is required


def test_release_collector_source_contract_matches_workflow() -> None:
    """Catch CI matrix/step drift before a release is merged."""
    workflow = (
        Path(__file__).resolve().parents[1] / ".github/workflows/source-checks.yml"
    ).read_text(encoding="utf-8")
    job_ids = set(re.findall(
        r"^  ([a-z][a-z0-9-]+):$",
        workflow.split("\njobs:\n", 1)[1],
        flags=re.MULTILINE,
    ))
    assert job_ids == {
        "fast-validation", "source-checks", "determinism-container",
        "deterministic-outputs",
    }
    source = workflow.split("\n  source-checks:\n", 1)[1].split(
        "\n  determinism-container:\n", 1
    )[0]
    pinned = workflow.split("\n  determinism-container:\n", 1)[1].split(
        "\n  deterministic-outputs:\n", 1
    )[0]
    deterministic = workflow.split("\n  deterministic-outputs:\n", 1)[1]

    matrix_rows = re.findall(
        r'^\s+- os: ([\w.-]+)\n\s+python: "[^"]+"\n\s+label: "([^"]+)"',
        source, flags=re.MULTILINE,
    )
    assert matrix_rows
    native_jobs = {f"{os} / Python {label}" for os, label in matrix_rows}
    pinned_match = re.search(r"^\s+os: \[([^]]+)\]", pinned, flags=re.MULTILINE)
    assert pinned_match is not None
    pinned_jobs = {
        f"Pinned determinism / {os.strip()}"
        for os in pinned_match.group(1).split(",")
    }

    fast = workflow.split("\n  fast-validation:\n", 1)[1].split(
        "\n  source-checks:\n", 1
    )[0]
    assert release_ci.SOURCE_FAST_JOB == "Fast validation and scope"
    assert "name: Fast validation and scope" in fast
    for step in (
        "Check out exact candidate", "Verify identical merged PR evidence",
        "Run changed tests with verified baseline",
    ):
        assert f"- name: {step}" in fast
    assert "name: ${{ matrix.os }} / Python ${{ matrix.label }}" in source
    assert "name: Pinned determinism / ${{ matrix.os }}" in pinned
    assert "name: Cross-platform deterministic outputs" in deterministic
    assert set(release_ci.SOURCE_PINNED_JOBS) == pinned_jobs
    assert set(release_ci.SOURCE_FULL_JOBS) == (
        native_jobs | pinned_jobs | {"Cross-platform deterministic outputs"}
    )
    required_steps = {
        source: ("Run source checks", "Reuse validated Source baseline"),
        pinned: (
            "Build canonical deterministic-output manifest",
            "Reuse validated determinism baseline",
        ),
        deterministic: ("Compare artifact hashes", "Reuse validated deterministic baseline"),
    }
    for section, steps in required_steps.items():
        for step in steps:
            assert f"- name: {step}" in section


@pytest.mark.parametrize("filename", [
    "source-checks.yml", "installed-wheel.yml", "deployment-smoke.yml",
])
def test_core_workflows_reuse_only_on_main_push(filename) -> None:
    workflow = (
        Path(__file__).resolve().parents[1] / ".github/workflows" / filename
    ).read_text(encoding="utf-8")
    assert "ref: ${{ github.event.pull_request.head.sha || github.sha }}" in workflow
    assert "actions: read" in workflow and "pull-requests: read" in workflow
    assert "if: github.event_name == 'push' && github.ref == 'refs/heads/main'" in workflow
    assert "python3 -m tools.ci.identical_merge" in workflow
    if filename == "source-checks.yml":
        assert "steps.merge.outputs.reuse == 'true' && 'false'" in workflow
    else:
        assert "if: steps.merge.outputs.reuse != 'true'" in workflow


@pytest.mark.parametrize(("requirement", "build_steps"), [
    (release_ci.REQUIRED_WORKFLOWS[1], (
        "Build distributions and validate installed wheel outside checkout",
    )),
    (release_ci.REQUIRED_WORKFLOWS[2], (
        "Verify embedded deployed objects in the tracked database set",
        "Validate pinned exact-variant release publication",
        "Build application image from verified tracked databases",
        "Validate image and production startup",
    )),
])
def test_release_collector_smoke_contract_matches_workflow(requirement, build_steps) -> None:
    workflow = (
        Path(__file__).resolve().parents[1] / ".github/workflows" / requirement.filename
    ).read_text(encoding="utf-8")
    assert workflow.startswith(f"name: {requirement.name}\n")
    job_ids = re.findall(r"^  ([a-z][a-z0-9-]+):$", workflow.split("\njobs:\n", 1)[1],
                         flags=re.MULTILINE)
    assert len(job_ids) == 1
    steps = dict(re.findall(
        r"^      - name: ([^\n]+)\n(.*?)(?=^      - name: |\Z)",
        workflow, flags=re.MULTILINE | re.DOTALL,
    ))
    assert "Check out exact candidate" in steps
    assert "id: merge" in steps["Verify identical merged PR evidence"]
    for step in build_steps:
        assert "if: steps.merge.outputs.reuse != 'true'" in steps[step]

    evidence = release_ci.select_latest_run(
        {"workflow_runs": [_run(requirement)]}, requirement=requirement, commit_sha=COMMIT,
    )
    job = {
        "name": job_ids[0], "run_id": evidence.run_id,
        "status": "completed", "conclusion": "success",
        "steps": [
            {"name": step, "conclusion": "success"}
            for step in ("Check out exact candidate", *build_steps)
        ],
    }
    release_ci.verify_smoke_job(
        {"jobs": [job], "total_count": 1}, evidence, require_pr_candidate=True,
    )
    job["steps"] = [{"name": "Verify identical merged PR evidence", "conclusion": "success"}]
    with pytest.raises(release_ci.ReusedReleaseEvidence):
        release_ci.verify_smoke_job(
            {"jobs": [job], "total_count": 1}, evidence, require_pr_candidate=False,
        )


def test_release_collector_browser_contract_matches_workflow() -> None:
    requirement = release_ci.CROSS_BROWSER_WORKFLOW
    workflow = (
        Path(__file__).resolve().parents[1] / ".github/workflows" / requirement.filename
    ).read_text(encoding="utf-8")
    assert workflow.startswith(f"name: {requirement.name}\n")
    assert "name: ${{ matrix.os }} / ${{ matrix.engine }}" in workflow
    rows = re.findall(r"^\s+- os: ([\w.-]+)\n\s+engine: ([\w.-]+)", workflow,
                      flags=re.MULTILINE)
    assert rows
    assert tuple(f"{os} / {engine}" for os, engine in rows) == release_ci.CROSS_BROWSER_JOBS
    assert "- name: Validate selected runtime database set" in workflow
    assert "- name: Run selected critical journeys" in workflow


def test_workflow_runs_url_uses_exact_workflow_file_and_commit() -> None:
    url = release_ci.workflow_runs_url(REPOSITORY, "source-checks.yml", COMMIT)

    assert url.startswith(
        "https://api.github.com/repos/example/InfinityDB/actions/workflows/source-checks.yml/runs?"
    )
    assert f"head_sha={COMMIT}" in url
    assert "status=completed" in url
    assert "per_page=100" in url


def test_select_latest_run_requires_latest_completed_attempt_to_succeed() -> None:
    requirement = release_ci.REQUIRED_WORKFLOWS[0]
    payload = {
        "workflow_runs": [
            _run(
                requirement,
                conclusion="failure",
                run_id=102,
                run_number=21,
                updated_at="2026-10-06T06:00:00Z",
            ),
            _run(requirement, run_id=101, run_number=20),
        ]
    }

    with pytest.raises(release_ci.ReleaseEvidenceError, match="concluded 'failure'"):
        release_ci.select_latest_run(
            payload,
            requirement=requirement,
            commit_sha=COMMIT,
        )


def test_select_latest_run_ignores_other_commit_runs() -> None:
    requirement = release_ci.REQUIRED_WORKFLOWS[0]
    other_sha = "f" * 40
    payload = {
        "workflow_runs": [
            _run(
                requirement,
                conclusion="failure",
                run_id=102,
                updated_at="2026-10-06T06:00:00Z",
                head_sha=other_sha,
            ),
            _run(requirement, run_id=101),
        ]
    }

    evidence = release_ci.select_latest_run(
        payload,
        requirement=requirement,
        commit_sha=COMMIT,
    )

    assert evidence.run_id == 101
    assert evidence.conclusion == "success"
    assert evidence.head_sha == COMMIT


def test_collect_release_evidence_requires_every_configured_workflow(monkeypatch) -> None:
    requested: list[str] = []

    def fake_request(url: str, *, token: str | None) -> dict[str, object]:
        requested.append(url)
        assert token == "token"
        if "/jobs?" in url:
            return _core_job_payload(url, source_id=101, wheel_id=103, deploy_id=105)
        requirement = next(
            item for item in release_ci.REQUIRED_WORKFLOWS if item.filename in url
        )
        return {"workflow_runs": [_run(requirement, run_id=100 + len(requested))]}

    monkeypatch.setattr(release_ci, "_request_json", fake_request)

    evidence = release_ci.collect_release_evidence(REPOSITORY, COMMIT, token="token")

    assert evidence["schema_version"] == 1
    assert evidence["repository"] == REPOSITORY
    assert evidence["commit_sha"] == COMMIT
    workflows = evidence["workflows"]
    assert isinstance(workflows, list)
    assert [entry["workflow"] for entry in workflows] == [
        "Source checks",
        "Installed wheel smoke",
        "Deployment smoke test",
    ]
    assert len(requested) == 6
    assert evidence["workflows"][0]["source_validation"] == {"mode": "full"}


def test_collect_release_evidence_can_require_optional_full_asset_run(monkeypatch) -> None:
    requested: list[str] = []

    def fake_request(url: str, *, token: str | None) -> dict[str, object]:
        requested.append(url)
        if "/jobs?" in url:
            return _core_job_payload(url, source_id=101, wheel_id=103, deploy_id=105)
        requirements = release_ci.REQUIRED_WORKFLOWS + (release_ci.OPTIONAL_FULL_ASSET_WORKFLOW,)
        requirement = next(item for item in requirements if item.filename in url)
        return {"workflow_runs": [_run(requirement, run_id=100 + len(requested))]}

    monkeypatch.setattr(release_ci, "_request_json", fake_request)

    evidence = release_ci.collect_release_evidence(
        REPOSITORY,
        COMMIT,
        include_full_assets=True,
    )

    workflows = evidence["workflows"]
    assert isinstance(workflows, list)
    assert [entry["workflow"] for entry in workflows] == [
        "Source checks",
        "Installed wheel smoke",
        "Deployment smoke test",
        "Full-asset checks",
    ]
    assert len(requested) == 7


def _core_job_payload(
    url: str, *, source_id: int, wheel_id: int, deploy_id: int,
) -> dict[str, Any]:
    if url == release_ci.cross_browser_jobs_url(REPOSITORY, source_id):
        jobs = _source_jobs(source_id)
        return {"jobs": jobs, "total_count": len(jobs)}
    for run_id, name, step in (
        (wheel_id, "installed-wheel",
         "Build distributions and validate installed wheel outside checkout"),
        (deploy_id, "deployment-smoke", "Validate image and production startup"),
    ):
        if url == release_ci.cross_browser_jobs_url(REPOSITORY, run_id):
            return {"total_count": 1, "jobs": [{
                "name": name, "run_id": run_id, "status": "completed", "conclusion": "success",
                "steps": [
                    {"name": "Check out exact candidate", "conclusion": "success"},
                    {"name": step, "conclusion": "success"},
                ],
            }]}
    pytest.fail(f"Unexpected jobs request: {url}")


def _browser_jobs(run_id: int = 200) -> list[dict[str, object]]:
    return [
        {
            "id": 201 + index,
            "run_id": run_id,
            "name": name,
            "status": "completed",
            "conclusion": "success",
            "html_url": f"https://github.com/{REPOSITORY}/actions/jobs/{201 + index}",
        }
        for index, name in enumerate(release_ci.CROSS_BROWSER_JOBS)
    ]


def _source_jobs(run_id: int = 101, *, focused: bool = False):
    jobs = []
    for index, name in enumerate(release_ci.SOURCE_FULL_JOBS):
        if name in release_ci.SOURCE_PINNED_JOBS:
            step = (
                "Reuse validated determinism baseline"
                if focused else "Build canonical deterministic-output manifest"
            )
        elif name == "Cross-platform deterministic outputs":
            step = (
                "Reuse validated deterministic baseline"
                if focused else "Compare artifact hashes"
            )
        else:
            step = "Reuse validated Source baseline" if focused else "Run source checks"
        jobs.append({
            "id": 301 + index,
            "run_id": run_id,
            "name": name,
            "status": "completed",
            "conclusion": "success",
            "steps": [{"name": step, "conclusion": "success"}],
        })
    jobs.append({
        "id": 309,
        "run_id": run_id,
        "name": release_ci.SOURCE_FAST_JOB,
        "status": "completed",
        "conclusion": "success",
        "steps": [
            {"name": "Check out exact candidate", "conclusion": "success"},
            {
                "name": (
                    "Run changed tests with verified baseline"
                    if focused else "Run focused release checks before full matrix"
                ),
                "conclusion": "success",
            },
        ],
    })
    return jobs


def test_source_evidence_requires_full_matrix_or_proven_focused_run() -> None:
    full = _source_jobs()
    assert release_ci.verify_source_jobs(
        {"jobs": full, "total_count": len(full)}, run_id=101
    ) == {"mode": "full"}
    focused = _source_jobs(focused=True)
    assert release_ci.verify_source_jobs(
        {"jobs": focused, "total_count": len(focused)}, run_id=101
    ) == {"mode": "focused", "basis": "verified hosted baseline"}

    with pytest.raises(release_ci.ReleaseEvidenceError, match="focused tests"):
        missing_steps = [dict(job) for job in focused]
        missing_steps[-1]["steps"] = []
        release_ci.verify_source_jobs(
            {"jobs": missing_steps, "total_count": len(missing_steps)}, run_id=101
        )
    with pytest.raises(release_ci.ReleaseEvidenceError):
        broken = [*full[:-1], dict(full[-1], conclusion="failure")]
        release_ci.verify_source_jobs(
            {"jobs": broken, "total_count": len(broken)}, run_id=101
        )


def test_source_evidence_checks_every_pinned_determinism_job() -> None:
    jobs = _source_jobs()
    for name in release_ci.SOURCE_PINNED_JOBS:
        missing = [job for job in jobs if job["name"] != name]
        with pytest.raises(release_ci.ReleaseEvidenceError, match="missing"):
            release_ci.verify_source_jobs(
                {"jobs": missing, "total_count": len(missing)}, run_id=101
            )
        broken = [
            dict(job, steps=[]) if job["name"] == name else job
            for job in jobs
        ]
        with pytest.raises(release_ci.ReleaseEvidenceError, match="did not run checks"):
            release_ci.verify_source_jobs(
                {"jobs": broken, "total_count": len(broken)}, run_id=101
            )

    focused = _source_jobs(focused=True)
    broken_reuse = [
        dict(job, steps=[]) if job["name"] == release_ci.SOURCE_PINNED_JOBS[0] else job
        for job in focused
    ]
    with pytest.raises(release_ci.ReleaseEvidenceError, match="mixed full and reused"):
        release_ci.verify_source_jobs(
            {"jobs": broken_reuse, "total_count": len(broken_reuse)}, run_id=101
        )


def test_cross_browser_job_validation_fails_closed() -> None:
    jobs = _browser_jobs()
    expected = release_ci.verify_cross_browser_jobs(
        {"jobs": jobs, "total_count": 4}, run_id=200
    )
    assert [job["name"] for job in expected] == list(release_ci.CROSS_BROWSER_JOBS)

    for changed in (
        jobs[:-1],
        [*jobs[:-1], dict(jobs[-1], conclusion="failure")],
        [*jobs[:-1], dict(jobs[-1], conclusion="skipped")],
        [*jobs[:-1], dict(jobs[-1], status="in_progress")],
        [*jobs[:-1], dict(jobs[-1], name=jobs[0]["name"])],
        [*jobs[:-1], dict(jobs[-1], run_id=999)],
    ):
        with pytest.raises(release_ci.ReleaseEvidenceError):
            release_ci.verify_cross_browser_jobs(
                {"jobs": changed, "total_count": len(changed)}, run_id=200
            )
    with pytest.raises(release_ci.ReleaseEvidenceError, match="incomplete"):
        release_ci.verify_cross_browser_jobs(
            {"jobs": jobs, "total_count": 5}, run_id=200
        )


def test_collect_release_evidence_requires_cross_browser_job_matrix(monkeypatch) -> None:
    requested: list[str] = []
    requirements = release_ci.REQUIRED_WORKFLOWS + (release_ci.CROSS_BROWSER_WORKFLOW,)

    def fake_request(url: str, *, token: str | None) -> dict[str, object]:
        requested.append(url)
        if "/jobs?" in url:
            if url == release_ci.cross_browser_jobs_url(REPOSITORY, 200):
                return {"jobs": _browser_jobs(), "total_count": 4}
            return _core_job_payload(url, source_id=101, wheel_id=103, deploy_id=105)
        requirement = next(item for item in requirements if item.filename in url)
        return {
            "workflow_runs": [
                _run(requirement, run_id=200 if requirement == release_ci.CROSS_BROWSER_WORKFLOW
                     else 100 + len(requested))
            ],
        }

    monkeypatch.setattr(release_ci, "_request_json", fake_request)
    evidence = release_ci.collect_release_evidence(
        REPOSITORY, COMMIT, include_cross_browser=True
    )
    assert len(requested) == 8
    assert evidence["workflows"][0]["source_validation"] == {"mode": "full"}
    browser = evidence["workflows"][-1]
    assert browser["workflow"] == "Cross-browser compatibility"
    assert len(browser["jobs"]) == 4
    assert all(job["conclusion"] == "success" for job in browser["jobs"])


def test_v1_tag_message_requires_browser_matrix_evidence() -> None:
    workflows = []
    for index, requirement in enumerate(release_ci.REQUIRED_WORKFLOWS):
        workflows.append({
            "workflow": requirement.name,
            "run_number": index + 1,
            "run_attempt": 1,
            "conclusion": "success",
            "url": f"https://github.com/{REPOSITORY}/actions/runs/{index + 1}",
        })
    evidence = {"repository": REPOSITORY, "commit_sha": COMMIT, "workflows": workflows}
    assert "InfinityDB v1.1.0" in release_ci.render_tag_message("v1.1.0", evidence)
    with pytest.raises(release_ci.ReleaseEvidenceError, match="Cross-browser compatibility"):
        release_ci.render_tag_message("v1.0.0", evidence)

    browser = {
        "workflow": release_ci.CROSS_BROWSER_WORKFLOW.name,
        "run_id": 200,
        "run_number": 10,
        "run_attempt": 1,
        "conclusion": "success",
        "url": f"https://github.com/{REPOSITORY}/actions/runs/200",
        "jobs": release_ci.verify_cross_browser_jobs(
            {"jobs": _browser_jobs(), "total_count": 4}, run_id=200
        ),
    }
    evidence["workflows"].append(browser)
    assert "- Cross-browser compatibility: success" in release_ci.render_tag_message(
        "v1.0.0", evidence
    )
    assert "- Cross-browser compatibility: success" in release_ci.render_tag_message(
        "v1.1.0", evidence
    )
    browser["jobs"] = browser["jobs"][:-1]
    with pytest.raises(release_ci.ReleaseEvidenceError):
        release_ci.render_tag_message("v1.0.0", evidence)
    with pytest.raises(release_ci.ReleaseEvidenceError):
        release_ci.render_tag_message("v1.1.0", evidence)


def test_render_tag_message_records_run_identity_and_urls() -> None:
    workflows = []
    for index, requirement in enumerate(release_ci.REQUIRED_WORKFLOWS, start=1):
        workflows.append(
            release_ci.WorkflowRunEvidence(
                workflow=requirement.name,
                workflow_file=requirement.filename,
                run_id=100 + index,
                run_number=20 + index,
                run_attempt=1,
                event="push",
                conclusion="success",
                head_sha=COMMIT,
                head_branch="main",
                created_at="2026-10-06T04:50:00Z",
                updated_at="2026-10-06T05:00:00Z",
                url=f"https://github.com/{REPOSITORY}/actions/runs/{100 + index}",
            )
        )
    evidence = {
        "schema_version": 1,
        "repository": REPOSITORY,
        "commit_sha": COMMIT,
        "workflows": [asdict(workflow) for workflow in workflows],
    }

    message = release_ci.render_tag_message("v0.10.0", evidence)

    assert message.startswith("InfinityDB v0.10.0\n\nHosted CI evidence\n")
    assert f"Commit: {COMMIT}" in message
    assert "- Source checks: success (run 21, attempt 1)" in message
    assert f"https://github.com/{REPOSITORY}/actions/runs/101" in message
    assert "- Deployment smoke test: success (run 23, attempt 1)" in message


def test_main_writes_json_and_annotated_tag_message(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    workflows = []
    for index, requirement in enumerate(release_ci.REQUIRED_WORKFLOWS, start=1):
        workflows.append(
            {
                "workflow": requirement.name,
                "workflow_file": requirement.filename,
                "run_id": 100 + index,
                "run_number": 20 + index,
                "run_attempt": 1,
                "event": "push",
                "conclusion": "success",
                "head_sha": COMMIT,
                "head_branch": "main",
                "created_at": "2026-10-06T04:50:00Z",
                "updated_at": "2026-10-06T05:00:00Z",
                "url": f"https://github.com/{REPOSITORY}/actions/runs/{100 + index}",
            }
        )
    evidence = {
        "schema_version": 1,
        "repository": REPOSITORY,
        "commit_sha": COMMIT,
        "workflows": workflows,
    }
    monkeypatch.setattr(release_ci, "collect_release_evidence", lambda *args, **kwargs: evidence)
    monkeypatch.setattr(release_ci, "verify_release_metadata_for_tag", lambda tag, sha: None)
    json_output = tmp_path / "evidence.json"
    tag_output = tmp_path / "tag.txt"

    result = release_ci.main(
        [
            "--repository",
            REPOSITORY,
            "--commit",
            COMMIT,
            "--tag",
            "v0.10.0",
            "--json-output",
            str(json_output),
            "--tag-message-output",
            str(tag_output),
        ]
    )

    assert result == 0
    assert json.loads(json_output.read_text(encoding="utf-8")) == evidence
    assert tag_output.read_text(encoding="utf-8").startswith("InfinityDB v0.10.0\n")
    assert "3 required workflows" in capsys.readouterr().out


def test_check_only_verifies_candidate_without_writing_outputs(
    tmp_path: Path, monkeypatch, capsys,
) -> None:
    called = []

    def collect(repository, commit, **kwargs):
        called.append(("ci", repository, commit))
        return {"repository": repository, "commit_sha": commit, "workflows": []}

    monkeypatch.setattr(release_ci, "collect_release_evidence", collect)
    monkeypatch.setattr(
        release_ci, "render_tag_message", lambda *args: "candidate tag message"
    )
    monkeypatch.setattr(
        release_ci, "verify_release_metadata_for_tag",
        lambda tag, sha: called.append(("metadata", tag, sha)),
    )
    monkeypatch.chdir(tmp_path)
    result = release_ci.main([
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.2.0",
        "--check-only",
    ])
    assert result == 0
    assert called == [
        ("ci", REPOSITORY, COMMIT),
        ("metadata", "v1.2.0", COMMIT),
    ]
    assert not list(tmp_path.iterdir())
    assert "no files written" in capsys.readouterr().out


@pytest.mark.parametrize("occupied", ("evidence.json", "tag.txt"))
def test_main_refuses_existing_release_record_before_network(
    occupied: str, tmp_path: Path, monkeypatch, capsys,
) -> None:
    original = b"preserve accepted release evidence\n"
    target = tmp_path / occupied
    target.write_bytes(original)

    def unexpected_collect(*args, **kwargs):
        pytest.fail("Existing release evidence must be rejected before network calls")

    monkeypatch.setattr(release_ci, "collect_release_evidence", unexpected_collect)
    result = release_ci.main([
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.1.0",
        "--json-output", str(tmp_path / "evidence.json"),
        "--tag-message-output", str(tmp_path / "tag.txt"),
    ])

    assert result == 1
    assert "already exists" in capsys.readouterr().err
    assert target.read_bytes() == original
    other = "tag.txt" if occupied == "evidence.json" else "evidence.json"
    assert not (tmp_path / other).exists()


def test_main_refuses_same_output_path_before_network(
    tmp_path: Path, monkeypatch, capsys,
) -> None:
    def unexpected_collect(*args, **kwargs):
        pytest.fail("Duplicate release output paths must fail before network calls")

    monkeypatch.setattr(release_ci, "collect_release_evidence", unexpected_collect)
    target = tmp_path / "same.txt"
    result = release_ci.main([
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.1.0",
        "--json-output", str(target),
        "--tag-message-output", str(tmp_path / "nested" / ".." / "same.txt"),
    ])

    assert result == 1
    assert "different files" in capsys.readouterr().err
    assert not target.exists()


def test_release_output_collision_after_collection_does_not_publish(
    tmp_path: Path, monkeypatch, capsys,
) -> None:
    json_output = tmp_path / "release-ci.json"
    tag_output = tmp_path / "tag-message.txt"
    original = b"another writer arrived\n"

    def collect(*args, **kwargs):
        tag_output.write_bytes(original)
        return {"commit_sha": COMMIT}

    monkeypatch.setattr(release_ci, "collect_release_evidence", collect)
    monkeypatch.setattr(release_ci, "render_tag_message", lambda *args: "tag text")
    monkeypatch.setattr(release_ci, "verify_release_metadata_for_tag", lambda *args: None)
    result = release_ci.main([
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.1.0",
        "--json-output", str(json_output),
        "--tag-message-output", str(tag_output),
    ])

    assert result == 1
    assert "already exists" in capsys.readouterr().err
    assert tag_output.read_bytes() == original
    assert not json_output.exists()


def test_release_writer_uses_exclusive_creation(tmp_path: Path) -> None:
    target = tmp_path / "evidence.json"
    target.write_bytes(b"original\n")
    with pytest.raises(FileExistsError):
        release_ci._write_text(target, "replacement\n")
    assert target.read_bytes() == b"original\n"


def test_release_output_symlink_is_rejected_before_network(
    tmp_path: Path, monkeypatch, capsys,
) -> None:
    target = tmp_path / "evidence.json"
    monkeypatch.setattr(type(target), "is_symlink", lambda path: path == target)

    def unexpected_collect(*args, **kwargs):
        pytest.fail("Symlink output must fail before network calls")

    monkeypatch.setattr(release_ci, "collect_release_evidence", unexpected_collect)
    result = release_ci.main([
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.1.0",
        "--json-output", str(target),
        "--tag-message-output", str(tmp_path / "tag.txt"),
    ])

    assert result == 1
    assert "already exists" in capsys.readouterr().err
    assert not target.exists()
    assert not (tmp_path / "tag.txt").exists()


def test_v1_cli_automatically_requires_cross_browser(monkeypatch, tmp_path: Path, capsys) -> None:
    def fake_collect(*args, **kwargs):
        assert kwargs["include_cross_browser"] is True
        raise release_ci.ReleaseEvidenceError("Missing required Cross-browser compatibility")

    monkeypatch.setattr(release_ci, "collect_release_evidence", fake_collect)
    result = release_ci.main([
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.0.0",
        "--json-output", str(tmp_path / "evidence.json"),
        "--tag-message-output", str(tmp_path / "tag.txt"),
    ])
    assert result == 1
    assert "Cross-browser compatibility" in capsys.readouterr().err
    assert not (tmp_path / "evidence.json").exists()


def test_release_evidence_guard_checks_sha_metadata_and_tag_version(monkeypatch) -> None:
    monkeypatch.setattr(
        release_ci.subprocess, "run",
        lambda *args, **kwargs: CompletedProcess(args[0], 0, stdout=COMMIT + "\n"),
    )
    monkeypatch.setattr(
        release_ci, "check_repository", lambda: ["latest release is still Unreleased"]
    )
    with pytest.raises(release_ci.ReleaseEvidenceError, match="not finalized"):
        release_ci.verify_release_metadata_for_tag("v1.1.0", COMMIT)

    monkeypatch.setattr(release_ci, "check_repository", lambda: [])
    monkeypatch.setattr(
        release_ci.tomllib, "load",
        lambda stream: {"project": {"version": "1.1.0"}},
    )
    release_ci.verify_release_metadata_for_tag("v1.1.0", COMMIT)
    with pytest.raises(release_ci.ReleaseEvidenceError, match="does not match"):
        release_ci.verify_release_metadata_for_tag("v1.1.1", COMMIT)
    with pytest.raises(release_ci.ReleaseEvidenceError, match="HEAD does not match"):
        release_ci.verify_release_metadata_for_tag("v1.1.0", "f" * 40)


def test_v1_1_cli_browser_matrix_is_opt_in(monkeypatch, tmp_path: Path) -> None:
    requested: list[bool] = []

    def fake_collect(*args, **kwargs):
        requested.append(kwargs["include_cross_browser"])
        raise release_ci.ReleaseEvidenceError("sentinel")

    monkeypatch.setattr(release_ci, "collect_release_evidence", fake_collect)
    base_args = [
        "--repository", REPOSITORY, "--commit", COMMIT, "--tag", "v1.1.0",
        "--json-output", str(tmp_path / "evidence.json"),
        "--tag-message-output", str(tmp_path / "tag.txt"),
    ]
    assert release_ci.main(base_args) == 1
    assert release_ci.main([*base_args, "--include-cross-browser"]) == 1
    assert requested == [False, True]


FINAL = "f" * 40
TREE = "a" * 40


def _merged_pr() -> dict:
    return {
        "number": 42, "state": "closed", "merged_at": "2026-11-25T20:00:00Z",
        "merge_commit_sha": FINAL,
        "base": {"ref": "main", "repo": {"full_name": REPOSITORY}},
        "head": {"sha": COMMIT, "repo": {"full_name": REPOSITORY}},
    }


def _mock_merge_api(monkeypatch, *, problem: str = "") -> None:
    pr = _merged_pr()
    if problem == "different-pr":
        pr["merge_commit_sha"] = "b" * 40
    elif problem == "fork":
        pr["head"]["repo"]["full_name"] = "other/InfinityDB"
    elif problem == "unmerged":
        pr["merged_at"] = None
    elif problem == "wrong-base":
        pr["base"]["ref"] = "other"

    def fake_payload(url, *, token):
        assert url.endswith(f"/commits/{FINAL}/pulls?per_page=100")
        # Regression: API 2026-03-10 can omit the merge SHA in this response.
        association = {"number": 42, "merge_commit_sha": None}
        if problem == "missing-number":
            return [{}]
        if problem == "invalid-number":
            return [{"number": 0}]
        if problem == "duplicate-association":
            return [association, association]
        if problem == "ambiguous":
            return [association, {"number": 43}]
        return [association]

    def fake_json(url, *, token, api_version=release_ci.GITHUB_API_VERSION):
        if "/pulls/" in url:
            assert api_version == "2022-11-28"
            number = int(url.rsplit("/", 1)[-1])
            assert number in (42, 43)
            return dict(pr, number=99 if problem == "wrong-detail-number" else number)
        if "/git/commits/" in url:
            sha = url.rsplit("/", 1)[-1]
            return {"sha": sha, "tree": {
                "sha": "b" * 40 if sha == FINAL and problem == "tree" else TREE,
            }}
        if "/jobs?" in url:
            payload = _core_job_payload(url, source_id=101, wheel_id=103, deploy_id=105)
            if problem == "smoke-reused" and "/103/" in url:
                payload["jobs"][0]["steps"] = []
            if problem == "checkout" and "/105/" in url:
                payload["jobs"][0]["steps"][0]["conclusion"] = "skipped"
            return payload
        assert f"head_sha={COMMIT}" in url
        index, requirement = next(
            (index, requirement)
            for index, requirement in enumerate(release_ci.REQUIRED_WORKFLOWS)
            if requirement.filename in url
        )
        if problem == "missing" and index == 2:
            return {"workflow_runs": []}
        run = _run(
            requirement, run_id=101 + 2 * index,
            conclusion="failure" if index == 1 and problem == "failed" else "success",
        )
        run["event"] = "push" if problem == "wrong-event" else "pull_request"
        return {"workflow_runs": [run]}

    monkeypatch.setattr(release_ci, "_request_payload", fake_payload)
    monkeypatch.setattr(release_ci, "_request_json", fake_json)


def test_identical_merge_records_actual_candidate_workflow_shas(monkeypatch) -> None:
    _mock_merge_api(monkeypatch)
    evidence = release_ci.collect_identical_merge_evidence(
        REPOSITORY, FINAL, candidate_sha=COMMIT,
    )
    assert evidence["commit_sha"] == FINAL
    assert evidence["identical_merge"] == {
        "candidate_sha": COMMIT, "final_sha": FINAL, "tree_sha": TREE, "pull_request": 42,
    }
    assert all(run["head_sha"] == COMMIT for run in evidence["workflows"])
    message = release_ci.render_tag_message("v1.2.2", evidence)
    assert f"Commit: {FINAL}" in message
    assert f"Validated candidate: {COMMIT}" in message
    assert f"Shared Git tree: {TREE}" in message
    assert message.count(f"Validated SHA: {COMMIT}") == 3
    evidence["workflows"][0]["head_sha"] = FINAL
    with pytest.raises(release_ci.ReleaseEvidenceError, match="does not match candidate"):
        release_ci.render_tag_message("v1.2.2", evidence)


@pytest.mark.parametrize("problem", [
    "different-pr", "fork", "unmerged", "wrong-base", "ambiguous", "tree",
    "missing-number", "invalid-number", "duplicate-association", "wrong-detail-number",
    "missing", "failed", "wrong-event", "checkout", "smoke-reused",
])
def test_identical_merge_rejects_unverified_evidence(monkeypatch, problem) -> None:
    _mock_merge_api(monkeypatch, problem=problem)
    with pytest.raises(release_ci.ReleaseEvidenceError):
        release_ci.collect_identical_merge_evidence(REPOSITORY, FINAL, candidate_sha=COMMIT)


def test_identical_merge_requires_approved_candidate(monkeypatch) -> None:
    _mock_merge_api(monkeypatch)
    with pytest.raises(release_ci.ReleaseEvidenceError, match="Approved candidate"):
        release_ci.collect_identical_merge_evidence(
            REPOSITORY, FINAL, candidate_sha="c" * 40,
        )


@pytest.mark.parametrize("problem", ["", "tree", "missing", "failed"])
def test_main_push_reuse_guard_falls_back_to_fresh_checks(
    monkeypatch, tmp_path, problem,
) -> None:
    _mock_merge_api(monkeypatch, problem=problem)
    output = tmp_path / "github-output"
    assert identical_merge.main([
        "--repository", REPOSITORY, "--commit", FINAL, "--github-output", str(output),
    ]) == 0
    assert output.read_text(encoding="utf-8") == (
        "reuse=false\n" if problem else "reuse=true\n"
    )


def test_main_reuse_acknowledgments_are_not_fresh_source_or_smoke_evidence() -> None:
    jobs = _source_jobs(focused=True)
    jobs[-1]["steps"] = [{"name": "Verify identical merged PR evidence", "conclusion": "success"}]
    with pytest.raises(release_ci.ReusedReleaseEvidence, match="Source reused"):
        release_ci.verify_source_jobs({"jobs": jobs, "total_count": len(jobs)}, run_id=101)
    requirement = release_ci.REQUIRED_WORKFLOWS[1]
    evidence = release_ci.select_latest_run(
        {"workflow_runs": [_run(requirement, run_id=103)]},
        requirement=requirement, commit_sha=COMMIT,
    )
    payload = _core_job_payload(
        release_ci.cross_browser_jobs_url(REPOSITORY, 103),
        source_id=101, wheel_id=103, deploy_id=105,
    )
    payload["jobs"][0]["steps"] = [
        {"name": "Verify identical merged PR evidence", "conclusion": "success"}
    ]
    with pytest.raises(release_ci.ReusedReleaseEvidence, match="reused merged PR"):
        release_ci.verify_smoke_job(payload, evidence, require_pr_candidate=False)


def test_identical_merge_cli_validates_metadata_on_final_sha(monkeypatch, tmp_path) -> None:
    _mock_merge_api(monkeypatch)
    checked = []
    monkeypatch.setattr(
        release_ci, "verify_release_metadata_for_tag", lambda tag, sha: checked.append((tag, sha)),
    )
    json_output = tmp_path / "evidence.json"
    tag_output = tmp_path / "tag.txt"
    assert release_ci.main([
        "--repository", REPOSITORY, "--commit", FINAL, "--candidate", COMMIT,
        "--tag", "v1.2.2", "--json-output", str(json_output),
        "--tag-message-output", str(tag_output),
    ]) == 0
    assert checked == [("v1.2.2", FINAL)]
    assert json.loads(json_output.read_text(encoding="utf-8"))["commit_sha"] == FINAL
    assert f"Validated candidate: {COMMIT}" in tag_output.read_text(encoding="utf-8")


def test_main_rejects_invalid_release_commit_without_traceback(capsys) -> None:
    result = release_ci.main(
        [
            "--repository",
            REPOSITORY,
            "--commit",
            "not-a-sha",
            "--tag",
            "v0.10.0",
            "--json-output",
            "reports/evidence.json",
            "--tag-message-output",
            "reports/tag.txt",
        ]
    )

    assert result == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "full 40-character Git SHA" in captured.err
    assert "Traceback" not in captured.err
