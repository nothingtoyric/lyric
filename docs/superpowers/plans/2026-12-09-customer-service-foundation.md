# Customer Service Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first runnable, testable slice of the intelligent customer service system: a `customer_service` FastAPI service with configuration, CS database schema, domain model, mock LLM contract, deterministic state machine, session persistence, a travel-data client, and a non-streaming order-status conversation endpoint.

**Architecture:** New independent FastAPI service in the same repository (`customer_service/`), sharing the existing MySQL `travel` database with `cs_` prefixed tables and calling the existing travel-data HTTP API. The dialogue engine is a hybrid: the LLM adapter returns intent/confidence/control action/slots; a pure state machine decides the next step and calls tools; the chat service persists messages and flow state in one transaction. Phase 1 uses a deterministic mock LLM so the core is testable without an external provider.

**Tech Stack:** Python 3.12, FastAPI, Pydantic 2, httpx, PyMySQL, pytest. Existing dependencies only; no new packages in Phase 1.

**Spec:** `docs/prd/INTELLIGENT_CUSTOMER_SERVICE_PRD_V1.md`

## Global Constraints

- Python 3.12; FastAPI + Pydantic 2; `httpx` for travel-data HTTP calls; `pymysql` via existing `app.database`.
- Service runs on port `8001` by default; API base path `/api/v1`; health at `/health`.
- All user-scoped requests require `X-User-Id: <users.id>`; missing or non-numeric returns 401.
- API JSON uses camelCase; errors use `{"detail": "...", "errorCode": "..."}`.
- CS tables use the `cs_` prefix in the same MySQL `travel` database.
- Never write to travel-data business tables. Only `areas`, `orders`, `order_items` may be read directly (documented exception in the PRD); Phase 1 needs none of those reads yet.
- Phase 1 must run with `LLM_MOCK=true`; tests must not call an external LLM.
- Reuse `app.database` (`fetch_one`, `fetch_all`, `db_cursor`, `execute`) and `app.utils` (`make_no`, `local_now`, `format_datetime`, `offset_limit`) instead of duplicating them.
- TDD: every task starts with a failing test, then minimal implementation, then a passing test run, then a commit.
- Commit each task separately. Do not commit to `main` during implementation; use branch `feat/customer-service`.

## Review Focus

These are the inputs/failure modes most likely to bite a user; each has a test in the owning task.

1. **Missing or non-numeric `X-User-Id`** — must return 401 with a clear error, never 500. Test in Task 6.
2. **Missing required slot (`orderNo`)** — must ask for it, never execute a tool with `None`. Test in Task 4 and Task 8.
3. **Unknown/ambiguous LLM output** — must clarify or fall back to chit-chat, never raise a validation exception. Test in Task 3 and Task 8.
4. **Travel-data 404/timeout** — must produce a user-readable failure, never fabricate order data. Test in Task 7 and Task 8.
5. **Cross-user session access** — user A reading user B's session must get 404, not the data. Test in Task 6.

---

## File Structure

```
customer_service/
  __init__.py
  main.py                      # FastAPI app factory + router wiring
  config.py                    # CS env config (port, travel-data URL, LLM mock)
  errors.py                    # AppError + error handlers
  dependencies.py              # X-User-Id dependency, service factories
  schemas.py                   # Pydantic request/response models
  domain/
    __init__.py
    enums.py                   # Intent, ControlAction, FlowCode, FlowStatus, StepCode, TurnAction
    models.py                  # FlowSnapshot, TurnDecision, LLMContext/Interpretation live in llm/base.py
    flows.py                   # FlowDefinition + FLOW_DEFINITIONS + flow_for_intent
    state_machine.py           # Pure StateMachine.decide()
  llm/
    __init__.py
    base.py                    # LLMClient protocol, LLMContext, LLMInterpretation, ReplyContext
    mock.py                    # Deterministic MockLLMClient
  repositories/
    __init__.py
    chat.py                    # ChatRepository protocol + MySqlChatRepository
  services/
    __init__.py
    chat.py                    # ChatService orchestrator
  tools/
    __init__.py
    travel_data.py             # TravelDataClient + TravelDataError
    registry.py                # ToolRegistry with get_order_status
  routers/
    __init__.py
    health.py
    sessions.py
    chat.py
  sql/
    001_cs_schema.sql          # cs_ tables
  init_db.py                   # idempotent CS schema initializer
tests/customer_service/
  __init__.py
  conftest.py                  # TestClient, DB transaction wrapper, user fixture
  test_health.py
  test_flows.py
  test_llm_mock.py
  test_state_machine.py
  test_schema.py
  test_sessions_api.py
  test_travel_data_client.py
  test_chat_service.py
  test_chat_api.py
  test_phase1_acceptance.py
```

---

### Task 1: Service Skeleton, Config, and Health

**Files:**
- Create: `customer_service/__init__.py`
- Create: `customer_service/main.py`
- Create: `customer_service/config.py`
- Create: `customer_service/routers/__init__.py`
- Create: `customer_service/routers/health.py`
- Create: `tests/customer_service/__init__.py`
- Test: `tests/customer_service/test_health.py`

**Interfaces:**
- Produces: `customer_service.main.app` (FastAPI instance)
- Produces: `customer_service.config.CSConfig` with fields `app_port: int`, `travel_data_base_url: str`, `llm_mock: bool`
- Produces: `customer_service.config.get_config() -> CSConfig`

- [ ] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient
from customer_service.main import app


def test_health_returns_service_name():
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "customer_service"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_health.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'customer_service'`

- [ ] **Step 3: Implement the skeleton**

`customer_service/config.py`:

```python
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from app.config import ROOT_DIR


