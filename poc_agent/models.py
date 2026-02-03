"""Data models used by the PoC."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class Task:
    id: str
    role: str
    title: str
    description: str
    acceptance: str


@dataclass
class Plan:
    feature: str
    tasks: List[Task] = field(default_factory=list)


@dataclass
class FileSpec:
    path: str
    content: str


@dataclass
class WorkerResult:
    files: List[FileSpec]
    notes: str
    handoff: List[dict]
    raw_output: str


@dataclass
class LeadResult:
    plan: Plan
    raw_output: str


@dataclass
class RunArtifacts:
    run_dir: str
    workspace_dir: str
    plan_path: str
    report_path: str
    lead_raw_path: str
    task_raw_dir: str
    prompts_dir: str
    handoff_dir: str
    agent_log_path: str
    tests_dir: str
    input_path: str
    generated_files: Dict[str, str] = field(default_factory=dict)
