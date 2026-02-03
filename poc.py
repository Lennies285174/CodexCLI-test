#!/usr/bin/env python3
"""PoC agent orchestrator using codex exec as a local subprocess."""

from __future__ import annotations

import argparse
import os
import subprocess
import re
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Tuple

from poc_agent.codex_exec import CodexConfig, CodexExecError, CodexRunner, resolve_codex_cmd
from poc_agent.models import FileSpec, LeadResult, Plan, RunArtifacts, Task, WorkerResult
from poc_agent.prompts import LEAD_SYSTEM, LEAD_USER_TEMPLATE, WORKER_SYSTEMS, WORKER_SYSTEM_SUFFIX, WORKER_USER_TEMPLATE
from poc_agent.utils import JsonExtractError, extract_json, pretty_json


@dataclass
class CommandResult:
    command: List[str]
    returncode: int
    stdout: str
    stderr: str

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex agent PoC orchestrator")
    parser.add_argument("--feature", required=True, help="Feature description")
    parser.add_argument("--out-dir", default="runs", help="Output root directory")
    parser.add_argument("--codex-cmd", default=None, help="Override codex exec command")
    parser.add_argument("--timeout", type=int, default=120, help="Codex exec timeout (seconds)")
    parser.add_argument("--dry-run", action="store_true", help="Skip codex exec and use fallback stubs")
    parser.add_argument("--show-prompts", action="store_true", help="Print prompts to stdout")
    parser.add_argument("--max-tasks", type=int, default=20, help="Safety cap for total tasks including handoffs")
    parser.add_argument("--skip-tests", action="store_true", help="Skip running tests after tasks")
    parser.add_argument("--test-timeout", type=int, default=600, help="Test command timeout (seconds)")
    return parser.parse_args()


def prepare_run(out_root: str, feature: str) -> RunArtifacts:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path(out_root) / timestamp
    workspace_dir = run_dir / "workspace"
    task_raw_dir = run_dir / "task_raw"
    prompts_dir = run_dir / "prompts"
    handoff_dir = run_dir / "handoff"
    agent_log_path = run_dir / "agent_log.md"
    tests_dir = run_dir / "tests"

    run_dir.mkdir(parents=True, exist_ok=True)
    workspace_dir.mkdir(parents=True, exist_ok=True)
    task_raw_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir.mkdir(parents=True, exist_ok=True)
    handoff_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)

    input_path = run_dir / "input.txt"
    input_path.write_text(feature, encoding="utf-8")
    Path(agent_log_path).write_text("time | role | task | status | message\n", encoding="utf-8")

    return RunArtifacts(
        run_dir=str(run_dir),
        workspace_dir=str(workspace_dir),
        plan_path=str(run_dir / "plan.json"),
        report_path=str(run_dir / "report.md"),
        lead_raw_path=str(run_dir / "lead_raw.txt"),
        task_raw_dir=str(task_raw_dir),
        prompts_dir=str(prompts_dir),
        handoff_dir=str(handoff_dir),
        agent_log_path=str(agent_log_path),
        tests_dir=str(tests_dir),
        input_path=str(input_path),
        generated_files={},
    )


def safe_rel_path(path: str) -> Path:
    if os.path.isabs(path):
        raise ValueError(f"Absolute paths are not allowed: {path}")
    pure = Path(path)
    if ".." in pure.parts:
        raise ValueError(f"Parent traversal is not allowed: {path}")
    return pure


