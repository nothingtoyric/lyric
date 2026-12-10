from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SessionResponse(BaseModel):
    sessionId: int
    sessionNo: str
    userId: int
    statusCode: str
    createdAt: str
    updatedAt: str
    lastActivityAt: str


class SessionListResponse(BaseModel):
    list: list[SessionResponse]
    pageNo: int
    pageSize: int
    total: int


class MessageResponse(BaseModel):
    messageId: int
    sessionId: int
    flowStateId: int | None = None
    role: str
    messageType: str
    content: str | None = None
    payload: dict[str, Any] | None = None
    intent: str | None = None
    confidence: float | None = None
    flowCode: str | None = None
    createdAt: str


class MessageListResponse(BaseModel):
    list: list[MessageResponse]
    pageNo: int
    pageSize: int
    total: int


class FlowStateResponse(BaseModel):
    flowStateId: int
    flowCode: str
    statusCode: str
    stepCode: str
    slots: dict[str, Any] = Field(default_factory=dict)
    stackOrder: int | None = None


class SessionStateResponse(BaseModel):
    activeFlow: FlowStateResponse | None = None
    suspendedFlows: list[FlowStateResponse] = Field(default_factory=list)
    lastActivityAt: str | None = None


class MessageRequest(BaseModel):
    messageType: str = "text"
    content: str | None = None
    objectType: str | None = None
    payload: dict[str, Any] | None = None


class ChatFlowResponse(BaseModel):
    flowStateId: int | None = None
    flowCode: str
    status: str
    slots: dict[str, Any] = Field(default_factory=dict)


class ToolResultResponse(BaseModel):
    tool: str
    status: str


class ChatResponse(BaseModel):
    messageId: int
    sessionId: int
    reply: str
    intent: str
    confidence: float
    flow: ChatFlowResponse | None = None
    toolResults: list[ToolResultResponse] = Field(default_factory=list)
    sessionState: SessionStateResponse
