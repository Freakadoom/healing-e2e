import subprocess
import sys
from pathlib import Path


class TestRunner:
    # pytest collects classes named Test*; this is a service, not a test.
    __test__ = False

    def __init__(self, test_path: Path = Path("tests/test_generated.py")) -> None:
        self.test_path = test_path

    def write_test(self, code: str) -> None:
        self.test_path.parent.mkdir(parents=True, exist_ok=True)
        self.test_path.write_text(code, encoding="utf-8")

    def run(self, log_path: Path) -> tuple[bool, str]:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", str(self.test_path), "-q"],
            capture_output=True,
            text=True,
            check=False,
        )
        output = result.stdout + result.stderr
        log_path.write_text(output, encoding="utf-8")
        return result.returncode == 0, output