def log_agent(log_path: str, role: str, task_id: str, status: str, message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"{timestamp} | {role} | {task_id} | {status} | {message}\n"
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    with Path(log_path).open("a", encoding="utf-8") as handle:
        handle.write(line)


def normalize_role(value: str) -> str:
    role = value.strip().lower()
    role = role.replace("-", "_").replace(" ", "_")
    mapping = {
        "backend_developer": "backend",
        "backend_dev": "backend",
        "frontend_developer": "frontend",
        "frontend_dev": "frontend",
        "unit_test": "unit_tester",
        "unit_tests": "unit_tester",
        "unit": "unit_tester",
        "integration": "integration_tester",
        "integration_test": "integration_tester",
        "integration_tests": "integration_tester",
        "e2e": "e2e_tester",
        "e2e_test": "e2e_tester",
        "e2e_tests": "e2e_tester",
        "docs": "documentation",
        "documentation_writer": "documentation",
        "doc_writer": "documentation",
    }
    return mapping.get(role, role or "backend")


def run_command(command: List[str], cwd: str, timeout_s: int) -> CommandResult:
    try:
        env = os.environ.copy()
        env.pop("VIRTUAL_ENV", None)
        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            timeout=timeout_s,
            check=False,
            env=env,
        )
        return CommandResult(
            command=command,
            returncode=completed.returncode,
            stdout=completed.stdout or "",
            stderr=completed.stderr or "",
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        return CommandResult(
            command=command,
            returncode=124,
            stdout=stdout,
            stderr=f"{stderr}\nCommand timed out after {timeout_s}s.",
        )


def append_test_log(log_path: Path, header: str, result: CommandResult) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    content = [
        header,
        f"$ {' '.join(result.command)}",
        f"exit: {result.returncode}",
        "--- stdout ---",
        result.stdout.strip(),
        "--- stderr ---",
        result.stderr.strip(),
        "",
    ]
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(content))


def detect_missing_deps(output: str) -> List[str]:
    patterns = [
        r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]",
        r"No module named ['\"]([^'\"]+)['\"]",
        r"requires the ([A-Za-z0-9_.-]+) package to be installed",
        r"Failed to spawn: [`'\"]([^`'\"]+)[`'\"]",
    ]
    found: List[str] = []
    for pattern in patterns:
        for match in re.findall(pattern, output):
            if match not in found:
                found.append(match)
    return found


def summarize_failure(output: str, limit: int = 800) -> str:
    text = output.strip()
    if len(text) <= limit:
        return text
    return text[:limit] + "...(truncated)"


def run_lead(feature: str, runner: CodexRunner, artifacts: RunArtifacts, show_prompts: bool) -> LeadResult:
    prompt = LEAD_SYSTEM + "\n" + LEAD_USER_TEMPLATE.format(feature=feature)
    lead_prompt_path = Path(artifacts.prompts_dir) / "lead.txt"
    lead_prompt_path.write_text(prompt, encoding="utf-8")
    if show_prompts:
        print("\n=== LEAD PROMPT ===\n")
        print(prompt)

    if runner.dry_run:
        tasks = fallback_plan(feature)
        plan = Plan(feature=feature, tasks=tasks)
        raw = pretty_json({"tasks": [task.__dict__ for task in tasks]})
        Path(artifacts.lead_raw_path).write_text(raw, encoding="utf-8")
        Path(artifacts.plan_path).write_text(raw, encoding="utf-8")
        return LeadResult(plan=plan, raw_output=raw)

    output = runner.run(prompt)
    Path(artifacts.lead_raw_path).write_text(output, encoding="utf-8")
    data = extract_json(output)
    tasks = []
    for item in data.get("tasks", []):
        role = normalize_role(str(item.get("role", "")).strip())
        tasks.append(
            Task(
                id=str(item.get("id", "")),
                role=role,
                title=str(item.get("title", "")),
                description=str(item.get("description", "")),
                acceptance=str(item.get("acceptance", "")),
            )
        )
    plan = Plan(feature=feature, tasks=tasks)
    Path(artifacts.plan_path).write_text(pretty_json(data), encoding="utf-8")
    return LeadResult(plan=plan, raw_output=output)