@dataclass(frozen=True)
class CSConfig:
    app_port: int
    travel_data_base_url: str
    llm_mock: bool


def get_config() -> CSConfig:
    load_dotenv(ROOT_DIR / ".env", override=False)
    return CSConfig(
        app_port=int(os.environ.get("CS_APP_PORT", "8001")),
        travel_data_base_url=os.environ.get(
            "TRAVEL_DATA_BASE_URL", "http://127.0.0.1:8000/api/v1"
        ),
        llm_mock=os.environ.get("LLM_MOCK", "true").lower() in {"1", "true", "yes"},
    )
```

`customer_service/routers/health.py`:

```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok", "service": "customer_service"}
```

`customer_service/main.py`:

```python
from fastapi import FastAPI

from .routers.health import router as health_router

app = FastAPI(title="Travel Customer Service", version="0.1.0")
app.include_router(health_router)
```

Also create empty `customer_service/__init__.py`, `customer_service/routers/__init__.py`, and `tests/customer_service/__init__.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_health.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/__init__.py customer_service/main.py customer_service/config.py customer_service/routers/__init__.py customer_service/routers/health.py tests/customer_service/__init__.py tests/customer_service/test_health.py
git commit -m "feat(cs): add customer service skeleton and health endpoint"
```

---

### Task 2: Domain Enums and Flow Registry

**Files:**
- Create: `customer_service/domain/__init__.py`
- Create: `customer_service/domain/enums.py`
- Create: `customer_service/domain/models.py`
- Create: `customer_service/domain/flows.py`
- Test: `tests/customer_service/test_flows.py`

**Interfaces:**
- Produces: `Intent`, `ControlAction`, `FlowCode`, `FlowStatus`, `StepCode`, `TurnAction` string enums.
- Produces: `FlowSnapshot(flow_state_id, flow_code, status, step, slots, stack_order=None)`.
- Produces: `FlowDefinition(code, intents, required_slots, optional_slots, slot_prompts, confirmation_required, tool_name, completion_template)`.
- Produces: `FLOW_DEFINITIONS: dict[FlowCode, FlowDefinition]` and `flow_for_intent(intent: Intent) -> FlowDefinition | None`.

- [ ] **Step 1: Write the failing test**

```python
from customer_service.domain.enums import FlowCode, Intent
from customer_service.domain.flows import FLOW_DEFINITIONS, flow_for_intent


def test_order_status_flow_definition():
    definition = flow_for_intent(Intent.ORDER_STATUS_QUERY)

    assert definition is not None
    assert definition.code == FlowCode.ORDER_STATUS
    assert definition.required_slots == ("orderNo",)
    assert definition.tool_name == "get_order_status"
    assert definition.confirmation_required is False


def test_unknown_intent_has_no_flow():
    assert flow_for_intent(Intent.CHIT_CHAT) is None
    assert FlowCode.ORDER_STATUS in FLOW_DEFINITIONS
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_flows.py -v`
Expected: FAIL with `ModuleNotFoundError` or missing names.

- [ ] **Step 3: Implement enums, models, and flow registry**

`customer_service/domain/enums.py`:

```python
from enum import StrEnum


class Intent(StrEnum):
    PRODUCT_INQUIRY = "product_inquiry"
    ORDER_STATUS_QUERY = "order_status_query"
    TRAVEL_INFO_QUERY = "travel_info_query"
    TRAVEL_INFO_BY_DATE = "travel_info_by_date"
    REFUND_REQUEST = "refund_request"
    REFUND_STATUS_QUERY = "refund_status_query"
    WORK_ORDER_SUBMIT = "work_order_submit"
    WORK_ORDER_QUERY = "work_order_query"
    FAQ_QUERY = "faq_query"
    KNOWLEDGE_QUERY = "knowledge_query"
    CHIT_CHAT = "chit_chat"
    FLOW_CANCEL = "flow_cancel"
    FLOW_RESUME = "flow_resume"
    UNKNOWN = "unknown"


class ControlAction(StrEnum):
    NONE = "none"
    CONFIRM = "confirm"
    REJECT = "reject"
    CANCEL = "cancel"
    RESUME = "resume"
    NEW_TASK = "new_task"
    SKIP_OPTIONAL = "skip_optional"


class FlowCode(StrEnum):
    ORDER_STATUS = "order_status"


class FlowStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class StepCode(StrEnum):
    COLLECTING_SLOTS = "collecting_slots"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    EXECUTING = "executing"
    INTERRUPTED = "interrupted"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TurnAction(StrEnum):
    ASK = "ask"
    CONFIRM = "confirm"
    EXECUTE = "execute"
    COMPLETE = "complete"
    CANCEL = "cancel"
    SUSPEND = "suspend"
    RESUME = "resume"
    CLARIFY = "clarify"
    CHITCHAT = "chitchat"
```

`customer_service/domain/models.py`:

```python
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
```

`customer_service/domain/flows.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .enums import FlowCode, Intent


@dataclass(frozen=True)
class FlowDefinition:
    code: FlowCode
    intents: tuple[Intent, ...]
    required_slots: tuple[str, ...]
    optional_slots: tuple[str, ...]
    slot_prompts: Mapping[str, str]
    confirmation_required: bool
    tool_name: str
    completion_template: str


ORDER_STATUS_FLOW = FlowDefinition(
    code=FlowCode.ORDER_STATUS,
    intents=(Intent.ORDER_STATUS_QUERY,),
    required_slots=("orderNo",),
    optional_slots=(),
    slot_prompts={"orderNo": "请提供订单号"},
    confirmation_required=False,
    tool_name="get_order_status",
    completion_template="订单 {orderNo} 当前状态为 {statusCode}，应付金额 {payableAmount} 元。",
)

