from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


EXTENSION = (
    Path(__file__).parents[1]
    / ".github"
    / "extensions"
    / "agent-learner"
    / "extension.mjs"
)


def test_copilot_extension_registers_learning_tools() -> None:
    text = EXTENSION.read_text()

    assert "agent_learner_learn" in text
    assert "agent_learner_recall" in text
    assert "spawn(resolved.command, childArgs" in text
    assert "onUserPromptSubmitted" in text


def test_copilot_extension_has_valid_javascript_syntax() -> None:
    if shutil.which("node") is None:
        pytest.skip("node is not installed")

    result = subprocess.run(
        ["node", "--check", str(EXTENSION)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