def run_worker(
    feature: str,
    task: Task,
    runner: CodexRunner,
    files: Dict[str, str],
    artifacts: RunArtifacts,
    show_prompts: bool,
) -> WorkerResult:
    handoff_data = build_handoff(feature, task, files, artifacts)
    handoff_blob = pretty_json(handoff_data)
    system = WORKER_SYSTEMS.get(task.role, "You are Codex Worker.")
    prompt = system + "\n" + WORKER_SYSTEM_SUFFIX + "\n" + WORKER_USER_TEMPLATE.format(
        feature=feature,
        id=task.id,
        title=task.title,
        description=task.description,
        acceptance=task.acceptance,
        handoff_blob=handoff_blob,
    )
    prompt_path = Path(artifacts.prompts_dir) / f"{task.id}.txt"
    prompt_path.write_text(prompt, encoding="utf-8")

    if show_prompts:
        print(f"\n=== WORKER PROMPT {task.id} ===\n")
        print(prompt)

    if runner.dry_run:
        filespecs, notes = fallback_worker(feature, task, files)
        raw = pretty_json({"files": [fs.__dict__ for fs in filespecs], "notes": notes, "handoff": []})
        raw_path = Path(artifacts.task_raw_dir) / f"{task.id}.txt"
        raw_path.write_text(raw, encoding="utf-8")
        return WorkerResult(files=filespecs, notes=notes, handoff=[], raw_output=raw)

    output = runner.run(prompt)
    raw_path = Path(artifacts.task_raw_dir) / f"{task.id}.txt"
    raw_path.write_text(output, encoding="utf-8")
    data = extract_json(output)
    filespecs = []
    for item in data.get("files", []):
        filespecs.append(
            FileSpec(
                path=str(item.get("path", "")),
                content=str(item.get("content", "")),
            )
        )
    notes = str(data.get("notes", ""))
    handoff = data.get("handoff", [])
    if not isinstance(handoff, list):
        handoff = []
    return WorkerResult(files=filespecs, notes=notes, handoff=handoff, raw_output=output)


def write_files(result: WorkerResult, artifacts: RunArtifacts) -> List[str]:
    written = []
    output_root = Path(artifacts.workspace_dir)
    for spec in result.files:
        rel = safe_rel_path(spec.path)
        full_path = output_root / rel
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(spec.content, encoding="utf-8")
        artifacts.generated_files[str(rel)] = spec.content
        written.append(str(rel))
    return written


def build_handoff(feature: str, task: Task, files: Dict[str, str], artifacts: RunArtifacts) -> Dict[str, object]:
    files_list = []
    for path, content in sorted(files.items()):
        files_list.append({"path": path, "content": content})
    file_index = [item["path"] for item in files_list]
    handoff = {
        "feature": feature,
        "task": {
            "id": task.id,
            "role": task.role,
            "title": task.title,
            "description": task.description,
            "acceptance": task.acceptance,
        },
        "files": files_list,
        "file_index": file_index,
        "paths": {
            "run_dir": artifacts.run_dir,
            "workspace_dir": artifacts.workspace_dir,
            "plan_path": artifacts.plan_path,
            "lead_raw_path": artifacts.lead_raw_path,
            "input_path": artifacts.input_path,
        },
    }
    handoff_path = Path(artifacts.handoff_dir) / f"{task.id}.json"
    handoff_path.write_text(pretty_json(handoff), encoding="utf-8")
    return handoff


def should_run_tests(written: List[str]) -> bool:
    if not written:
        return False
    return True


def collect_test_commands(workspace_dir: str) -> List[Tuple[str, List[str], List[List[str]]]]:
    root = Path(workspace_dir)
    commands: List[Tuple[str, List[str], List[List[str]]]] = []
    api_test = root / "tests" / "test_api.py"
    if api_test.exists():
        commands.append(("unit_integration", ["uv", "run", "pytest", "tests/test_api.py"], []))
    e2e_test = root / "tests" / "test_e2e.py"
    if e2e_test.exists():
        commands.append(
            (
                "e2e",
                ["uv", "run", "pytest", "tests/test_e2e.py"],
                [["uv", "run", "playwright", "install"]],
            )
        )
    return commands


def role_for_stage(stage: str) -> str:
    if stage == "deps":
        return "unit_tester"
    if stage == "e2e":
        return "e2e_tester"
    if stage == "unit_integration":
        return "unit_tester"
    return "integration_tester"


def build_test_failure_tasks(stage: str, result: CommandResult, handoff_counter: int) -> Tuple[List[Task], int]:
    output = "\n".join([result.stdout, result.stderr])
    missing = detect_missing_deps(output)
    tasks: List[Task] = []
    if missing:
        deps_list = ", ".join(missing)
        tasks.append(
            Task(
                id=f"H{handoff_counter}",
                role=role_for_stage(stage),
                title="Add missing test dependencies",
                description=(
                    f"Tests failed with missing dependencies: {deps_list}. "
                    "Update pyproject.toml and any related setup so tests run."
                ),
                acceptance="uv sync and pytest pass for the failing suite.",
            )
        )
        handoff_counter += 1
        return tasks, handoff_counter

    failure_snippet = summarize_failure(output, limit=800)
    if stage == "e2e":
        tasks.append(
            Task(
                id=f"H{handoff_counter}",
                role="frontend",
                title="Fix frontend issues found by e2e tests",
                description=(
                    "E2E tests failed. Investigate frontend rendering/markup issues. "
                    f"Failure details:\n{failure_snippet}"
                ),
                acceptance="E2E tests pass.",
            )
        )
        handoff_counter += 1
        return tasks, handoff_counter

    tasks.append(
        Task(
            id=f"H{handoff_counter}",
            role=role_for_stage(stage),
            title="Fix failing tests",
            description=(
                f"Tests failed in stage {stage}. Investigate and fix. "
                f"Failure details:\n{failure_snippet}"
            ),
            acceptance="All tests pass for this stage.",
        )
    )
    handoff_counter += 1
    return tasks, handoff_counter