FLOW_DEFINITIONS: dict[FlowCode, FlowDefinition] = {
    ORDER_STATUS_FLOW.code: ORDER_STATUS_FLOW,
}


def flow_for_intent(intent: Intent) -> FlowDefinition | None:
    for definition in FLOW_DEFINITIONS.values():
        if intent in definition.intents:
            return definition
    return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_flows.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/domain tests/customer_service/test_flows.py
git commit -m "feat(cs): add domain enums and flow registry"
```

---

### Task 3: LLM Protocol and Deterministic Mock Client

**Files:**
- Create: `customer_service/llm/__init__.py`
- Create: `customer_service/llm/base.py`
- Create: `customer_service/llm/mock.py`
- Test: `tests/customer_service/test_llm_mock.py`

**Interfaces:**
- Produces: `LLMInterpretation(intent, confidence, control_action, slots, clarification=None)`
- Produces: `LLMContext(message, active_flow=None, recent_messages=(), user_id=None)`
- Produces: `ReplyContext(user_message, intent, flow_code, slots, tool_result, clarification=None)`
- Produces: `LLMClient` Protocol with `async interpret(context) -> LLMInterpretation` and `async generate_reply(context) -> str`.
- Produces: `MockLLMClient(scripted: list[LLMInterpretation] | None = None)`.

- [ ] **Step 1: Write the failing test**

```python
import asyncio

from customer_service.domain.enums import ControlAction, Intent
from customer_service.llm.base import LLMContext
from customer_service.llm.mock import MockLLMClient


def test_mock_extracts_order_no():
    result = asyncio.run(
        MockLLMClient().interpret(LLMContext(message="帮我查下订单 ORD0000000001"))
    )

    assert result.intent == Intent.ORDER_STATUS_QUERY
    assert result.slots["orderNo"] == "ORD0000000001"
    assert result.control_action == ControlAction.NONE


def test_mock_recognizes_cancel_and_chitchat():
    llm = MockLLMClient()
    cancel = asyncio.run(llm.interpret(LLMContext(message="取消")))
    chat = asyncio.run(llm.interpret(LLMContext(message="你好呀")))

    assert cancel.control_action == ControlAction.CANCEL
    assert chat.intent == Intent.CHIT_CHAT
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_llm_mock.py -v`
Expected: FAIL with missing module/classes.

- [ ] **Step 3: Implement the protocol and mock**

`customer_service/llm/base.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from customer_service.domain.enums import ControlAction, FlowCode, Intent
from customer_service.domain.models import FlowSnapshot


@dataclass(frozen=True)
class LLMInterpretation:
    intent: Intent
    confidence: float
    control_action: ControlAction = ControlAction.NONE
    slots: dict[str, Any] = field(default_factory=dict)
    clarification: str | None = None


@dataclass(frozen=True)
class LLMContext:
    message: str
    active_flow: FlowSnapshot | None = None
    recent_messages: tuple[dict[str, Any], ...] = ()
    user_id: int | None = None


@dataclass(frozen=True)
class ReplyContext:
    user_message: str
    intent: Intent
    flow_code: FlowCode | None
    slots: dict[str, Any]
    tool_result: dict[str, Any] | None = None
    clarification: str | None = None


class LLMClient(Protocol):
    async def interpret(self, context: LLMContext) -> LLMInterpretation: ...
    async def generate_reply(self, context: ReplyContext) -> str: ...
```

`customer_service/llm/mock.py`:

```python
from __future__ import annotations

import re

from customer_service.domain.enums import ControlAction, Intent
from .base import LLMClient, LLMContext, LLMInterpretation, ReplyContext

ORDER_NO_RE = re.compile(r"\b(?:ORD|TR|RR|WO)[A-Z0-9]{6,}\b", re.IGNORECASE)


class MockLLMClient(LLMClient):
    def __init__(self, scripted: list[LLMInterpretation] | None = None):
        self._scripted = list(scripted or [])

    async def interpret(self, context: LLMContext) -> LLMInterpretation:
        if self._scripted:
            return self._scripted.pop(0)

        text = context.message.strip()
        if text in {"取消", "算了", "不弄了"}:
            return LLMInterpretation(
                intent=Intent.FLOW_CANCEL,
                confidence=0.99,
                control_action=ControlAction.CANCEL,
            )
        if text in {"继续", "接着刚才", "恢复"}:
            return LLMInterpretation(
                intent=Intent.FLOW_RESUME,
                confidence=0.99,
                control_action=ControlAction.RESUME,
            )
        match = ORDER_NO_RE.search(text)
        if match or ("订单" in text and "查" in text):
            return LLMInterpretation(
                intent=Intent.ORDER_STATUS_QUERY,
                confidence=0.95,
                slots={"orderNo": match.group(0)} if match else {},
            )
        if any(word in text for word in ("你好", "谢谢", "在吗", "嗨")):
            return LLMInterpretation(intent=Intent.CHIT_CHAT, confidence=0.90)
        return LLMInterpretation(intent=Intent.UNKNOWN, confidence=0.30)

    async def generate_reply(self, context: ReplyContext) -> str:
        if context.tool_result:
            data = context.tool_result
            return (
                f"订单 {data.get('orderNo', '')} 当前状态为 {data.get('statusCode', '')}，"
                f"应付金额 {data.get('payableAmount', '')} 元。"
            )
        if context.clarification:
            return context.clarification
        return "我可以帮你查订单、看行程、申请退款或提交工单。你想先了解哪一项？"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_llm_mock.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/llm tests/customer_service/test_llm_mock.py
