from pathlib import Path

import typer

from healing_e2e import config
from healing_e2e.healer import DEFAULT_MAX_ATTEMPTS, DEFAULT_RUNS_DIR, Healer
from healing_e2e.llm import FallbackGenerator, LLMClient
from healing_e2e.runner import TestRunner
from healing_e2e.server import LOCAL_URL, LocalSite

app = typer.Typer()


@app.callback()
def main() -> None:
    """healing-e2e: generate, run and self-heal Playwright tests."""


@app.command()
def run(
    url: str,
    scenario: str,
    max_attempts: int = typer.Option(
        DEFAULT_MAX_ATTEMPTS, "--max-attempts", help="Max generate-run attempts."
    ),
    runs_dir: Path = typer.Option(
        DEFAULT_RUNS_DIR, "--runs-dir", help="Directory for run artifacts."
    ),
) -> None:
    """Generate a Playwright test for URL, run it and heal on failure.

    Pass 'local' as URL to serve the bundled fixture site on 127.0.0.1.
    """
    generator = LLMClient() if config.LLM_API_KEY else FallbackGenerator()
    healer = Healer(llm=generator, runner=TestRunner(), runs_dir=runs_dir)
    if url == LOCAL_URL:
        with LocalSite() as site:
            result = healer.heal_and_run(site.base_url, scenario, max_attempts=max_attempts)
    else:
        result = healer.heal_and_run(url, scenario, max_attempts=max_attempts)
    if result.ok:
        typer.echo(f"Test passed on attempt {result.attempts_used}")
        raise typer.Exit(code=0)
    typer.echo(f"Test failed after {max_attempts} attempts")
    raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