def run_tests(
    artifacts: RunArtifacts,
    timeout_s: int,
    deps_dirty: bool,
) -> Tuple[List[Tuple[str, CommandResult]], bool]:
    results: List[Tuple[str, CommandResult]] = []
    workspace = artifacts.workspace_dir
    venv_path = Path(workspace) / ".venv"
    pyproject_path = Path(workspace) / "pyproject.toml"

    if deps_dirty or not venv_path.exists():
        sync_cmd = ["uv", "sync"]
        if pyproject_path.exists():
            pyproject_text = pyproject_path.read_text(encoding="utf-8")
            if "optional-dependencies" in pyproject_text:
                sync_cmd = ["uv", "sync", "--all-extras"]
        sync_result = run_command(sync_cmd, cwd=workspace, timeout_s=timeout_s)
        append_test_log(Path(artifacts.tests_dir) / "deps.log", "## uv sync", sync_result)
        results.append(("deps", sync_result))
        if sync_result.returncode != 0:
            return results, deps_dirty
        deps_dirty = False

    for stage, cmd, pre_cmds in collect_test_commands(workspace):
        role = role_for_stage(stage)
        log_agent(
            artifacts.agent_log_path,
            role,
            f"TEST_{stage.upper()}",
            "start",
            " ".join(cmd),
        )
        print(f"[agent] {role} starting tests for {stage}")
        for pre in pre_cmds:
            pre_result = run_command(pre, cwd=workspace, timeout_s=timeout_s)
            append_test_log(Path(artifacts.tests_dir) / f"{stage}.log", "## pre", pre_result)
            if pre_result.returncode != 0:
                results.append((stage, pre_result))
                return results, deps_dirty

        result = run_command(cmd, cwd=workspace, timeout_s=timeout_s)
        append_test_log(Path(artifacts.tests_dir) / f"{stage}.log", "## test", result)
        results.append((stage, result))
        if result.returncode != 0:
            break

    return results, deps_dirty


def fallback_plan(feature: str) -> List[Task]:
    text = feature.lower()
    if "portfolio" in text or "one pager" in text or "one-pager" in text:
        return [
            Task(
                id="T1",
                role="backend",
                title="Create FastAPI app",
                description="Serve the portfolio frontend and expose a health endpoint.",
                acceptance="GET / returns the portfolio page; GET /health returns ok.",
            ),
            Task(
                id="T2",
                role="frontend",
                title="Build portfolio one-pager",
                description="Create a React-based one-pager with sections and basic styling.",
                acceptance="Page renders hero, projects, and contact sections.",
            ),
            Task(
                id="T3",
                role="unit_tester",
                title="Add unit tests",
                description="Add pytest unit tests for backend utilities or routes.",
                acceptance="pytest unit tests pass.",
            ),
            Task(
                id="T4",
                role="integration_tester",
                title="Add integration tests",
                description="Add pytest integration tests that hit the running app.",
                acceptance="Integration tests pass against local app.",
            ),
            Task(
                id="T5",
                role="e2e_tester",
                title="Add Playwright e2e tests",
                description="Add Playwright tests that verify the portfolio page renders.",
                acceptance="Playwright tests pass.",
            ),
            Task(
                id="T6",
                role="documentation",
                title="Write documentation",
                description="Write README with run and test commands.",
                acceptance="README includes run and test instructions.",
            ),
        ]
    return [
        Task(
            id="T1",
            role="backend",
            title="Implement Hello World",
            description="Create a Python script that prints 'Hello, world!'.",
            acceptance="Running the script prints the greeting.",
        )
    ]