git commit -m "feat(cs): add LLM protocol and deterministic mock client"
```

---

### Task 4: State Machine Core

**Files:**
- Create: `customer_service/domain/state_machine.py`
- Test: `tests/customer_service/test_state_machine.py`

**Interfaces:**
- Consumes: `FlowSnapshot`, `TurnDecision`, `Intent`, `ControlAction`, `FlowStatus`, `StepCode`, `TurnAction`, `flow_for_intent`, `LLMInterpretation`.
- Produces: `StateMachine.decide(active_flow: FlowSnapshot | None, interpretation: LLMInterpretation) -> TurnDecision`.

- [ ] **Step 1: Write the failing test**

```python
from customer_service.domain.enums import (
    ControlAction,
    FlowCode,
    FlowStatus,
    Intent,
    StepCode,
    TurnAction,
)
from customer_service.domain.models import FlowSnapshot
from customer_service.domain.state_machine import StateMachine
from customer_service.llm.base import LLMInterpretation


def test_starts_flow_and_asks_for_missing_order_no():
    decision = StateMachine().decide(
        None,
        LLMInterpretation(intent=Intent.ORDER_STATUS_QUERY, confidence=0.95),
    )

    assert decision.action == TurnAction.ASK
    assert decision.flow is not None
    assert decision.flow.flow_code == FlowCode.ORDER_STATUS
    assert decision.flow.step == StepCode.COLLECTING_SLOTS
    assert decision.prompt == "请提供订单号"


def test_merges_slot_and_executes_when_complete():
    active = FlowSnapshot(
        flow_state_id=1,
        flow_code=FlowCode.ORDER_STATUS,
        status=FlowStatus.ACTIVE,
        step=StepCode.COLLECTING_SLOTS,
        slots={},
    )
    decision = StateMachine().decide(
        active,
        LLMInterpretation(
            intent=Intent.ORDER_STATUS_QUERY,
            confidence=0.95,
            slots={"orderNo": "ORD0000000001"},
        ),
    )

    assert decision.action == TurnAction.EXECUTE
    assert decision.tool_name == "get_order_status"
    assert decision.flow is not None
    assert decision.flow.step == StepCode.EXECUTING


def test_cancel_takes_precedence_over_active_flow():
    active = FlowSnapshot(
        flow_state_id=1,
        flow_code=FlowCode.ORDER_STATUS,
        status=FlowStatus.ACTIVE,
        step=StepCode.COLLECTING_SLOTS,
    )
    decision = StateMachine().decide(
        active,
        LLMInterpretation(
            intent=Intent.FLOW_CANCEL,
            confidence=0.99,
            control_action=ControlAction.CANCEL,
        ),
    )

    assert decision.action == TurnAction.CANCEL
    assert decision.flow is not None
    assert decision.flow.status == FlowStatus.CANCELLED
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_state_machine.py -v`
Expected: FAIL with missing `state_machine` module.

- [ ] **Step 3: Implement `StateMachine.decide`**

Implement these rules in `customer_service/domain/state_machine.py`:

```python
class StateMachine:
    def decide(
        self, active_flow: FlowSnapshot | None, interpretation: LLMInterpretation
    ) -> TurnDecision:
        ...
```

Required behavior:

1. `ControlAction.CANCEL`: if `active_flow`, return `TurnAction.CANCEL` with the flow status/step set to `CANCELLED`; otherwise return `TurnAction.CLARIFY` with “当前没有进行中的任务。”
2. `ControlAction.RESUME`: return `TurnAction.RESUME` with no flow for Phase 1 (suspended-flow restoration is Phase 2).
3. If `active_flow` exists:
   - Merge `interpretation.slots` into `active_flow.slots`.
   - If `interpretation.control_action == ControlAction.NEW_TASK` and the incoming intent maps to a different flow, return `TurnAction.SUSPEND` for the old flow and a new flow snapshot for the new intent.
   - If the incoming intent maps to the same flow (or intent is `UNKNOWN` / slot-only), continue the active flow.
   - If the incoming intent maps to a different flow and `control_action != NEW_TASK`, treat input as slot fill only when the active flow is still missing required slots; otherwise return `TurnAction.CLARIFY` asking whether to switch.
4. Check required slots in definition order. If one is missing, return `TurnAction.ASK` with the prompt and step `COLLECTING_SLOTS`.
5. If all required slots are present:
   - If `confirmation_required`, set step `AWAITING_CONFIRMATION` and return `TurnAction.CONFIRM` with a prompt that includes the collected slots.
   - Otherwise set step `EXECUTING` and return `TurnAction.EXECUTE` with `tool_name`.
6. If no active flow and no flow for the intent: `CHIT_CHAT` for `Intent.CHIT_CHAT`, otherwise `TurnAction.CLARIFY` with a generic clarification.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_state_machine.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/domain/state_machine.py tests/customer_service/test_state_machine.py
git commit -m "feat(cs): add deterministic state machine core"
```

---

### Task 5: CS Database Schema and Initializer

**Files:**
- Create: `customer_service/sql/001_cs_schema.sql`
- Create: `customer_service/init_db.py`
- Test: `tests/customer_service/test_schema.py`

**Interfaces:**
- Produces: `customer_service.init_db.init_cs_schema() -> None`
- Produces: `cs_` tables: `cs_sessions`, `cs_messages`, `cs_flow_states`, `cs_work_orders`, `cs_refund_actions`, `cs_faq_entries`, `cs_knowledge_chunks`, `cs_area_refs`, `cs_traces`.

