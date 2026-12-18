"""Parsing and formatting of FF planner output."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..i18n import _

_STEP_RE = re.compile(r"^\s*(?:step\s+)?(\d+)\s*:\s*(.+?)\s*$", re.IGNORECASE)
_TIME_RE = re.compile(r"time spent\s*:\s*([0-9.]+)\s*seconds?", re.IGNORECASE)
_COST_RE = re.compile(r"(?:plan cost|cost)\s*:\s*([0-9.]+)", re.IGNORECASE)
_LENGTH_RE = re.compile(r"(?:plan length|length)\s*:\s*(\d+)", re.IGNORECASE)
_SOLVED_RE = re.compile(r"found (?:a )?(?:legal )?plan|plan found", re.IGNORECASE)
_FAILED_MARKERS = (
    "no plan found",
    "no solution found",
    "goal can be simplified to false",
    "problem is unsolvable",
    "unsolvable",
)


@dataclass(frozen=True)
class PlanStep:
    index: int
    action: str
    arguments: list[str]
    raw: str


@dataclass
class PlanResult:
    solved: bool
    steps: list[PlanStep] = field(default_factory=list)
    time_spent: float | None = None
    cost: float | None = None
    plan_length: int | None = None
    messages: list[str] = field(default_factory=list)
    raw: str = ""

    def to_dict(self) -> dict:
        return {
            "solved": self.solved,
            "plan_length": self.plan_length,
            "time_spent": self.time_spent,
            "cost": self.cost,
            "steps": [
                {"index": step.index, "action": step.action, "arguments": step.arguments}
                for step in self.steps
            ],
            "messages": self.messages,
        }

    def to_markdown(self) -> str:
        lines = [f"# {_('Planner output')}", ""]
        status = _("plan found") if self.solved else _("no plan found")
        lines.append(f"**{_('Status')}:** {status}")
        if self.plan_length is not None:
            lines.append(f"**{_('Plan length')}:** {self.plan_length}")
        if self.time_spent is not None:
            lines.append(f"**{_('Time spent')}:** {self.time_spent:g} s")
        if self.cost is not None:
            lines.append(f"**{_('Cost')}:** {self.cost:g}")
        if self.steps:
            lines += [
                "",
                f"| {_('Step')} | {_('Action')} | {_('Arguments')} |",
                "| ---: | --- | --- |",
            ]
            for step in self.steps:
                arguments = " ".join(step.arguments)
                lines.append(f"| {step.index} | `{step.action}` | {arguments} |")
        if self.messages:
            lines += ["", f"## {_('Messages')}", ""]
            lines += [f"- {message}" for message in self.messages]
        return "\n".join(lines) + "\n"


def _parse_step(index: int, text: str) -> PlanStep:
    raw = text
    cleaned = text.strip()
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = cleaned[1:-1].strip()
    parts = cleaned.split()
    action = parts[0] if parts else ""
    return PlanStep(index=index, action=action, arguments=parts[1:], raw=raw)


def parse_ff_output(output: str) -> PlanResult:
    """Turn the combined stdout/stderr of FF into a structured plan."""
    steps: list[PlanStep] = []
    for line in output.splitlines():
        match = _STEP_RE.match(line)
        if match:
            steps.append(_parse_step(int(match.group(1)), match.group(2)))

    solved = bool(steps) or bool(_SOLVED_RE.search(output))
    if not steps:
        lowered = output.lower()
        if any(marker in lowered for marker in _FAILED_MARKERS):
            solved = False

    time_match = _TIME_RE.search(output)
    cost_match = _COST_RE.search(output)
    length_match = _LENGTH_RE.search(output)

    messages: list[str] = []
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        lowered = stripped.lower()
        if any(marker in lowered for marker in _FAILED_MARKERS) or "error" in lowered or "warning" in lowered:
            if stripped not in messages:
                messages.append(stripped)

    plan_length = int(length_match.group(1)) if length_match else (len(steps) or None)

    return PlanResult(
        solved=solved,
        steps=steps,
        time_spent=float(time_match.group(1)) if time_match else None,
        cost=float(cost_match.group(1)) if cost_match else None,
        plan_length=plan_length,
        messages=messages,
        raw=output,
    )
