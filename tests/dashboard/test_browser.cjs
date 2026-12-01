// Recette navigateur locale : tableau de bord servi sur une origine, faux /api/recent
// sur une autre (comme $web et la Function App), Chromium headless via Playwright.
// Ignoré si Playwright n'est pas installé (npm i --no-save playwright && npx playwright install chromium).
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { createMockApi, createStaticServer } = require("../../scripts/dashboard-local.cjs");

let chromium = null;
try { ({ chromium } = require("playwright")); } catch (error) { /* skip below */ }
const skip = chromium ? false : "Playwright non installé";
const WEB = path.join(__dirname, "..", "..", "web");
const REFRESH_S = 5; // minimum accepté par app.js ; 30 s en production

const listen = (server) => new Promise((r) => server.listen(0, "127.0.0.1", () => r(server.address().port)));
const close = (server) => new Promise((r) => server.close(r));

async function setup({ corsOrigin, apiMode = "ok", fallbackToMock = true } = {}) {
  const overrides = {}; // lu à chaque requête : config.js est renseignée plus bas
  const site = createStaticServer({ root: WEB, overrides });
  const webPort = await listen(site);
  const webOrigin = `http://127.0.0.1:${webPort}`;
  const api = createMockApi({ allowedOrigin: corsOrigin === undefined ? webOrigin : corsOrigin });
  api.state.mode = apiMode;
  const apiPort = await listen(api.server);
  const apiBase = `http://127.0.0.1:${apiPort}`;
  // Le site sert une config.js de test pointant vers le faux /api/recent.
  overrides["/config.js"] = `window.DSCC_CONFIG = ${JSON.stringify({
    apiBaseUrl: apiBase, recentPath: "/api/recent", refreshSeconds: REFRESH_S,
    requestTimeoutMs: 3000, fallbackToMock,
  })};`;
  const browser = await chromium.launch();
  const page = await browser.newPage();
  // Chart.js vient d'un CDN : on le coupe, le tableau et les KPI restent testables.
  await page.route("https://cdn.jsdelivr.net/**", (route) => route.abort());
  const teardown = async () => { await browser.close(); await close(site); await close(api.server); };
  return { page, api, webOrigin, apiBase, teardown };
}

const badge = (page) => page.locator("#source-badge").textContent();
const rowCount = (page) => page.locator("#results-body tr").count();

test("API joignable : données de l'API, puis nouvelle ligne sans recharger", { skip, timeout: 30000 }, async () => {
  const t = await setup();
  try {
    await t.page.goto(t.webOrigin + "/");
    await t.page.waitForSelector("#source-badge[data-source=local]");
    assert.equal(await badge(t.page), "API locale (test, pas Azure)");
    assert.equal(await rowCount(t.page), 3);
    assert.equal(await t.page.locator("#kpi-files").textContent(), "3");
    assert.ok(await t.page.locator("#error-banner").isHidden());
    t.api.add();
    await t.page.waitForFunction(() => document.querySelectorAll("#results-body tr").length === 4,
      null, { timeout: (REFRESH_S + 3) * 1000 });
    assert.equal(await t.page.locator("#results-body tr td.file").first().textContent(), "local_batch_004.csv");
  } finally { await t.teardown(); }
});

test("API injoignable au démarrage : simulé en repli, puis bascule sur l'API", { skip, timeout: 30000 }, async () => {
  const t = await setup({ apiMode: "down" });
  try {
    await t.page.goto(t.webOrigin + "/");
    await t.page.waitForSelector("#source-badge[data-source=fallback]");
    assert.match(await badge(t.page), /API injoignable/);
    assert.match(await t.page.locator("#error-banner").textContent(), /HTTP 503/);
    assert.ok(await rowCount(t.page) >= 8); // sample-recent.json
    t.api.state.mode = "ok";
    await t.page.waitForSelector("#source-badge[data-source=local]", { timeout: (REFRESH_S + 3) * 1000 });
    assert.equal(await rowCount(t.page), 3);
    assert.ok(await t.page.locator("#error-banner").isHidden());
  } finally { await t.teardown(); }
});

test("après une réponse réelle, une panne garde les données réelles (pas de simulé)", { skip, timeout: 30000 }, async () => {
  const t = await setup();
  try {
    await t.page.goto(t.webOrigin + "/");
    await t.page.waitForSelector("#source-badge[data-source=local]");
    t.api.state.mode = "invalid";
    await t.page.waitForSelector("#error-banner:not([hidden])", { timeout: (REFRESH_S + 3) * 1000 });
    assert.match(await t.page.locator("#error-banner").textContent(), /invalide/);
    assert.equal(await badge(t.page), "API locale (test, pas Azure)");
    assert.equal(await rowCount(t.page), 3);
  } finally { await t.teardown(); }
});

test("CORS non autorisé pour l'origine du site : bloqué par le navigateur, repli signalé", { skip, timeout: 30000 }, async () => {
  const t = await setup({ corsOrigin: "https://autre-origine.example" });
  try {
    await t.page.goto(t.webOrigin + "/");
    await t.page.waitForSelector("#source-badge[data-source=fallback]");
    assert.ok(t.api.state.calls >= 1); // la requête part, mais la réponse est refusée
    assert.match(await t.page.locator("#error-banner").textContent(), /injoignable/);
  } finally { await t.teardown(); }
});

test("?mock=1 n'appelle pas l'API", { skip, timeout: 30000 }, async () => {
  const t = await setup();
  try {
    await t.page.goto(t.webOrigin + "/?mock=1");
    await t.page.waitForSelector("#results-body tr");
    assert.equal(await badge(t.page), "Données simulées");
    assert.equal(t.api.state.calls, 0);
  } finally { await t.teardown(); }
});

test("fallbackToMock=false : aucune donnée simulée si l'API est injoignable", { skip, timeout: 30000 }, async () => {
  const t = await setup({ apiMode: "down", fallbackToMock: false });
  try {
    await t.page.goto(t.webOrigin + "/");
    await t.page.waitForSelector("#error-banner:not([hidden])");
    assert.match(await t.page.locator("#error-banner").textContent(), /HTTP 503/);
    assert.equal(await t.page.locator("#source-badge").getAttribute("data-source"), "pending");
    assert.equal(await rowCount(t.page), 0);
    t.api.state.mode = "ok";
    await t.page.waitForSelector("#source-badge[data-source=local]", { timeout: (REFRESH_S + 3) * 1000 });
    assert.equal(await rowCount(t.page), 3);
  } finally { await t.teardown(); }
});