- [ ] **Step 1: Write the failing test**

```python
from app.database import fetch_all
from customer_service.init_db import init_cs_schema


def test_init_cs_schema_creates_tables_idempotently():
    init_cs_schema()
    init_cs_schema()

    rows = fetch_all("SHOW TABLES LIKE 'cs_%'")
    names = {next(iter(row.values())) for row in rows}

    assert {
        "cs_sessions",
        "cs_messages",
        "cs_flow_states",
        "cs_work_orders",
        "cs_refund_actions",
        "cs_faq_entries",
        "cs_knowledge_chunks",
        "cs_area_refs",
        "cs_traces",
    } <= names
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_schema.py -v`
Expected: FAIL with missing `init_cs_schema` or missing tables.

- [ ] **Step 3: Implement the schema and initializer**

Create `customer_service/sql/001_cs_schema.sql` with `CREATE TABLE IF NOT EXISTS` for all nine tables from PRD section 6.2. Minimum columns for Phase 1:

- `cs_sessions`: `id`, `session_no` unique, `user_id` FK, `status_code`, `created_at`, `updated_at`, `last_activity_at`.
- `cs_messages`: `id`, `session_id` FK, `flow_state_id` nullable FK, `role`, `message_type`, `content`, `payload` JSON, `intent_code`, `confidence`, `flow_code`, `created_at`.
- `cs_flow_states`: `id`, `session_id` FK, `flow_code`, `status_code`, `step_code`, `slots` JSON, `stack_order`, `created_at`, `updated_at`.
- `cs_work_orders`: `id`, `work_order_no` unique, `user_id` FK, `order_no`, `work_order_type`, `description`, `status_code`, `expected_at`, `idempotency_key` unique nullable, `created_at`, `updated_at`.
- `cs_refund_actions`: `id`, `session_id` FK, `user_id` FK, `order_id`, `order_item_id`, `refund_request_id`, `refund_request_no`, `refund_type`, `reason`, `requested_amount` DECIMAL(12,2), `status_code`, `idempotency_key` unique, `created_at`, `updated_at`.
- `cs_faq_entries`: `id`, `category`, `question`, `answer`, `keywords`, `status_code`, `created_at`, `updated_at`.
- `cs_knowledge_chunks`: `id`, `document_title`, `category`, `content`, `keywords`, `status_code`, `created_at`, `updated_at`.
- `cs_area_refs`: `id`, `area_id` unique, `parent_area_id`, `area_name`, `area_full_name`, `level`, `aliases`, `status_code`.
- `cs_traces`: `id`, `trace_id`, `session_id`, `message_id`, `flow_state_id`, `step`, `intent_code`, `flow_code`, `action`, `tool_name`, `request_summary` JSON, `response_summary` JSON, `model_name`, `prompt_version`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `status_code`, `error_code`, `created_at`.

Use `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`; add indexes from the PRD. FK to `users(id)` is allowed in the same database. Keep `flow_state_id` nullable in `cs_messages` so messages can be written before a flow exists.

Create `customer_service/init_db.py`:

```python
from pathlib import Path

import pymysql

from app.config import DB_CONFIG

SQL_DIR = Path(__file__).parent / "sql"


def init_cs_schema() -> None:
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cursor:
            for sql_file in sorted(SQL_DIR.glob("*.sql")):
                cursor.execute(sql_file.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
```

Note: `pymysql` `cursor.execute` can execute multiple statements only if `client_flag=CLIENT.MULTI_STATEMENTS`; the existing `init_db.py` splits statements by `;`. Reuse that approach: read the SQL, split on `;`, execute non-empty statements.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_schema.py -v`
Expected: PASS (requires MySQL and the seeded `travel` database, same as existing tests)

- [ ] **Step 5: Commit**

```bash
git add customer_service/sql/001_cs_schema.sql customer_service/init_db.py tests/customer_service/test_schema.py
git commit -m "feat(cs): add CS schema and idempotent initializer"
```

---

### Task 6: MySQL Chat Repository and Session APIs

**Files:**
- Create: `customer_service/repositories/__init__.py`
- Create: `customer_service/repositories/chat.py`
- Create: `customer_service/errors.py`
- Create: `customer_service/dependencies.py`
- Create: `customer_service/schemas.py`
- Create: `customer_service/routers/sessions.py`
- Modify: `customer_service/main.py` (include sessions router)
- Create: `tests/customer_service/conftest.py`
- Test: `tests/customer_service/test_sessions_api.py`

**Interfaces:**
- Produces: `SessionRecord(id, session_no, user_id, status_code, created_at, updated_at, last_activity_at)`.
- Produces: `MessageRecord(id, session_id, role, message_type, content, payload, intent_code, confidence, flow_code, flow_state_id, created_at)`.
- Produces: `ChatRepository` Protocol with:
  - `create_session(user_id: int) -> SessionRecord`
  - `list_sessions(user_id: int, page_no: int, page_size: int) -> tuple[list[SessionRecord], int]`
  - `get_session_for_user(session_id: int, user_id: int) -> SessionRecord | None`
  - `list_messages(session_id: int, page_no: int, page_size: int) -> tuple[list[MessageRecord], int]`
  - `get_active_flow(session_id: int) -> FlowSnapshot | None`
  - `list_suspended_flows(session_id: int) -> list[FlowSnapshot]`
- Produces: `MySqlChatRepository(ChatRepository)`.
- Produces: `get_current_user_id(x_user_id: str | None) -> int` dependency.
- Produces: session endpoints:
  - `POST /api/v1/chat/sessions`
  - `GET /api/v1/chat/sessions`
  - `GET /api/v1/chat/sessions/{sessionId}`
  - `GET /api/v1/chat/sessions/{sessionId}/messages`
  - `GET /api/v1/chat/sessions/{sessionId}/state`

- [ ] **Step 1: Write the failing test**

```python
def test_create_list_and_get_session(client, user_id):
    headers = {"X-User-Id": str(user_id)}

    created = client.post("/api/v1/chat/sessions", headers=headers)
    assert created.status_code == 200
    session_id = created.json()["sessionId"]

    listed = client.get("/api/v1/chat/sessions", headers=headers)
    assert listed.status_code == 200
    assert any(item["sessionId"] == session_id for item in listed.json()["list"])

    detail = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["sessionId"] == session_id


