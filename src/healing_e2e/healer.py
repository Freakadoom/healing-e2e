from datetime import datetime
from pathlib import Path

from healing_e2e.llm import LLMClient
from healing_e2e.runner import TestRunner
from healing_e2e.server import LOCAL_URL, LocalSite


class Healer:
    def __init__(
        self,
        llm: LLMClient,
        runner: TestRunner,
        runs_dir: Path = Path("runs"),
    ) -> None:
        self.llm = llm
        self.runner = runner
        self.runs_dir = runs_dir
        self.attempts_used = 0

    def heal_and_run(self, url: str, scenario: str, max_attempts: int = 3) -> bool:
        if url == LOCAL_URL:
            with LocalSite() as site:
                return self._heal_loop(site.base_url, scenario, max_attempts)
        return self._heal_loop(url, scenario, max_attempts)

    def _heal_loop(self, url: str, scenario: str, max_attempts: int) -> bool:
        run_dir = self.runs_dir / datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=True)
        full_scenario = f"{scenario}. URL: {url}"
        last_error: str | None = None
        for attempt in range(1, max_attempts + 1):
            self.attempts_used = attempt
            code = self.llm.generate_test(full_scenario, last_error=last_error)
            self.runner.test_path.parent.mkdir(parents=True, exist_ok=True)
            self.runner.test_path.write_text(code, encoding="utf-8")
            (run_dir / f"attempt_{attempt}.py").write_text(code, encoding="utf-8")
            ok, output = self.runner.run(run_dir, attempt)
            if ok:
                return True
            last_error = output[-4000:]
        return False