def fallback_worker(feature: str, task: Task, files: Dict[str, str]) -> tuple[List[FileSpec], str]:
    role = task.role
    if role == "backend":
        content = (
            "from fastapi import FastAPI\n"
            "from fastapi.responses import HTMLResponse\n"
            "from fastapi.staticfiles import StaticFiles\n"
            "\n"
            "app = FastAPI()\n"
            "app.mount('/assets', StaticFiles(directory='frontend', html=False), name='assets')\n"
            "\n"
            "@app.get('/')\n"
            "def index() -> HTMLResponse:\n"
            "    with open('frontend/index.html', 'r', encoding='utf-8') as handle:\n"
            "        return HTMLResponse(handle.read())\n"
        )
        return [FileSpec(path="app/main.py", content=content)], "Generated minimal FastAPI app."

    if role == "frontend":
        index = (
            "<!doctype html>\n"
            "<html>\n"
            "  <head>\n"
            "    <meta charset=\"utf-8\" />\n"
            "    <title>Portfolio</title>\n"
            "    <script crossorigin src=\"https://unpkg.com/react@18/umd/react.production.min.js\"></script>\n"
            "    <script crossorigin src=\"https://unpkg.com/react-dom@18/umd/react-dom.production.min.js\"></script>\n"
            "  </head>\n"
            "  <body>\n"
            "    <div id=\"root\"></div>\n"
            "    <script src=\"/assets/app.js\"></script>\n"
            "  </body>\n"
            "</html>\n"
        )
        app_js = (
            "const root = ReactDOM.createRoot(document.getElementById('root'));\n"
            "root.render(React.createElement('h1', null, 'Hello portfolio'));\n"
        )
        return [
            FileSpec(path="frontend/index.html", content=index),
            FileSpec(path="frontend/app.js", content=app_js),
        ], "Generated minimal React page."

    if role == "documentation":
        readme = (
            "# Portfolio\n\n"
            "Run server:\n\n"
            "```bash\n"
            "uv run python -m uvicorn app.main:app --reload\n"
            "```\n"
        )
        return [FileSpec(path="README.md", content=readme)], "Generated minimal README."

    return [], f"No fallback implementation for role: {role}"


