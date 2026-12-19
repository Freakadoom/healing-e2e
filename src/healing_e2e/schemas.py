from pathlib import Path

from pydantic import BaseModel


class GeneratedTest(BaseModel):
    code: str


class HealResult(BaseModel):
    ok: bool
    attempts_used: int
    run_dir: Path
