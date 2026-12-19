from pathlib import Path

import typer

from healing_e2e.healer import Healer
from healing_e2e.llm import LLMClient
from healing_e2e.runner import TestRunner

app = typer.Typer()


@app.callback()
def main() -> None:
    """healing-e2e: generate, run and self-heal Playwright tests."""


@app.command()
def run(
    url: str,
    scenario: str,
    max_attempts: int = typer.Option(3, "--max-attempts", help="Max generate-run attempts."),
    runs_dir: Path = typer.Option(Path("runs"), "--runs-dir", help="Directory for run artifacts."),
) -> None:
    """Generate a Playwright test for URL, run it and heal on failure.

    Pass 'local' as URL to serve the bundled fixture site on 127.0.0.1.
    """
    healer = Healer(llm=LLMClient(), runner=TestRunner(), runs_dir=runs_dir)
    ok = healer.heal_and_run(url, scenario, max_attempts=max_attempts)
    if ok:
        typer.echo(f"Test passed on attempt {healer.attempts_used}")
        raise typer.Exit(code=0)
    typer.echo(f"Test failed after {max_attempts} attempts")
    raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
