#!/usr/bin/env node
// Banc d'essai local du tableau de bord, sans Azure ni dépendance npm.
//
// Lance deux serveurs sur deux origines différentes, comme en production
// (site statique $web d'un côté, Function App de l'autre), pour tester le CORS :
//   - site statique  : http://127.0.0.1:8090  (dossier web/)
//   - faux /api/recent : http://127.0.0.1:7071/api/recent
// Le faux /api/recent reproduit functions/src/service.py::recent : même enveloppe
// { count, limit, results }, limite 20, en-tête Access-Control-Allow-Origin posé
// uniquement pour l'origine exacte du site (équivalent de DASHBOARD_ORIGIN).
//
// Le badge affiche alors « API locale (test, pas Azure) » : les captures de ce banc
// ne sont PAS des preuves Azure (E06 se valide sur la vraie Function App).
//
// Usage :
//   node scripts/dashboard-local.cjs
//   puis ouvrir http://127.0.0.1:8090/?api=http://127.0.0.1:7071
//
// Pilotage pendant l'essai (depuis un autre terminal) :
//   curl -X POST http://127.0.0.1:7071/_mock/add            # nouveau fichier traité
//   curl -X POST "http://127.0.0.1:7071/_mock/mode?value=down"     # HTTP 503
//   curl -X POST "http://127.0.0.1:7071/_mock/mode?value=invalid"  # payload hors contrat
//   curl -X POST "http://127.0.0.1:7071/_mock/mode?value=ok"       # retour à la normale
//
// Variables : WEB_PORT (8090), API_PORT (7071), AUTO_ADD_SECONDS (20, 0 = désactivé).
"use strict";

const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const LIMIT = 20;
const TYPES = {
  ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
};

function makeResult(index, now = Date.now()) {
  const rows = 40 + ((index * 37) % 80);
  const atRisk = Math.round(rows * (0.15 + ((index * 11) % 25) / 100));
  return {
    id: `local-${index}`,
    fileName: `local_batch_${String(index).padStart(3, "0")}.csv`,
    timestamp: new Date(now).toISOString(),
    rows,
    atRisk,
    avgChurnProbability: Math.round(Math.min(0.95, atRisk / rows + 0.03) * 1000) / 1000,
    modelVersion: "1.1.0",
    durationMs: 500 + ((index * 173) % 1500),
    status: "ok",
  };
}

function createMockApi({ allowedOrigin, initial = 3, autoAddMs = 0 } = {}) {
  const state = { results: [], mode: "ok", calls: 0, next: 1 };
  const add = () => {
    state.results.unshift(makeResult(state.next++));
    state.results = state.results.slice(0, LIMIT);
  };
  for (let i = 0; i < initial; i += 1) add();

  const server = http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    if (req.method === "POST" && url.pathname === "/_mock/add") {
      add();
      res.writeHead(204).end();
      return;
    }
    if (req.method === "POST" && url.pathname === "/_mock/mode") {
      state.mode = url.searchParams.get("value") || "ok";
      res.writeHead(204).end();
      return;
    }
    if (req.method === "GET" && url.pathname === "/api/recent") {
      state.calls += 1;
      const headers = { "Content-Type": "application/json; charset=utf-8" };
      const origin = (req.headers.origin || "").replace(/\/+$/, "");
      if (allowedOrigin && origin === allowedOrigin) {
        headers["Access-Control-Allow-Origin"] = origin;
        headers.Vary = "Origin";
      }
      if (state.mode === "down") {
        res.writeHead(503, headers).end(JSON.stringify({ error: "simulated outage" }));
        return;
      }
      const body = state.mode === "invalid"
        ? { count: 1, limit: LIMIT, results: [{ id: "x", status: "failed" }] }
        : { count: state.results.length, limit: LIMIT, results: state.results };
      res.writeHead(200, headers).end(JSON.stringify(body));
      return;
    }
    res.writeHead(404).end();
  });
  const timer = autoAddMs > 0 ? setInterval(add, autoAddMs) : null;
  if (timer) timer.unref();
  server.on("close", () => timer && clearInterval(timer));
  return { server, state, add };
}

function createStaticServer({ root, overrides = {} }) {
  const base = path.resolve(root);
  return http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    const rel = url.pathname === "/" ? "/index.html" : decodeURIComponent(url.pathname);
    if (Object.prototype.hasOwnProperty.call(overrides, rel)) {
      res.writeHead(200, { "Content-Type": TYPES[path.extname(rel)] || "text/plain" });
      res.end(overrides[rel]);
      return;
    }
    const file = path.resolve(base, "." + rel);
    if (!file.startsWith(base + path.sep)) {
      res.writeHead(403).end();
      return;
    }
    fs.readFile(file, (error, data) => {
      if (error) {
        res.writeHead(404).end();
        return;
      }
      res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream" });
      res.end(data);
    });
  });
}

module.exports = { createMockApi, createStaticServer, makeResult, LIMIT };

if (require.main === module) {
  const webPort = Number(process.env.WEB_PORT || 8090);
  const apiPort = Number(process.env.API_PORT || 7071);
  const autoAdd = Number(process.env.AUTO_ADD_SECONDS ?? 20);
  const webOrigin = `http://127.0.0.1:${webPort}`;
  const apiBase = `http://127.0.0.1:${apiPort}`;
  createStaticServer({ root: path.join(__dirname, "..", "web") }).listen(webPort, "127.0.0.1");
  createMockApi({ allowedOrigin: webOrigin, autoAddMs: autoAdd * 1000 }).server.listen(apiPort, "127.0.0.1");
  console.log(`Site statique : ${webOrigin}/?api=${apiBase}`);
  console.log(`Faux /api/recent : ${apiBase}/api/recent (CORS autorisé pour ${webOrigin})`);
  console.log("API FACTICE : données inventées, badge « API locale (test, pas Azure) », pas une preuve Azure.");
  console.log(autoAdd > 0 ? `Un nouveau fichier fictif toutes les ${autoAdd} s.` : "Ajout automatique désactivé.");
}