def write_report(
    artifacts: RunArtifacts,
    plan: Plan,
    executed_tasks: List[Task],
    task_results: Dict[str, WorkerResult],
    task_written: Dict[str, List[str]],
) -> None:
    lines = []
    lines.append("# Codex Agent PoC Report\n")
    lines.append(f"Run directory: {artifacts.run_dir}")
    lines.append(f"Workspace directory: {artifacts.workspace_dir}\n")
    lines.append(f"Input: {artifacts.input_path}")
    lines.append(f"Plan: {artifacts.plan_path}\n")
    lines.append("## Feature\n")
    lines.append(plan.feature + "\n")

    lines.append("## Plan\n")
    for task in plan.tasks:
        lines.append(f"- {task.id} ({task.role}): {task.title}")
    lines.append("")

    lines.append("## Tasks Executed\n")
    for task in executed_tasks:
        written = ", ".join(task_written.get(task.id, [])) or "<none>"
        notes = task_results.get(task.id).notes if task.id in task_results else ""
        lines.append(f"- {task.id} ({task.role}): {task.title}")
        lines.append(f"  Files: {written}")
        if notes:
            lines.append(f"  Notes: {notes}")
    lines.append("")

    lines.append("## Handoffs Created\n")
    for task in executed_tasks:
        result = task_results.get(task.id)
        if not result or not result.handoff:
            continue
        for handoff in result.handoff:
            to_role = handoff.get("to", "")
            title = handoff.get("title", "")
            lines.append(f"- {task.id} -> {to_role}: {title}")
    lines.append("")

    lines.append("## Handoff and Prompts\n")
    lead_prompt = Path(artifacts.prompts_dir) / "lead.txt"
    lines.append(f"- Lead prompt: {lead_prompt}")
    lines.append(f"- Lead raw output: {artifacts.lead_raw_path}")
    lines.append(f"- Agent log: {artifacts.agent_log_path}")
    lines.append(f"- Test logs: {artifacts.tests_dir}")
    for task in executed_tasks:
        prompt_path = Path(artifacts.prompts_dir) / f"{task.id}.txt"
        handoff_path = Path(artifacts.handoff_dir) / f"{task.id}.json"
        raw_path = Path(artifacts.task_raw_dir) / f"{task.id}.txt"
        lines.append(f"- {task.id} prompt: {prompt_path}")
        lines.append(f"- {task.id} handoff: {handoff_path}")
        lines.append(f"- {task.id} raw output: {raw_path}")
    lines.append("")

    lines.append("## Files Generated\n")
    for path in artifacts.generated_files.keys():
        lines.append(f"- {path}")
    lines.append("")

    lines.append("## Test Logs\n")
    for log_path in sorted(Path(artifacts.tests_dir).glob("*.log")):
        lines.append(f"- {log_path}")
    lines.append("")

    Path(artifacts.report_path).write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    artifacts = prepare_run(args.out_dir, args.feature)

    config = CodexConfig(
        cmd=resolve_codex_cmd(args.codex_cmd),
        timeout_s=args.timeout,
        dry_run=args.dry_run,
    )
    runner = CodexRunner(config)

    log_agent(artifacts.agent_log_path, "lead", "PLAN", "start", "planning tasks")
    print("[agent] lead starting plan")
    try:
        lead = run_lead(args.feature, runner, artifacts, args.show_prompts)
    except (CodexExecError, JsonExtractError) as exc:
        print(f"Lead failed: {exc}")
        log_agent(artifacts.agent_log_path, "lead", "PLAN", "failed", str(exc))
        return 1
    log_agent(artifacts.agent_log_path, "lead", "PLAN", "done", "plan ready")
    print("[agent] lead finished plan")

    task_results: Dict[str, WorkerResult] = {}
    task_written: Dict[str, List[str]] = {}
    tasks_queue = list(lead.plan.tasks)
    total_tasks = 0
    handoff_counter = 1
    executed_tasks: List[Task] = []
    deps_dirty = False

    while tasks_queue:
        task = tasks_queue.pop(0)
        total_tasks += 1
        if total_tasks > args.max_tasks:
            print("Max task limit reached, stopping.")
            break

        log_agent(artifacts.agent_log_path, task.role, task.id, "start", task.title)
        print(f"[agent] {task.role} starting {task.id}: {task.title}")

        try:
            result = run_worker(
                args.feature,
                task,
                runner,
                artifacts.generated_files,
                artifacts,
                args.show_prompts,
            )
        except (CodexExecError, JsonExtractError, ValueError) as exc:
            print(f"Worker {task.id} failed: {exc}")
            log_agent(artifacts.agent_log_path, task.role, task.id, "failed", str(exc))
            return 1

        written = write_files(result, artifacts)
        task_results[task.id] = result
        task_written[task.id] = written
        executed_tasks.append(task)
        if "pyproject.toml" in written:
            deps_dirty = True
        log_agent(artifacts.agent_log_path, task.role, task.id, "done", result.notes)
        print(f"[agent] {task.role} finished {task.id}")

        for handoff in result.handoff:
            role = normalize_role(str(handoff.get("to", "")).strip())
            title = str(handoff.get("title", "")).strip()
            description = str(handoff.get("description", "")).strip()
            acceptance = str(handoff.get("acceptance", "")).strip()
            if not role or not title:
                continue
            new_task = Task(
                id=f"H{handoff_counter}",
                role=role,
                title=title,
                description=description,
                acceptance=acceptance,
            )
            handoff_counter += 1
            tasks_queue.append(new_task)

        if not args.skip_tests and should_run_tests(written):
            test_results, deps_dirty = run_tests(artifacts, args.test_timeout, deps_dirty)
            for stage, result in test_results:
                role = role_for_stage(stage)
                status = "passed" if result.returncode == 0 else "failed"
                log_agent(
                    artifacts.agent_log_path,
                    role,
                    f"TEST_{stage.upper()}",
                    status,
                    " ".join(result.command),
                )
                print(f"[agent] {role} {status} tests for {stage}")

                if result.returncode != 0:
                    new_tasks, handoff_counter = build_test_failure_tasks(stage, result, handoff_counter)
                    tasks_queue = new_tasks + tasks_queue
                    break

    write_report(artifacts, lead.plan, executed_tasks, task_results, task_written)

    print(f"Run complete. Workspace: {artifacts.workspace_dir}")
    print(f"Report: {artifacts.report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
