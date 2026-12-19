from pathlib import Path

import pytest
from typer.testing import CliRunner

from healing_e2e import config
from healing_e2e.cli import app
from healing_e2e.healer import Healer
from healing_e2e.llm import FallbackGenerator
from healing_e2e.runner import TestRunner
from healing_e2e.server import LocalSite

EXPECTED_ATTEMPTS = 2


def _make_healer(tmp_path: Path) -> Healer:
    return Healer(
        llm=FallbackGenerator(),
        runner=TestRunner(test_path=tmp_path / "test_generated.py"),
        runs_dir=tmp_path / "runs",
    )


def test_healer_fixes_fallback_test_on_second_attempt(tmp_path: Path) -> None:
    healer = _make_healer(tmp_path)

    with LocalSite() as site:
        result = healer.heal_and_run(site.base_url, "check title", max_attempts=3)

    assert result.ok is True
    assert result.attempts_used == EXPECTED_ATTEMPTS
    assert result.run_dir.parent == tmp_path / "runs"
    files = {p.name for p in result.run_dir.iterdir()}
    assert files == {"attempt_1.py", "attempt_1.log", "attempt_2.py", "attempt_2.log"}


def test_cli_local_sentinel_heals_on_second_attempt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    cli_runner = CliRunner()
    result = cli_runner.invoke(app, ["run", "local", "check title", "--max-attempts", "3"])

    assert result.exit_code == 0
    assert f"Test passed on attempt {EXPECTED_ATTEMPTS}" in result.output
