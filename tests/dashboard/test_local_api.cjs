// Le faux /api/recent local respecte le contrat de functions/src/service.py::recent.
const test = require("node:test");
const assert = require("node:assert/strict");
const { createMockApi, LIMIT } = require("../../scripts/dashboard-local.cjs");
const { normalise } = require("../../web/data.js");

const ORIGIN = "http://127.0.0.1:8090";

async function withApi(fn) {
  const api = createMockApi({ allowedOrigin: ORIGIN });
  await new Promise((r) => api.server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${api.server.address().port}`;
  try { await fn(api, base); } finally { await new Promise((r) => api.server.close(r)); }
}

test("payload valide pour le tableau de bord, limité à 20", () => withApi(async (api, base) => {
  let body = await (await fetch(base + "/api/recent")).json();
  assert.equal(normalise(body).length, 3);
  for (let i = 0; i < 25; i += 1) api.add();
  body = await (await fetch(base + "/api/recent")).json();
  assert.equal(body.count, LIMIT);
  assert.equal(normalise(body).length, LIMIT);
}));

test("CORS posé uniquement pour l'origine exacte du site", () => withApi(async (_api, base) => {
  const ok = await fetch(base + "/api/recent", { headers: { Origin: ORIGIN } });
  assert.equal(ok.headers.get("access-control-allow-origin"), ORIGIN);
  const other = await fetch(base + "/api/recent", { headers: { Origin: "https://evil.example.com" } });
  assert.equal(other.headers.get("access-control-allow-origin"), null);
}));

test("modes panne et payload invalide", () => withApi(async (_api, base) => {
  await fetch(base + "/_mock/mode?value=down", { method: "POST" });
  assert.equal((await fetch(base + "/api/recent")).status, 503);
  await fetch(base + "/_mock/mode?value=invalid", { method: "POST" });
  const body = await (await fetch(base + "/api/recent")).json();
  assert.throws(() => normalise(body), /invalide/);
}));
