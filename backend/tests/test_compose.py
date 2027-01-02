"""What compose.yaml passes to the API, as Docker Compose itself works it out."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app.config import Settings

PROJECT = Path(__file__).parents[2]


def test_an_older_env_file_does_not_stop_changes_from_the_frontend(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shutil.copy(PROJECT / "compose.yaml", tmp_path)
    settings = (PROJECT / ".env.example").read_text(encoding="utf-8")
    # Every .env file made before the frontend existed has this line.
    (tmp_path / ".env").write_text(f"{settings}\nALLOWED_ORIGINS=http://localhost:8000\n")

    result = subprocess.run(
        ["docker", "compose", "config", "--format", "json"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    allowed = json.loads(result.stdout)["services"]["api"]["environment"]["ALLOWED_ORIGINS"]
    monkeypatch.setenv("ALLOWED_ORIGINS", allowed)
    assert Settings().allowed_origins == ["http://localhost:8000", "http://localhost:5173"]
