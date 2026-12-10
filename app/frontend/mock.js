/* TravelMind mock engine: models, tools, RAG, memory and streaming-friendly replies. */
const TravelMindMock = (() => {
  const MODELS = [
    {
      code: "deepseek-v3",
      name: "DeepSeek V3",
      provider: "DeepSeek",
      description: "通用对话，适合日常咨询",
      capabilities: ["chat", "streaming", "tools"],
      isDefault: true,
    },
    {
      code: "deepseek-r1",
      name: "DeepSeek R1",
      provider: "DeepSeek",
      description: "推理增强，适合复杂售后",
      capabilities: ["chat", "reasoning", "streaming"],
    },
    {
      code: "claude-opus",
      name: "Claude Opus",
      provider: "Anthropic",
      description: "复杂任务与长上下文",
      capabilities: ["chat", "reasoning", "streaming"],
    },
    {
      code: "mock-fast",
      name: "Mock Fast",
      provider: "Local",
      description: "离线演示，零延迟",
      capabilities: ["chat", "mock"],
    },
  ];

  const TOOLS = [
    { code: "find_order_by_no", name: "订单号查询", status: "active", note: "travel-data" },
    { code: "get_order_detail", name: "订单详情", status: "active", note: "travel-data" },
    { code: "create_refund_request", name: "退款申请", status: "active", note: "travel-data" },
    { code: "create_work_order", name: "工单创建", status: "active", note: "cs_work_orders" },
    { code: "search_faq", name: "FAQ / 知识库检索", status: "active", note: "RAG" },
  ];

  const KNOWLEDGE = [
    {
      title: "酒店退改政策",
      category: "退款",
      keywords: ["退改", "退款", "取消", "政策"],
      content: "酒店订单在入住前 24 小时可免费取消；入住前 24 小时内取消将收取首晚房费。具体以订单详情中的退改规则为准。",
    },
    {
      title: "入住与提前入住",
      category: "酒店",
      keywords: ["提前入住", "入住时间", "入住", "离店"],
      content: "标准入住时间为 14:00 后，离店时间为 12:00 前。提前入住需视房态，建议提前联系酒店确认。",
    },
    {
      title: "发票申请",
      category: "售后",
      keywords: ["发票", "开票", "报销"],
      content: "订单完成后可在订单详情中申请电子发票，通常 1–3 个工作日内开具；发票抬头需与订单信息一致。",
    },
    {
      title: "行李与托运",
      category: "交通",
      keywords: ["行李", "托运", "登机"],
      content: "经济舱通常包含 1 件 23kg 免费托运行李；具体额度以航司和舱位规则为准，低价票可能不含托运。",
    },
    {
      title: "接送服务预约",
      category: "接送",
      keywords: ["接送", "机场", "包车"],
      content: "接送服务建议至少提前 4 小时预约；航班延误时请及时联系司机或客服更新到达时间。",
    },
    {
      title: "会员积分抵扣",
      category: "会员",
      keywords: ["积分", "会员", "抵扣"],
      content: "会员积分可在下单时抵扣部分金额，积分抵扣比例和上限以订单结算页展示为准。",
    },
  ];

  const ORDER = {
    orderId: 7,
    orderNo: "ORD20250501001",
    statusCode: "paid",
    statusLabel: "已支付",
    orderTypeCode: "hotel_room",
    productName: "三亚海棠湾·豪华海景房",
    amount: 899.0,
    createdAt: "2025-05-01 10:00:00",
    checkIn: "2025-05-01",
    checkOut: "2025-05-03",
    traveler: "张三",
  };

  const nowTime = () => {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  };

  const makeId = (prefix) => `${prefix}${Date.now()}${Math.floor(Math.random() * 900 + 100)}`;

  const createSession = (modelCode) => ({
    id: makeId("S"),
    title: "新会话",
    modelCode,
    messages: [],
    createdAt: nowTime(),
    updatedAt: nowTime(),
  });

  const findOrderNo = (text) => {
    const match = text.match(/\bORD[0-9]{6,}\b/i);
    return match ? match[0].toUpperCase() : null;
  };

  const findKnowledge = (text) => {
    const hits = KNOWLEDGE.map((item) => {
      const score = item.keywords.reduce(
        (total, keyword) => total + (text.includes(keyword) ? 1 : 0),
        0
      );
      return { ...item, score };
    })
      .filter((item) => item.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, 2);
    return hits;
  };

  const findMemoryHits = (text, memories) => {
    if (!Array.isArray(memories) || memories.length === 0) return [];
    const hit = memories.find((memory) => {
      const value = String(memory.value || "");
      return value && (text.includes(value) || text.includes("推荐") || text.includes("酒店"));
    });
    return hit ? [hit] : [];
  };

  const orderToolCalls = (orderNo) => [
    {
      name: "find_order_by_no",
      status: "success",
      input: { orderNo },
      output: { orderId: ORDER.orderId, statusCode: ORDER.statusCode },
    },
    {
      name: "get_order_detail",
      status: "success",
      input: { orderId: ORDER.orderId },
      output: {
        orderNo: ORDER.orderNo,
        statusCode: ORDER.statusCode,
        productName: ORDER.productName,
        amount: ORDER.amount,
      },
    },
  ];

  const buildReply = (text, session, modelCode, memories) => {
    const model = MODELS.find((item) => item.code === modelCode) || MODELS[0];
    const raw = (text || "").trim();
    const orderNo = findOrderNo(raw);
    const memoryHits = findMemoryHits(raw, memories);
    const memoryUsed = memoryHits.map((item) => `${item.key}：${item.value}`);

    // Long-term memory write candidate.
    const rememberMatch = raw.match(/记住[，, ]*(?:我)?(?:偏好|喜欢|常住|习惯)?[：: ]*(.+)/);
    if (rememberMatch) {
      const value = rememberMatch[1].trim().slice(0, 40);
      return {
        intent: "long_memory_write",
        confidence: 0.98,
        flow: "completed",
        modelCode: model.code,
        modelName: model.name,
        reply: `好的，我记住了：${value}。后续对话会自动参考这条长期记忆。`,
        toolCalls: [],
        ragSources: [],
        memoryUsed: [],
        memoryCandidate: { key: "用户偏好", value },
      };
    }

    if (/退款/.test(raw)) {
      if (!orderNo) {
        return {
          intent: "refund_request",
          confidence: 0.94,
          flow: "collecting_slots",
          modelCode: model.code,
          modelName: model.name,
          reply: "可以帮你申请退款。请先提供订单号，例如 ORD20250501001。",
          toolCalls: [],
          ragSources: [],
          memoryUsed,
        };
      }
      if (/全额|确认|提交/.test(raw)) {
        return {
          intent: "refund_request",
          confidence: 0.96,
          flow: "completed",
          modelCode: model.code,
          modelName: model.name,
          reply: `已提交退款申请：订单 ${orderNo}，明细“豪华海景房”，全额退款 899.00 元，原因“行程变更”。退款申请编号 RR20251210001，当前状态“待处理”，预计 1–3 个工作日处理。`,
          toolCalls: [
            {
              name: "create_refund_request",
              status: "success",
              input: { orderNo, refundType: "full", requestedAmount: 899.0, reason: "行程变更" },
              output: { refundRequestNo: "RR20251210001", statusCode: "pending" },
            },
          ],
          ragSources: [],
          memoryUsed,
        };
      }
      return {
        intent: "refund_request",
        confidence: 0.93,
        flow: "collecting_slots",
        modelCode: model.code,
        modelName: model.name,
        reply: `查到订单 ${orderNo} 有 1 个可退明细“豪华海景房”，可退金额 899.00 元。请选择退款类型：回复“全额”或“部分退款 + 金额”。`,
        toolCalls: orderToolCalls(orderNo),
        ragSources: [],
        memoryUsed,
      };
    }

    if (/投诉|工单/.test(raw)) {
      if (/查|进度|状态/.test(raw)) {
        return {
          intent: "work_order_query",
          confidence: 0.92,
          flow: "completed",
          modelCode: model.code,
          modelName: model.name,
          reply: "你最近有一个工单：WO20251210001，类型“投诉”，状态“已提交”，预计 24 小时内处理。",
          toolCalls: [
            {
              name: "get_work_order",
              status: "success",
              input: { workOrderNo: "WO20251210001" },
              output: { statusCode: "submitted", expectedAt: "2025-12-11 10:00:00" },
            },
          ],
          ragSources: [],
          memoryUsed,
        };
      }
      return {
        intent: "work_order_submit",
        confidence: 0.95,
        flow: "collecting_slots",
        modelCode: model.code,
        modelName: model.name,
        reply: "已为你创建投诉工单：WO20251210001，关联订单 ORD20250501001，问题描述“酒店房间与预订描述不一致”。工单状态“已提交”，预计 24 小时内处理。",
        toolCalls: [
          {
            name: "create_work_order",
            status: "success",
            input: { workOrderType: "complaint", orderNo: orderNo || ORDER.orderNo },
            output: { workOrderNo: "WO20251210001", statusCode: "submitted" },
          },
        ],
        ragSources: [],
        memoryUsed,
      };
    }

    const earlyKnowledge = findKnowledge(raw);
    if (
      earlyKnowledge.length > 0 &&
      !/订单|ORD/i.test(raw) &&
      /[?？]|可以|吗|政策|规则|提前|发票|行李|积分|退改/.test(raw)
    ) {
      const sourceText = earlyKnowledge
        .map((item, index) => `[${index + 1}] ${item.title}：${item.content}`)
        .join("\n");
      const memoryPrefix = memoryUsed.length
        ? `根据你的长期偏好（${memoryUsed.join("；")}），`
        : "";
      return {
        intent: "faq_query",
        confidence: 0.91,
        flow: "completed",
        modelCode: model.code,
        modelName: model.name,
        reply: `${memoryPrefix}为你查到以下信息：\n${sourceText}`,
        toolCalls: [
          {
            name: "search_faq",
            status: "success",
            input: { query: raw, topK: 2 },
            output: { hits: earlyKnowledge.length },
          },
        ],
        ragSources: earlyKnowledge.map((item) => ({
          title: item.title,
          category: item.category,
          snippet: item.content,
        })),
        memoryUsed,
      };
    }

    if (/出行|行程|入住|离店|哪天|安排/.test(raw)) {
      if (!orderNo && !/下周一|今天|明天/.test(raw)) {
        return {
          intent: "travel_info_query",
          confidence: 0.9,
          flow: "collecting_slots",
          modelCode: model.code,
          modelName: model.name,
          reply: "可以帮你看行程。请提供订单号，或者说“下周一有什么安排”。",
          toolCalls: [],
          ragSources: [],
          memoryUsed,
        };
      }
      return {
        intent: "travel_info_query",
        confidence: 0.94,
        flow: "completed",
        modelCode: model.code,
        modelName: model.name,
        reply: `订单 ${ORDER.orderNo} 的出行安排：${ORDER.productName}，入住 ${ORDER.checkIn}，离店 ${ORDER.checkOut}，入住人 ${ORDER.traveler}。下周一暂无其他行程。`,
        toolCalls: orderToolCalls(ORDER.orderNo),
        ragSources: [],
        memoryUsed,
      };
    }

    if (/订单|ORD/i.test(raw)) {
      if (!orderNo) {
        return {
          intent: "order_status_query",
          confidence: 0.95,
          flow: "collecting_slots",
          modelCode: model.code,
          modelName: model.name,
          reply: "请提供订单号，例如 ORD20250501001。",
          toolCalls: [],
          ragSources: [],
          memoryUsed,
        };
      }
      return {
        intent: "order_status_query",
        confidence: 0.96,
        flow: "completed",
        modelCode: model.code,
        modelName: model.name,
        reply: `订单 ${orderNo} 当前状态为“已支付”，订单类型 hotel_room，产品“${ORDER.productName}”，应付金额 899.00 元，下单时间 ${ORDER.createdAt}。需要我帮你看行程或申请退款吗？`,
        toolCalls: orderToolCalls(orderNo),
        ragSources: [],
        memoryUsed,
      };
    }

    if (/模型|你是谁|什么模型/.test(raw)) {
      return {
        intent: "chit_chat",
        confidence: 0.9,
        flow: "chat",
        modelCode: model.code,
        modelName: model.name,
        reply: `当前会话使用系统已配置的模型：${model.name}（${model.provider}）。模型只能从配置列表中选择，不能任意指定。`,
        toolCalls: [],
        ragSources: [],
        memoryUsed,
      };
    }

    const knowledge = findKnowledge(raw);
    if (knowledge.length > 0) {
      const sourceText = knowledge
        .map((item, index) => `[${index + 1}] ${item.title}：${item.content}`)
        .join("\n");
      const memoryPrefix = memoryUsed.length
        ? `根据你的长期偏好（${memoryUsed.join("；")}），`
        : "";
      return {
        intent: "faq_query",
        confidence: 0.91,
        flow: "completed",
        modelCode: model.code,
        modelName: model.name,
        reply: `${memoryPrefix}为你查到以下信息：\n${sourceText}`,
        toolCalls: [
          {
            name: "search_faq",
            status: "success",
            input: { query: raw, topK: 2 },
            output: { hits: knowledge.length },
          },
        ],
        ragSources: knowledge.map((item) => ({
          title: item.title,
          category: item.category,
          snippet: item.content,
        })),
        memoryUsed,
      };
    }

    if (/酒店|景点|机票|火车|汽车|接送/.test(raw)) {
      const memoryPrefix = memoryUsed.length
        ? `根据你的长期偏好（${memoryUsed.join("；")}），`
        : "";
      return {
        intent: "product_inquiry",
        confidence: 0.9,
        flow: "completed",
        modelCode: model.code,
        modelName: model.name,
        reply: `${memoryPrefix}为你找到 2 个酒店选项：\n1. 三亚海棠湾·豪华海景房，899 元/晚，五星度假\n2. 三亚亚龙湾·海景大床房，699 元/晚，四星商务\n你可以继续问“第一家详情”或“换一批”。`,
        toolCalls: [
          {
            name: "search_hotels",
            status: "success",
            input: { city: "三亚", keyword: raw },
            output: { total: 2, top: ["豪华海景房", "海景大床房"] },
          },
        ],
        ragSources: [],
        memoryUsed,
      };
    }

    if (/你好|谢谢|在吗|嗨|早上好/.test(raw)) {
      return {
        intent: "chit_chat",
        confidence: 0.92,
        flow: "chat",
        modelCode: model.code,
        modelName: model.name,
        reply: "你好，我是 TravelMind 智能客服。可以帮你查酒店、景点、机票/火车票/汽车票、接送服务，也可以查订单、看行程、申请退款或提交工单。你想先了解哪一项？",
        toolCalls: [],
        ragSources: [],
        memoryUsed,
      };
    }

    return {
      intent: "chit_chat",
      confidence: 0.62,
      flow: "chat",
      modelCode: model.code,
      modelName: model.name,
      reply: "我可以帮你查产品、订单和行程，也可以申请退款或提交工单。你可以说得更具体一些，例如“查订单 ORD20250501001”或“酒店可以提前入住吗”。",
      toolCalls: [],
      ragSources: [],
      memoryUsed,
    };
  };

  return {
    MODELS,
    TOOLS,
    KNOWLEDGE,
    createSession,
    buildReply,
    nowTime,
    makeId,
  };
})();

if (typeof module !== "undefined" && module.exports) {
  module.exports = TravelMindMock;
}
