from __future__ import annotations

from typing import Any, List

from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    modelCode: str | None = None


class SessionResponse(BaseModel):
    sessionId: int
    sessionNo: str
    userId: int
    modelCode: str | None = None
    statusCode: str
    createdAt: str
    updatedAt: str
    lastActivityAt: str


class ModelResponse(BaseModel):
    modelCode: str
    modelName: str
    provider: str
    capabilities: list[str] = Field(default_factory=list)
    isDefault: bool = False


class ModelListResponse(BaseModel):
    list: List[ModelResponse] = Field(default_factory=list)
    defaultModelCode: str | None = None


class ToolResponse(BaseModel):
    toolCode: str
    toolName: str
    description: str
    inputSchema: dict[str, Any] = Field(default_factory=dict)
    handlerType: str
    timeoutMs: int


class ToolListResponse(BaseModel):
    list: List[ToolResponse] = Field(default_factory=list)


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
    arguments: dict[str, Any] | None = None
    result: dict[str, Any] | None = None


class MemoryCreateRequest(BaseModel):
    memoryType: str = "preference"
    memoryKey: str
    memoryValue: str
    sourceSessionId: int | None = None
    confidence: float = 1.0


class MemoryResponse(BaseModel):
    memoryId: int
    memoryType: str
    memoryKey: str
    memoryValue: str
    sourceSessionId: int | None = None
    confidence: float
    statusCode: str
    createdAt: str
    updatedAt: str


class MemoryListResponse(BaseModel):
    list: List[MemoryResponse] = Field(default_factory=list)
    total: int = 0


class RagSourceResponse(BaseModel):
    sourceType: str
    sourceId: int
    title: str
    category: str
    content: str
    score: float


class RagSearchResponse(BaseModel):
    query: str
    hits: List[RagSourceResponse] = Field(default_factory=list)


class ChatResponse(BaseModel):
    messageId: int
    sessionId: int
    modelCode: str | None = None
    reply: str
    intent: str
    confidence: float
    flow: ChatFlowResponse | None = None
    toolResults: list[ToolResultResponse] = Field(default_factory=list)
    memoriesUsed: list[MemoryResponse] = Field(default_factory=list)
    ragResults: list[RagSourceResponse] = Field(default_factory=list)
    sessionState: SessionStateResponse