def test_missing_user_header_returns_401(client):
    response = client.post("/api/v1/chat/sessions")

    assert response.status_code == 401
    assert response.json()["errorCode"] == "UNAUTHORIZED"


def test_cannot_read_another_users_session(client, user_id, other_user_id):
    headers = {"X-User-Id": str(user_id)}
    other_headers = {"X-User-Id": str(other_user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.get(f"/api/v1/chat/sessions/{session_id}", headers=other_headers)

    assert response.status_code == 404
```

`tests/customer_service/conftest.py` should provide:
- `client` using `TestClient(customer_service.main.app)`.
- `user_id` / `other_user_id` from `SELECT id FROM users ... LIMIT 2`; skip if fewer than 2 users.
- An autouse transaction wrapper monkeypatching `app.database.get_connection` so tests roll back (copy the `TransactionalConnection` pattern from `tests/conftest.py`).
- A session-scoped `init_cs_schema()` call.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_sessions_api.py -v`
Expected: FAIL with 404 (route not found) or missing dependencies.

- [ ] **Step 3: Implement repository, dependency, schemas, router**

- `customer_service/errors.py`: `AppError(status_code, detail, error_code)` and FastAPI exception handlers registered in `main.py`.
- `customer_service/dependencies.py`:

```python
from typing import Annotated
from fastapi import Header
from .errors import AppError

def get_current_user_id(
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> int:
    if x_user_id is None or not x_user_id.strip().isdigit():
        raise AppError(401, "缺少或非法 X-User-Id", "UNAUTHORIZED")
    return int(x_user_id)
```

- `customer_service/schemas.py`: Pydantic response models for session/message/state.
- `customer_service/repositories/chat.py`: implement the SQL using `fetch_one`, `fetch_all`, `db_cursor`, `count_total`, `make_no`, `local_now`, `format_datetime`, `offset_limit`. `create_session` inserts a row with `session_no=make_no("CS")`, `status_code='active'`, timestamps. `get_active_flow` decodes `slots` JSON. `list_suspended_flows` orders by `stack_order DESC`.
- `customer_service/routers/sessions.py`: endpoints; use `get_current_user_id`; 404 when `get_session_for_user` returns None.
- Include the router in `main.py`.
- Register error handlers for `AppError` and `ValueError`.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_sessions_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/repositories customer_service/errors.py customer_service/dependencies.py customer_service/schemas.py customer_service/routers/sessions.py customer_service/main.py tests/customer_service/conftest.py tests/customer_service/test_sessions_api.py
git commit -m "feat(cs): add chat repository and session APIs"
```

---

### Task 7: Travel-Data Client and Order-Status Tool

**Files:**
- Create: `customer_service/tools/__init__.py`
- Create: `customer_service/tools/travel_data.py`
- Create: `customer_service/tools/registry.py`
- Test: `tests/customer_service/test_travel_data_client.py`

**Interfaces:**
- Produces: `TravelDataError(code: str, message: str)`.
- Produces: `TravelDataClient(base_url: str, timeout: float = 3.0, transport: httpx.AsyncBaseTransport | None = None)` with:
  - `async get_me(user_id: int) -> dict`
  - `async list_orders(user_id: int, page_no: int = 1, page_size: int = 100) -> dict`
  - `async find_order_by_no(user_id: int, order_no: str) -> dict | None`
  - `async get_order_detail(user_id: int, order_id: int) -> dict`
- Produces: `ToolRegistry(travel_data).execute(tool_name: str, *, user_id: int, slots: dict) -> dict`, supporting `get_order_status`.

- [ ] **Step 1: Write the failing test**

Use `httpx.MockTransport`:

```python
import asyncio
import httpx

from customer_service.tools.travel_data import TravelDataClient, TravelDataError

ORDERS = {
    "list": [{"orderId": 7, "orderNo": "ORD0000000001", "statusCode": "paid"}],
    "pageNo": 1,
    "pageSize": 100,
    "total": 1,
}
DETAIL = {
    "orderId": 7,
    "orderNo": "ORD0000000001",
    "statusCode": "paid",
    "payableAmount": 899.0,
    "items": [],
}


def handler(request: httpx.Request) -> httpx.Response:
    assert request.headers["X-User-Id"] == "10001"
    if request.url.path.endswith("/orders"):
        return httpx.Response(200, json=ORDERS)
    if request.url.path.endswith("/orders/7"):
        return httpx.Response(200, json=DETAIL)
    return httpx.Response(404, json={"detail": "not found"})


def test_find_order_by_no_and_get_detail():
    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(handler),
    )
    found = asyncio.run(client.find_order_by_no(10001, "ORD0000000001"))
    detail = asyncio.run(client.get_order_detail(10001, 7))

    assert found["orderId"] == 7
    assert detail["statusCode"] == "paid"


def test_missing_order_returns_none():
    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={"list": [], "total": 0})
        ),
    )
    assert asyncio.run(client.find_order_by_no(10001, "NOPE")) is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_travel_data_client.py -v`
Expected: FAIL with missing module.

- [ ] **Step 3: Implement the client and tool**

- Use `httpx.AsyncClient(base_url=..., timeout=timeout, transport=transport, headers={"X-User-Id": str(user_id)})` per request; do not share a mutable client across users.
- `find_order_by_no`: loop `page_no` 1..10 with `pageSize=100`; match `item["orderNo"] == order_no`; return the item; if no match, return None. Raise `TravelDataError("TRAVEL_DATA_UNAVAILABLE", ...)` on transport errors; raise `TravelDataError("NOT_FOUND", ...)` on 404 for detail.
- `get_order_status` tool: call `find_order_by_no`; if None raise `TravelDataError("NOT_FOUND", "订单不存在")`; call `get_order_detail`; return the detail dict.
- ToolRegistry maps `"get_order_status"` to this function.
- Tests also cover 404/timeout mapping (Review Focus #4).

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/customer_service/test_travel_data_client.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/tools tests/customer_service/test_travel_data_client.py
git commit -m "feat(cs): add travel-data client and order-status tool"
```

