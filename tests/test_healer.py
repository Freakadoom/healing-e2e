from pathlib import Path

from healing_e2e.healer import Healer
from healing_e2e.llm import LLMClient
from healing_e2e.runner import TestRunner
from healing_e2e.server import LOCAL_URL, LocalSite

EXPECTED_ATTEMPTS = 2


def _make_healer(tmp_path: Path) -> Healer:
    return Healer(
        llm=LLMClient(api_key=""),
        runner=TestRunner(test_path=tmp_path / "test_generated.py"),
        runs_dir=tmp_path / "runs",
    )


def test_healer_fixes_fallback_test_on_second_attempt(tmp_path: Path) -> None:
    healer = _make_healer(tmp_path)

    with LocalSite() as site:
        ok = healer.heal_and_run(site.base_url, "check title", max_attempts=3)

    assert ok is True
    assert healer.attempts_used == EXPECTED_ATTEMPTS
    run_dirs = list((tmp_path / "runs").iterdir())
    assert len(run_dirs) == 1
    files = {p.name for p in run_dirs[0].iterdir()}
    assert files == {"attempt_1.py", "attempt_1.log", "attempt_2.py", "attempt_2.log"}


def test_healer_local_sentinel_starts_fixture_server(tmp_path: Path) -> None:
    healer = _make_healer(tmp_path)

    ok = healer.heal_and_run(LOCAL_URL, "check title", max_attempts=3)

    assert ok is True
    assert healer.attempts_used == EXPECTED_ATTEMPTS
