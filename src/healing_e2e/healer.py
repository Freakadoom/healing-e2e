from datetime import datetime
from pathlib import Path

from healing_e2e.llm import FallbackGenerator, LLMClient
from healing_e2e.runner import TestRunner
from healing_e2e.schemas import HealResult

DEFAULT_RUNS_DIR = Path("runs")
DEFAULT_MAX_ATTEMPTS = 3


class Healer:
    def __init__(
        self,
        llm: LLMClient | FallbackGenerator,
        runner: TestRunner,
        runs_dir: Path = DEFAULT_RUNS_DIR,
        error_tail_chars: int = 4000,
    ) -> None:
        self.llm = llm
        self.runner = runner
        self.runs_dir = runs_dir
        self.error_tail_chars = error_tail_chars

    def heal_and_run(
        self,
        url: str,
        scenario: str,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    ) -> HealResult:
        run_dir = self.runs_dir / datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        last_error: str | None = None
        for attempt in range(1, max_attempts + 1):
            code = self.llm.generate_test(scenario, url, last_error=last_error)
            self.runner.write_test(code)
            (run_dir / f"attempt_{attempt}.py").write_text(code, encoding="utf-8")
            ok, output = self.runner.run(run_dir / f"attempt_{attempt}.log")
            if ok:
                return HealResult(ok=True, attempts_used=attempt, run_dir=run_dir)
            last_error = output[-self.error_tail_chars :]
        return HealResult(ok=False, attempts_used=max_attempts, run_dir=run_dir)
