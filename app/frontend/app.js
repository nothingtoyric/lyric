/* TravelMind mock UI */
(() => {
  const SESSIONS_KEY = "travelmind.sessions.v1";
  const MEMORIES_KEY = "travelmind.memories.v1";
  const MODEL_KEY = "travelmind.model.v1";

  const state = {
    sessions: [],
    memories: [],
    currentSessionId: null,
    modelCode: "deepseek-v3",
    streaming: true,
    busy: false,
  };

  const el = {
    modelSelect: document.getElementById("modelSelect"),
    modelBadge: document.getElementById("modelBadge"),
    memoryBadge: document.getElementById("memoryBadge"),
    newSessionBtn: document.getElementById("newSessionBtn"),
    sessionList: document.getElementById("sessionList"),
    memoryList: document.getElementById("memoryList"),
    memoryInput: document.getElementById("memoryInput"),
    addMemoryBtn: document.getElementById("addMemoryBtn"),
    toolList: document.getElementById("toolList"),
    chatTitle: document.getElementById("chatTitle"),
    chatSub: document.getElementById("chatSub"),
    messages: document.getElementById("messages"),
    composer: document.getElementById("composer"),
    sendBtn: document.getElementById("sendBtn"),
    streamToggle: document.getElementById("streamToggle"),
    debugIntent: document.getElementById("debugIntent"),
    debugConfidence: document.getElementById("debugConfidence"),
    debugFlow: document.getElementById("debugFlow"),
    debugShortMemory: document.getElementById("debugShortMemory"),
    debugMemoryHits: document.getElementById("debugMemoryHits"),
    debugTools: document.getElementById("debugTools"),
    debugRag: document.getElementById("debugRag"),
    toast: document.getElementById("toast"),
  };

  const escapeHtml = (value) =>
    String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");

  const load = (key, fallback) => {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  };

  const save = (key, value) => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* ignore quota errors in demo */
    }
  };

  const currentSession = () =>
    state.sessions.find((session) => session.id === state.currentSessionId) || null;

  const currentModel = () =>
    TravelMindMock.MODELS.find((model) => model.code === state.modelCode) ||
    TravelMindMock.MODELS[0];

  const toast = (message) => {
    el.toast.textContent = message;
    el.toast.classList.add("show");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => el.toast.classList.remove("show"), 2200);
  };

  const formatTime = (iso) => {
    if (!iso) return "";
    return iso.length > 16 ? iso.slice(5, 16) : iso;
  };

  const scrollToBottom = () => {
    el.messages.scrollTop = el.messages.scrollHeight;
  };

  const persistSessions = () => save(SESSIONS_KEY, state.sessions);
  const persistMemories = () => save(MEMORIES_KEY, state.memories);

  const createSession = () => {
    const session = TravelMindMock.createSession(state.modelCode);
    state.sessions.unshift(session);
    state.currentSessionId = session.id;
    persistSessions();
    renderAll();
    el.composer.focus();
    return session;
  };

  const selectSession = (id) => {
    if (!state.sessions.some((session) => session.id === id)) return;
    state.currentSessionId = id;
    state.modelCode = currentSession()?.modelCode || state.modelCode;
    save(MODEL_KEY, state.modelCode);
    renderAll();
  };

  const modelOptions = () => {
    el.modelSelect.innerHTML = TravelMindMock.MODELS.map(
      (model) =>
        `<option value="${escapeHtml(model.code)}">${escapeHtml(model.name)} · ${escapeHtml(model.provider)}</option>`
    ).join("");
    el.modelSelect.value = state.modelCode;
  };

  const renderSessions = () => {
    if (state.sessions.length === 0) {
      el.sessionList.innerHTML = '<div class="memory-empty">还没有会话</div>';
      return;
    }
    el.sessionList.innerHTML = state.sessions
      .map((session) => {
        const active = session.id === state.currentSessionId ? " active" : "";
        const model = TravelMindMock.MODELS.find((item) => item.code === session.modelCode);
        const count = session.messages.filter((message) => message.role === "user").length;
        return `
          <div class="session-item${active}" data-session-id="${escapeHtml(session.id)}">
            <div class="session-item-title">${escapeHtml(session.title || "新会话")}</div>
            <div class="session-item-meta">
              <span>${escapeHtml(model ? model.name : session.modelCode)}</span>
              <span>${count} 轮</span>
            </div>
          </div>`;
      })
      .join("");
  };

  const renderMemories = () => {
    if (state.memories.length === 0) {
      el.memoryList.innerHTML = '<div class="memory-empty">暂无长期记忆</div>';
    } else {
      el.memoryList.innerHTML = state.memories
        .map(
          (memory) => `
          <div class="memory-item" data-memory-id="${escapeHtml(memory.id)}">
            <span>${escapeHtml(memory.key)}：${escapeHtml(memory.value)}</span>
            <button type="button" title="删除" data-remove-memory="${escapeHtml(memory.id)}">×</button>
          </div>`
        )
        .join("");
    }
    el.memoryBadge.textContent = `长期记忆 ${state.memories.length}`;
  };

  const renderTools = () => {
    el.toolList.innerHTML = TravelMindMock.TOOLS.map(
      (tool) => `
        <div class="tool-item">
          <span class="tool-dot"></span>
          <span>${escapeHtml(tool.name)}</span>
          <small>${escapeHtml(tool.note)}</small>
        </div>`
    ).join("");
  };

  const welcomeHtml = () => `
    <div class="welcome">
      <div class="welcome-mark">TM</div>
      <h2>今天想了解什么？</h2>
      <p>我可以查询产品与订单、查看出行安排、申请退款、提交工单，也可以基于 FAQ / 知识库回答政策问题。</p>
      <div class="suggestions">
        <button class="suggestion" data-prompt="推荐三亚的五星级酒店">推荐三亚酒店</button>
        <button class="suggestion" data-prompt="查订单 ORD20250501001">查询订单</button>
        <button class="suggestion" data-prompt="下周一我有啥出行安排？">查看行程</button>
        <button class="suggestion" data-prompt="酒店可以提前入住吗？">咨询政策</button>
        <button class="suggestion" data-prompt="我要退款 ORD20250501001">申请退款</button>
        <button class="suggestion" data-prompt="我要投诉酒店房间和描述不一致">提交工单</button>
      </div>
    </div>`;

  const toolCardsHtml = (toolCalls) => {
    if (!toolCalls || toolCalls.length === 0) return "";
    return toolCalls
      .map(
        (call) => `
        <div class="tool-card">
          <div class="tool-card-head">
            <span>工具调用 · ${escapeHtml(call.name)}</span>
            <span class="tool-status">${escapeHtml(call.status || "success")}</span>
          </div>
          <pre>${escapeHtml(
            JSON.stringify(
              { input: call.input || {}, output: call.output || {} },
              null,
              2
            )
          )}</pre>
        </div>`
      )
      .join("");
  };

  const ragCardsHtml = (sources) => {
    if (!sources || sources.length === 0) return "";
    return `
      <div class="rag-card">
        <div class="rag-card-head"><span>RAG 引用来源</span><span>${sources.length} 条</span></div>
        <ul class="rag-list">
          ${sources
            .map(
              (source) =>
                `<li><strong>${escapeHtml(source.title)}</strong>（${escapeHtml(
                  source.category
                )}）<br />${escapeHtml(source.snippet)}</li>`
            )
            .join("")}
        </ul>
      </div>`;
  };

  const messageMetaHtml = (message) => {
    const meta = message.meta;
    if (!meta) return "";
    const chips = [
      meta.intent ? `<span class="chip teal">${escapeHtml(meta.intent)}</span>` : "",
      meta.flow ? `<span class="chip">${escapeHtml(meta.flow)}</span>` : "",
      meta.modelName ? `<span class="chip">${escapeHtml(meta.modelName)}</span>` : "",
      typeof meta.confidence === "number"
        ? `<span class="chip gold">${(meta.confidence * 100).toFixed(0)}%</span>`
        : "",
    ].join("");
    return `<div class="message-meta">${chips}</div>`;
  };

  const renderMessages = () => {
    const session = currentSession();
    if (!session || session.messages.length === 0) {
      el.messages.innerHTML = welcomeHtml();
      updateChatHeader();
      return;
    }
    el.messages.innerHTML = session.messages
      .map((message) => {
        const isUser = message.role === "user";
        const avatar = isUser ? "你" : "AI";
        const content = escapeHtml(message.content || "");
        const typing = message.typing ? " typing-cursor" : "";
        const toolCards = isUser ? "" : toolCardsHtml(message.meta?.toolCalls);
        const ragCards = isUser ? "" : ragCardsHtml(message.meta?.ragSources);
        return `
          <div class="message-row ${isUser ? "user" : "assistant"}" id="msg-${escapeHtml(
          message.id
        )}">
            <div class="avatar">${avatar}</div>
            <div class="bubble">
              <span class="bubble-text${typing}">${content}</span>
              ${isUser ? "" : toolCards}
              ${isUser ? "" : ragCards}
              ${isUser ? "" : messageMetaHtml(message)}
            </div>
          </div>`;
      })
      .join("");
    updateChatHeader();
    scrollToBottom();
  };

  const updateChatHeader = () => {
    const session = currentSession();
    const model = currentModel();
    el.chatTitle.textContent = session?.title || "新会话";
    el.chatSub.textContent = session
      ? `${model.name} · ${session.messages.filter((m) => m.role === "user").length} 轮对话`
      : "选择模型后开始对话";
    el.modelBadge.textContent = model.name;
    el.memoryBadge.textContent = `长期记忆 ${state.memories.length}`;
    el.debugShortMemory.textContent = `${session?.messages.length || 0} 条消息`;
  };

  const renderDebug = (meta) => {
    if (!meta) return;
    el.debugIntent.textContent = meta.intent || "—";
    el.debugConfidence.textContent =
      typeof meta.confidence === "number" ? `${(meta.confidence * 100).toFixed(0)}%` : "—";
    el.debugFlow.textContent = meta.flow || "—";
    el.debugMemoryHits.textContent =
      meta.memoryUsed && meta.memoryUsed.length ? meta.memoryUsed.join("；") : "—";
    el.debugTools.textContent =
      meta.toolCalls && meta.toolCalls.length
        ? meta.toolCalls.map((call) => call.name).join(" · ")
        : "—";
    el.debugRag.textContent =
      meta.ragSources && meta.ragSources.length
        ? meta.ragSources.map((source) => source.title).join(" · ")
        : "—";
  };

  const renderAll = () => {
    modelOptions();
    renderSessions();
    renderMemories();
    renderTools();
    renderMessages();
    el.streamToggle.checked = state.streaming;
  };

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  const typewriter = async (element, text, sessionId, messageId) => {
    const chunkSize = 2;
    element.classList.add("typing-cursor");
    for (let index = 0; index < text.length; index += chunkSize) {
      const session = currentSession();
      if (!session || session.id !== sessionId) return;
      const message = session.messages.find((item) => item.id === messageId);
      if (!message) return;
      message.content = text.slice(0, index + chunkSize);
      element.textContent = message.content;
      element.classList.add("typing-cursor");
      scrollToBottom();
      await sleep(16);
    }
    element.textContent = text;
    element.classList.remove("typing-cursor");
  };

  const sendMessage = async (rawText) => {
    const text = (rawText || "").trim();
    if (!text || state.busy) return;
    const session = currentSession() || createSession();
    state.busy = true;
    el.sendBtn.disabled = true;

    if (session.messages.filter((message) => message.role === "user").length === 0) {
      session.title = text.length > 18 ? `${text.slice(0, 18)}…` : text;
    }
    session.messages.push({
      id: TravelMindMock.makeId("M"),
      role: "user",
      content: text,
      createdAt: TravelMindMock.nowTime(),
    });
    session.updatedAt = TravelMindMock.nowTime();
    persistSessions();
    renderMessages();

    const meta = TravelMindMock.buildReply(text, session, state.modelCode, state.memories);
    if (meta.memoryCandidate) {
      const exists = state.memories.some(
        (memory) =>
          memory.key === meta.memoryCandidate.key &&
          memory.value === meta.memoryCandidate.value
      );
      if (!exists) {
        state.memories.unshift({
          id: TravelMindMock.makeId("MEM"),
          key: meta.memoryCandidate.key,
          value: meta.memoryCandidate.value,
          createdAt: TravelMindMock.nowTime(),
        });
        persistMemories();
        renderMemories();
        toast("已写入长期记忆");
      }
    }

    const assistant = {
      id: TravelMindMock.makeId("M"),
      role: "assistant",
      content: "",
      createdAt: TravelMindMock.nowTime(),
      meta: { ...meta, toolCalls: meta.toolCalls || [], ragSources: meta.ragSources || [] },
    };
    session.messages.push(assistant);
    persistSessions();
    renderMessages();
    renderDebug(meta);

    const textElement = document.querySelector(
      `#msg-${CSS.escape(assistant.id)} .bubble-text`
    );
    if (state.streaming && textElement) {
      assistant.typing = true;
      await typewriter(textElement, meta.reply, session.id, assistant.id);
      assistant.typing = false;
    } else {
      assistant.content = meta.reply;
    }

    session.updatedAt = TravelMindMock.nowTime();
    persistSessions();
    renderMessages();
    renderDebug(meta);
    state.busy = false;
    el.sendBtn.disabled = false;
    el.composer.focus();
  };

  const addMemory = () => {
    const value = el.memoryInput.value.trim();
    if (!value) return;
    const exists = state.memories.some((memory) => memory.value === value);
    if (exists) {
      toast("这条记忆已存在");
      return;
    }
    state.memories.unshift({
      id: TravelMindMock.makeId("MEM"),
      key: "手动记忆",
      value,
      createdAt: TravelMindMock.nowTime(),
    });
    el.memoryInput.value = "";
    persistMemories();
    renderMemories();
    toast("已添加长期记忆");
  };

  const removeMemory = (id) => {
    state.memories = state.memories.filter((memory) => memory.id !== id);
    persistMemories();
    renderMemories();
    toast("已删除长期记忆");
  };

  const bindEvents = () => {
    el.newSessionBtn.addEventListener("click", () => {
      createSession();
      toast("已创建新会话");
    });

    el.sessionList.addEventListener("click", (event) => {
      const item = event.target.closest("[data-session-id]");
      if (item) selectSession(item.dataset.sessionId);
    });

    el.modelSelect.addEventListener("change", () => {
      const nextModel = el.modelSelect.value;
      const session = currentSession();
      state.modelCode = nextModel;
      save(MODEL_KEY, nextModel);
      if (session && session.messages.length > 0) {
        createSession();
        toast("切换模型已创建新会话");
      } else if (session) {
        session.modelCode = nextModel;
        persistSessions();
        renderAll();
      } else {
        createSession();
      }
    });

    el.addMemoryBtn.addEventListener("click", addMemory);
    el.memoryInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        addMemory();
      }
    });

    el.memoryList.addEventListener("click", (event) => {
      const button = event.target.closest("[data-remove-memory]");
      if (button) removeMemory(button.dataset.removeMemory);
    });

    el.messages.addEventListener("click", (event) => {
      const suggestion = event.target.closest("[data-prompt]");
      if (suggestion) sendMessage(suggestion.dataset.prompt);
    });

    el.sendBtn.addEventListener("click", () => {
      const text = el.composer.value;
      el.composer.value = "";
      el.composer.style.height = "auto";
      sendMessage(text);
    });

    el.composer.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        const text = el.composer.value;
        el.composer.value = "";
        el.composer.style.height = "auto";
        sendMessage(text);
      }
    });

    el.composer.addEventListener("input", () => {
      el.composer.style.height = "auto";
      el.composer.style.height = `${Math.min(el.composer.scrollHeight, 140)}px`;
    });

    el.streamToggle.addEventListener("change", () => {
      state.streaming = el.streamToggle.checked;
    });
  };

  const init = () => {
    state.sessions = load(SESSIONS_KEY, []);
    state.memories = load(MEMORIES_KEY, []);
    state.modelCode = load(MODEL_KEY, TravelMindMock.MODELS[0].code);
    if (!TravelMindMock.MODELS.some((model) => model.code === state.modelCode)) {
      state.modelCode = TravelMindMock.MODELS[0].code;
    }
    state.currentSessionId = state.sessions[0]?.id || null;
    if (state.sessions.length === 0) {
      const session = TravelMindMock.createSession(state.modelCode);
      state.sessions.push(session);
      state.currentSessionId = session.id;
      persistSessions();
    }
    bindEvents();
    renderAll();
  };

  document.addEventListener("DOMContentLoaded", init);
})();
