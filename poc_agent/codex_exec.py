"""Thin wrapper for calling `codex exec` as a subprocess."""

from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass


@dataclass
class CodexConfig:
    cmd: str
    timeout_s: int
    dry_run: bool


class CodexExecError(RuntimeError):
    pass


class CodexRunner:
    def __init__(self, config: CodexConfig) -> None:
        self._config = config

    @property
    def dry_run(self) -> bool:
        return self._config.dry_run

    def run(self, prompt: str) -> str:
        if self._config.dry_run:
            return ""

        cmd = shlex.split(self._config.cmd)
        if not cmd:
            raise CodexExecError("Codex command is empty.")

        use_stdin = True
        if "{prompt}" in cmd:
            cmd = [prompt if part == "{prompt}" else part for part in cmd]
            use_stdin = False

        try:
            completed = subprocess.run(
                cmd,
                input=prompt if use_stdin else None,
                text=True,
                capture_output=True,
                timeout=self._config.timeout_s,
                check=False,
            )
        except FileNotFoundError as exc:
            raise CodexExecError(
                "Codex command not found. Set CODEX_EXEC_CMD or --codex-cmd."
            ) from exc

        if completed.returncode != 0:
            stderr = (completed.stderr or "").strip()
            raise CodexExecError(
                f"Codex command failed (exit {completed.returncode}): {stderr}"
            )

        stdout = (completed.stdout or "").strip()
        if not stdout:
            raise CodexExecError("Codex returned empty output.")
        return stdout


def resolve_codex_cmd(cli_value: str | None) -> str:
    if cli_value:
        return cli_value
    env = os.environ.get("CODEX_EXEC_CMD")
    if env:
        return env
    return "codex exec --stdin"