---

### Task 8: Chat Orchestrator and Non-Streaming Chat API

**Files:**
- Create: `customer_service/services/__init__.py`
- Create: `customer_service/services/chat.py`
- Create: `customer_service/routers/chat.py`
- Modify: `customer_service/main.py` (include chat router)
- Modify: `customer_service/schemas.py` (message request/response)
- Create: `tests/customer_service/test_chat_service.py`
- Create: `tests/customer_service/test_chat_api.py`

**Interfaces:**
- Produces: `ChatService(repository: ChatRepository, llm: LLMClient, tools: ToolRegistry, state_machine: StateMachine)`.
- Produces: `async ChatService.handle(user_id: int, session_id: int, request: MessageRequest) -> ChatResponse`.
- Produces endpoints:
  - `POST /api/v1/chat/sessions/{sessionId}/messages`
  - (SSE endpoint is Phase 2; not in this task.)

`MessageRequest` fields: `messageType` (`text`/`business_object`), `content: str | None`, `objectType: str | None`, `payload: dict | None`.

`ChatResponse` fields: `messageId`, `sessionId`, `reply`, `intent`, `confidence`, `flow` (`flowStateId`, `flowCode`, `status`, `slots`), `toolResults`, `sessionState`.

- [ ] **Step 1: Write the failing tests**

`test_chat_service.py` uses an in-memory fake repository, fake tools, and `MockLLMClient`:

```python
def test_chat_service_asks_for_order_no_then_completes():
    # 1. "查订单" with no number -> reply asks for order number
    # 2. "ORD0000000001" -> tool returns paid order -> reply contains status
    ...
```

`test_chat_api.py` uses `TestClient` with dependency overrides for the repository/tools/LLM, or a real DB repository plus fake travel-data. Minimum cases:

```python
def test_chat_api_order_status_flow(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    first = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "帮我查订单"},
    )
    assert first.status_code == 200
    assert "订单号" in first.json()["reply"]

    second = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    assert second.status_code == 200
    assert "已支付" in second.json()["reply"]
```

