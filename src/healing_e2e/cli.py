import subprocess
import sys
from pathlib import Path

import typer

from healing_e2e.llm import generate_test

app = typer.Typer()


@app.callback()
def main() -> None:
    """healing-e2e: generate and run Playwright tests."""


@app.command()
def run(url: str, scenario: str) -> None:
    """Generate a Playwright test for URL and run it once via pytest."""
    code = generate_test(f"{scenario}. URL: {url}")
    test_path = Path("tests/test_generated.py")
    test_path.parent.mkdir(exist_ok=True)
    test_path.write_text(code, encoding="utf-8")
    typer.echo(f"Test saved to {test_path}")
    result = subprocess.run([sys.executable, "-m", "pytest", str(test_path), "-q"])
    raise typer.Exit(code=result.returncode)


if __name__ == "__main__":
    app()
