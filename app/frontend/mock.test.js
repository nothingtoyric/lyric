/* Lightweight Node checks for the front-end mock engine. */
const assert = require("node:assert/strict");
const mock = require("./mock.js");

const session = mock.createSession("deepseek-v3");

const order = mock.buildReply("查订单 ORD20250501001", session, "deepseek-v3", []);
assert.equal(order.intent, "order_status_query");
assert.match(order.reply, /已支付/);
assert.equal(order.toolCalls.length, 2);

const missing = mock.buildReply("帮我查订单", session, "deepseek-v3", []);
assert.equal(missing.flow, "collecting_slots");
assert.match(missing.reply, /订单号/);

const rag = mock.buildReply("酒店可以提前入住吗？", session, "deepseek-v3", []);
assert.ok(rag.ragSources.length > 0);
assert.match(rag.reply, /入住/);

const memory = mock.buildReply("记住我偏好靠窗座位", session, "deepseek-v3", []);
assert.equal(memory.memoryCandidate.value, "靠窗座位");

const refund = mock.buildReply("我要退款 ORD20250501001", session, "deepseek-v3", []);
assert.equal(refund.flow, "collecting_slots");

const product = mock.buildReply("推荐三亚的五星级酒店", session, "deepseek-v3", [
  { key: "用户偏好", value: "靠窗座位" },
]);
assert.equal(product.intent, "product_inquiry");
assert.match(product.reply, /靠窗座位/);

console.log("mock engine checks passed");
