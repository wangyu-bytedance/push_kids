const assert = require("node:assert/strict");
const api = require("../../apps/miniprogram/utils/api");
const test = require("node:test");

test("Education negotiates exactly once and keeps identity inside its transport", async t => {
  const oldApp = global.getApp;
  const oldWx = global.wx;
  t.after(() => {
    global.getApp = oldApp;
    global.wx = oldWx;
  });
  const context = {
    familyId: "family", apiBaseUrl: "http://localhost/api/v1", apiBasePath: "/api/v1",
    cloudService: "fixture", cloudEnv: "local"
  };
  global.getApp = () => ({ globalData: context });
  let response, last, calls = 0;
  function dispatch(options) {
    calls++;
    last = options;
    options.success(response);
  }
  global.wx = { request: dispatch, cloud: { callContainer: dispatch } };

  assert.equal(typeof api.education, "function");
  for (const useCloud of [false, true]) {
    context.useCloud = useCloud;
    response = { statusCode: 200, data: { schema_version: "edu.2", data: { id: 7 } } };
    assert.deepEqual(await api.education("child", "/mistakes?limit=20"), { id: 7 });
    const prefix = useCloud ? context.apiBasePath : context.apiBaseUrl;
    assert.equal(last.path || last.url, prefix + "/children/child/education/mistakes?limit=20");
    assert.equal(last.header["X-Family-ID"], useCloud ? undefined : context.familyId);
    assert.equal(last.header["X-WX-SERVICE"], useCloud ? context.cloudService : undefined);
    const options = {
      method: "POST", data: { decision: true }, idempotencyKey: "test-key-01",
      capabilities: "fake", historyQuery: "ignore"
    };
    await api.education("child", "/batches/id/confirm", options);
    assert.equal(last.header["X-Client-Capabilities"], "education-2, education-2.1");
    assert.equal(last.header["X-History-Query"], undefined);
    assert.equal(last.header["Idempotency-Key"], "test-key-01");
    assert.equal(last.method, "POST");
    assert.deepEqual(last.data, options.data);
    for (const data of [null, {}, { schema_version: "edu.2" }, { schema_version: "other", data: {} }]) {
      response = { statusCode: 200, data };
      await assert.rejects(api.education("child", "/capabilities"));
    }
    response = { statusCode: 409, data: { error: { code: "stale_revision", message: "stale" } } };
    const before = calls;
    await assert.rejects(api.education("child", "/batches/id/cancel", options),
      { statusCode: 409, code: "stale_revision" });
    for (const child of ["..", "a/b", "x?", ""]) {
      await assert.rejects(api.education(child, "/capabilities"));
    }
    for (const path of ["//host", "/../b", "/%2E%2E/b", "x", "/a\\b", "/a#x"]) {
      await assert.rejects(api.education("child", path));
    }
    await assert.rejects(api.education("child", "/batches/id/cancel", { method: "POST" }));
    assert.equal(calls, before + 1);
  }
});
