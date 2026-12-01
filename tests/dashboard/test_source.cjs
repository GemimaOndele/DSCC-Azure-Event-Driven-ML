// Choix de la source du tableau de bord : Function App (/api/recent) ou simulé.
const test = require("node:test");
const assert = require("node:assert/strict");
const { resolveSource } = require("../../web/data.js");

const cfg = (apiBaseUrl, extra = {}) => ({ apiBaseUrl, recentPath: "/api/recent", ...extra });
const FUNC = "https://func-g2cc.azurewebsites.net";

test("sans URL configurée : mode simulé", () => {
  assert.deepEqual(resolveSource(cfg(""), ""), { mode: "mock", url: null, reason: "not-configured" });
});
test("URL de la Function App : appel de /api/recent", () => {
  assert.equal(resolveSource(cfg(FUNC), "").url, FUNC + "/api/recent");
  assert.equal(resolveSource(cfg(FUNC + "/"), "").url, FUNC + "/api/recent");
  assert.equal(resolveSource(cfg(FUNC, { recentPath: "api/recent" }), "").mode, "live");
  assert.equal(resolveSource(cfg(FUNC, { recentPath: "api/recent" }), "").url, FUNC + "/api/recent");
});
test("?mock=1 force le simulé même si l'URL est configurée", () => {
  assert.equal(resolveSource(cfg(FUNC), "?mock=1").mode, "mock");
});
test("?api= accepte localhost et *.azurewebsites.net", () => {
  assert.equal(resolveSource(cfg(""), "?api=http://127.0.0.1:7071").url, "http://127.0.0.1:7071/api/recent");
  assert.equal(resolveSource(cfg(""), "?api=http://localhost:7071/").url, "http://localhost:7071/api/recent");
  assert.equal(resolveSource(cfg(""), "?api=" + encodeURIComponent(FUNC)).url, FUNC + "/api/recent");
});
test("?api= refuse les autres hôtes (lien piégé) et garde la config", () => {
  assert.equal(resolveSource(cfg(""), "?api=https://evil.example.com").mode, "mock");
  assert.equal(resolveSource(cfg(FUNC), "?api=https://evil.example.com").url, FUNC + "/api/recent");
  assert.equal(resolveSource(cfg(""), "?api=http://func-x.azurewebsites.net").mode, "mock");
  assert.equal(resolveSource(cfg(""), "?api=javascript:alert(1)").mode, "mock");
});
test("URL invalide dans config.js : mode simulé signalé", () => {
  assert.deepEqual(resolveSource(cfg("pas-une-url"), ""), { mode: "mock", url: null, reason: "invalid" });
  assert.equal(resolveSource(cfg("ftp://x"), "").mode, "mock");
  assert.equal(resolveSource(cfg(FUNC + "?code=secret"), "").mode, "mock");
});
test("API locale signalée comme telle (badge distinct de « Données Azure »)", () => {
  assert.equal(resolveSource(cfg(""), "?api=http://127.0.0.1:7071").local, true);
  assert.equal(resolveSource(cfg(FUNC), "").local, false);
});
