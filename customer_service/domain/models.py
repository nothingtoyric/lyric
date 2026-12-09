from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .enums import ControlAction, FlowCode, FlowStatus, Intent, StepCode, TurnAction


@dataclass
class FlowSnapshot:
    flow_state_id: int | None
    flow_code: FlowCode
    status: FlowStatus
    step: StepCode
    slots: dict[str, Any] = field(default_factory=dict)
    stack_order: int | None = None


@dataclass(frozen=True)
class TurnDecision:
    action: TurnAction
    flow: FlowSnapshot | None
    intent: Intent | None = None
    prompt: str | None = None
    tool_name: str | None = None
    control_action: ControlAction = ControlAction.NONE
