const test = require("node:test");
const assert = require("node:assert/strict");

global.getApp = () => ({ globalData: { apiBaseUrl: "http://localhost", familyId: "family-test" } });
const { normalizedError } = require("../../apps/miniprogram/utils/api");

test("API errors preserve stable backend message", () => {
  assert.equal(normalizedError({ data: { error: { message: "没有找到" } } }), "没有找到");
});

test("validation errors are understandable", () => {
  assert.equal(normalizedError({ data: { detail: [{ msg: "Field required" }] } }), "Field required");
});

test("photo upload preserves the typed rejection code and HTTP status", async () => {
  const { uploadSubmission } = require("../../apps/miniprogram/utils/api");
  global.wx = { uploadFile({ success }) {
    success({ statusCode: 409, data: JSON.stringify({ error: {
      code: "automatic_intake_disabled", message: "请使用手动确认"
    } }) });
    return {};
  } };
  await assert.rejects(uploadSubmission("synthetic", {}), error =>
    error.statusCode === 409 && error.code === "automatic_intake_disabled" && error.message === "请使用手动确认");
});
