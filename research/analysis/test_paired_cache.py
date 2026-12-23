"""Offline checks for the synthetic tasks and reporting. Never call the provider."""

import json

import pytest

from research.analysis.paired_cache import PROJECTS, correct, scenarios
from research.analysis.paired_report import render, totals


@pytest.mark.parametrize("project", PROJECTS)
def test_oracles(project):
    files, tasks = scenarios(project)
    assert len(tasks) == 50
    assert tasks[:24] == tasks[24:48]
    assert len({q for _, q, _ in tasks}) == 24
    for kind, _, expected in tasks:
        if kind == "edit":
            staged = {"limits.json": json.dumps(expected).encode()}
            assert correct(expected, "", staged)
            assert not correct(expected, "", {**staged, "other.json": b"{}"})
            assert not correct(expected, "", {"limits.json": b"invalid"})
            assert not correct(expected, "", {})
            assert sum(expected[k] != v for k, v in files["limits.json"].items()) == 1
        else:
            assert correct(expected, expected + "\n", {})
            assert not correct(expected, "wrong", {})
            assert not correct(expected, expected, {"other.json": b"{}"})


def pair(project="shipping", step=1):
    sample = dict(
        status="completed",
        input=80,
        output=20,
        requests=2,
        tools=1,
        ms=1000,
        correct=True,
        advised=0,
        cached=60,
    )
    return dict(
        project=project,
        task="lookup",
        model="small",
        cli="fixture",
        step=step,
        matched=True,
        status="completed",
        entries=1,
        off=sample,
        verified={**sample, "input": 100, "correct": False},
    )


def test_report_keeps_wrong_answers_and_resets_at_project_boundary():
    rows = [pair(), pair(step=2), pair("media")]
    report = render(rows)
    assert "300 / 360" in report and "3 / 0" in report
    assert "shipping | 2 | lookup | -20 | -40" in report
    assert "media | 1 | lookup | -20 | -20" in report
    assert totals(rows, "off")["cached"] == 180


def test_report_rejects_incomplete_and_mixed_measurements():
    for row in [pair(step=2), {**pair(), "matched": False}, {**pair(), "status": "failed"}]:
        with pytest.raises(ValueError):
            render([row])
    row = pair()
    row["verified"]["input"] = None
    with pytest.raises(ValueError):
        render([row])
    row = pair()
    row["off"]["advised"] = 1
    with pytest.raises(ValueError):
        render([row])


def test_failed_tail_is_reported_without_inventing_a_saving():
    failed = pair(step=2)
    failed.update(status="failed", matched=False)
    failed["verified"].update(status="failed", input=None, output=None)
    report = render([pair(), failed])
    assert "100 / 120" in report and "failed" in report and "off 100 token" in report
    with pytest.raises(ValueError):
        render([pair(), failed, pair(step=3)])


def test_provider_reuse_needs_known_measurements_and_one_policy():
    row = pair()
    row["policy"] = "prefix-v1"
    row["verified"].update(provider=[[1, 600, 60], [0, 0, 0]], advised=1)
    assert "| Có | 100 | 60 | 60.00% | 40 | 1 / 1 |" in render([row])
    row["verified"]["cached"] = None
    row["verified"]["provider"][0][2] = None
    assert "| Có | 100 | — | — | — | — |" in render([row])
    with pytest.raises(ValueError, match="MIXED_CACHE_POLICIES"):
        render([row, pair(step=2)])