Also test:
- Missing `X-User-Id` → 401 (Review Focus #1).
- Missing orderNo → asks, no tool call (Review Focus #2).
- Unknown input → clarification/chit-chat, 200 (Review Focus #3).
- Travel-data not found → user-readable reply, no fabricated data (Review Focus #4).
- Session from another user → 404 (Review Focus #5).

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_chat_service.py tests/customer_service/test_chat_api.py -v`
Expected: FAIL with missing `ChatService`/routes.

- [ ] **Step 3: Implement `ChatService` and the chat router**

`ChatService.handle` flow:

1. Load session; if None raise `AppError(404, "会话不存在", "NOT_FOUND")`.
2. Load active flow and recent messages (limit 20).
3. Build `LLMContext` and call `await llm.interpret`.
4. Call `state_machine.decide(active_flow, interpretation)`.
5. Branch on `decision.action`:
   - `ASK` / `CONFIRM` / `CLARIFY`: reply = `decision.prompt` or a clarification; persist user + assistant messages and the flow snapshot.
   - `EXECUTE`: call `await tools.execute(decision.tool_name, user_id=user_id, slots=decision.flow.slots)`; on success, generate reply via `llm.generate_reply(ReplyContext(...))`; mark flow `completed`; persist. On `TravelDataError`, reply with a user-readable message; mark flow `active`/`interrupted` as appropriate; persist; do not invent data.
   - `CANCEL`: reply = "已取消当前任务。"; flow cancelled; persist.
   - `CHITCHAT`: generate reply via `llm.generate_reply`; persist messages, no flow.
   - `RESUME` / `SUSPEND`: Phase 1 can return a clarification ("恢复暂存任务将在下一阶段支持") for resume; for suspend, persist old flow suspended and new flow active if the state machine returns both. Phase 1 only supports one flow; if `SUSPEND` occurs, return a clarification. Keep the implementation minimal.
6. Persist user message, assistant message, and flow state in one `db_cursor` transaction. For the fake repository tests, define `ChatRepository.save_turn(...)` in the Protocol. Add this method in Task 6:
   - `save_turn(session_id: int, user_message: NewMessage, assistant_message: NewMessage, flow: FlowSnapshot | None, create_flow: bool) -> SavedTurn`.
   - `MySqlChatRepository` implements it with one `db_cursor`; update `cs_sessions.last_activity_at`.
   - If Task 6's interface list did not include `save_turn`, add it here and update the repository.
7. Return `ChatResponse`.

`customer_service/routers/chat.py` builds a `ChatService` from `MySqlChatRepository` and `ToolRegistry(TravelDataClient(config.travel_data_base_url))` and `MockLLMClient()` when `config.llm_mock` is true. Wrap in a FastAPI dependency `get_chat_service()` so tests can override.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/customer_service/test_chat_service.py tests/customer_service/test_chat_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add customer_service/services customer_service/routers/chat.py customer_service/main.py customer_service/schemas.py customer_service/repositories/chat.py tests/customer_service/test_chat_service.py tests/customer_service/test_chat_api.py
git commit -m "feat(cs): add non-streaming order-status chat flow"
```

---

### Task 9: Phase 1 Acceptance and Documentation

**Files:**
- Create: `customer_service/README.md`
- Create: `tests/customer_service/test_phase1_acceptance.py`
- Modify: root `README.md` (add customer service startup section)

**Interfaces:**
- Consumes all prior tasks.
- Produces: a documented Phase 1 runbook and an end-to-end acceptance test.

- [ ] **Step 1: Write the failing acceptance test**

```python
def test_phase1_full_order_query_flow(client, user_id, fake_travel_data):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    ask = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "我要查订单"},
    )
    assert ask.status_code == 200
    assert "订单号" in ask.json()["reply"]

    done = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    assert done.status_code == 200
    assert "已支付" in done.json()["reply"]

    state = client.get(
        f"/api/v1/chat/sessions/{session_id}/state", headers=headers
    )
    assert state.status_code == 200
    assert state.json()["activeFlow"] is None
```

The test uses the same fake dependency overrides as Task 8; `fake_travel_data` is a fixture in `tests/customer_service/conftest.py`.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/customer_service/test_phase1_acceptance.py -v`
Expected: FAIL until the fixture/wiring is complete.

- [ ] **Step 3: Implement documentation and fixture**

- `customer_service/README.md`: startup order, env vars (`CS_APP_PORT`, `TRAVEL_DATA_BASE_URL`, `LLM_MOCK`), how to run CS schema init, how to run tests, Phase 1 supported flow, known limitations (no SSE, no product/refund/work order yet).
- Root `README.md`: add a short "智能客服服务（Phase 1）" section linking to the CS README and PRD; do not overwrite existing content.
- `tests/customer_service/conftest.py`: add `fake_travel_data` fixture that overrides the chat service dependency with a fake tool registry or a `TravelDataClient` backed by `httpx.MockTransport`.

- [ ] **Step 4: Run the full CS test suite**

Run: `uv run pytest tests/customer_service -v`
Expected: PASS (schema/API tests require MySQL and seeded users; pure unit tests always run)

- [ ] **Step 5: Run the existing travel-data test suite**

Run: `uv run pytest tests -v`
Expected: PASS; no existing travel-data tests are broken by the new `customer_service` package or root README change.

- [ ] **Step 6: Commit**

```bash
git add customer_service/README.md README.md tests/customer_service/test_phase1_acceptance.py tests/customer_service/conftest.py
git commit -m "docs(cs): add phase 1 runbook and acceptance test"
```

---

## Self-Review

**Spec coverage (Phase 1 slice):**

| PRD section | Phase 1 coverage |
| --- | --- |
| 3.3 service/port/config | Task 1 |
| 4.2.1 order status query | Tasks 2–4, 7–8 |
| 4.3.1–4.3.2 slot collection/context | Task 4 |
| 4.3.5 cancel | Task 4 |
| 4.6.1 text messages | Task 8 |
| 4.8 session create/list/history/state | Task 6 |
| 6.2 `cs_` tables | Task 5 |
| 7.1/7.2/7.3 non-streaming APIs | Tasks 6, 8 |
| 8.1 persistence + transaction | Task 8 |
| 9.1 AC-04/AC-06 | Task 9 |
| 9.2 AC-11/AC-12/AC-15 | Tasks 4, 8 |
| 9.4 AC-25/AC-26/AC-27/AC-28 | Task 6 |

**Deliberately deferred to later plans:** product inquiry, travel info by date, refund, work order, FAQ/knowledge, business object messages, SSE, demo page, traces, demo fixtures, full LLM adapter, staff/ops workbench.

**Type consistency:** `FlowSnapshot` is defined in `domain/models.py` and used by `llm/base.py`, `state_machine.py`, and `repositories/chat.py`. `ChatRepository.save_turn` is introduced in Task 6's interface list and implemented in Task 8; both must use the same signature. `TurnAction` values are used consistently.

**Review Focus coverage:**

| Review Focus item | Test |
| --- | --- |
| Missing/invalid `X-User-Id` | `test_sessions_api.py`, `test_chat_api.py` |
| Missing `orderNo` | `test_state_machine.py`, `test_chat_service.py` |
| Unknown/ambiguous LLM output | `test_llm_mock.py`, `test_chat_service.py` |
| Travel-data 404/timeout | `test_travel_data_client.py`, `test_chat_service.py` |
| Cross-user session access | `test_sessions_api.py` |

---

## Execution Handoff

The user has delegated step-by-step execution. Recommended execution mode: **Native** (`superpowers:executing-plans`) — the tasks are tightly coupled through shared interfaces (`FlowSnapshot`, `ChatRepository`, `LLMClient`), so one implementer keeps the contracts consistent. Start with Task 1 and stop after each task's tests pass and the commit is made, so the user can review progress.
