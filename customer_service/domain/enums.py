from enum import StrEnum


class Intent(StrEnum):
    PRODUCT_INQUIRY = "product_inquiry"
    ORDER_STATUS_QUERY = "order_status_query"
    WEATHER_QUERY = "weather_query"
    TRAVEL_INFO_QUERY = "travel_info_query"
    TRAVEL_INFO_BY_DATE = "travel_info_by_date"
    REFUND_REQUEST = "refund_request"
    REFUND_STATUS_QUERY = "refund_status_query"
    WORK_ORDER_SUBMIT = "work_order_submit"
    WORK_ORDER_QUERY = "work_order_query"
    FAQ_QUERY = "faq_query"
    KNOWLEDGE_QUERY = "knowledge_query"
    CHIT_CHAT = "chit_chat"
    LONG_MEMORY_WRITE = "long_memory_write"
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
    WEATHER = "weather"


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
