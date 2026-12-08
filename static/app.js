"use strict";

// Icons: lucide via Iconify (ISC). Sources in ui-asset-sources.json.
const ICON_NAMES = [
  "nav-all", "nav-running", "nav-settings", "cat-text", "cat-image", "cat-video", "cat-voice", "cat-music", "cat-3d", "cat-other",
  "search", "refresh", "more", "preset-menu", "menu-check",
];

const STR = {
  ja: {
    all: "すべて", running: "実行中", settings: "設定",
    colName: "名前", colCat: "カテゴリ", colKind: "種類", colAddr: "アドレス", colGpu: "GPU",
    kindServer: "Web", kindApp: "アプリ", kindTerminal: "CLI",
    stIdle: "停止", stStarting: "起動中", stRunning: "実行中", stStopping: "停止中", stError: "エラー",
    start: "起動", stop: "停止", open: "開く", terminal: "ターミナル", log: "ログ", folder: "フォルダー", more: "その他",
    refresh: "再読み込み", search: "検索", close: "閉じる", noLog: "ログなし",
    noMatch: "「{q}」に一致するツールなし", noRunning: "実行中のツールなし", noTools: "登録されたツールなし",
    offline: "ランチャーに接続できません: {e}",
    sessionRequired: "ランチャーを起動したときに開くタブか、ターミナルに表示された今回の URL を使ってください。",
    vramTitle: "GPU メモリが足りない可能性があります",
    vramText: "{name} は約 {need} GB を使います。空きは {free} GB です。",
    vramAbout: "（約 {gb} GB）",
    cancel: "キャンセル", startAnyway: "そのまま起動", stopAndStart: "停止して起動",
    grpDisplay: "表示", language: "言語", theme: "カラーテーマ",
    langSystem: "システムに合わせる（{l}）", themeSystem: "システムに合わせる", themeLight: "ライト", themeDark: "ダーク",
    grpUpdate: "アップデート", version: "バージョン", repo: "更新元（GitHub）", autoCheck: "起動時に確認",
    updateState: "状態", check: "確認", update: "更新", download: "ダウンロード",
    checking: "確認中", updating: "更新中",
    upToDate: "最新の版です（{v}）", newVersion: "新しい版があります: {v}",
    updated: "{v} に更新済み（再起動後に反映）",
    notChecked: "未確認",
    add: "追加", edit: "編集", save: "保存", browse: "参照",
    expand: "編集…", cmdTitle: "コマンドを編集", apply: "OK",
    addTitle: "ツールを追加", editTitle: "ツールを編集",
    fName: "名前", fCategory: "カテゴリ", fKind: "種類", fCommand: "コマンド", fCwd: "作業フォルダー",
    fUrl: "URL", fPort: "ポート", fDesc: "説明", fVram: "GPU メモリ（GB）",
    required: "{f}を入力してください",
    remove: "一覧から削除", removeTitle: "{name} を一覧から削除しますか？",
    removeText: "ツールのファイルは削除されません。", removeOk: "削除",
    gpuUsed: "使用量", gpuEstimate: "目安",
    grpStartup: "起動", startAtSignIn: "サインイン時に起動",
    startOptions: "起動の設定", models: "モデル", modelNone: "指定しない", noModels: "GGUF ファイルなし",
    modelSize: "{name}（{gb} GB）", fModelsDir: "モデルフォルダー", fModelArg: "モデルの引数",
    dupName: "同じ名前があります: {name}",
    presets: "プリセット", presetDefault: "標準", addPreset: "プリセットを追加", startWith: "起動（{p}）",
  },
  en: {
    all: "All", running: "Running", settings: "Settings",
    colName: "Name", colCat: "Category", colKind: "Type", colAddr: "Address", colGpu: "GPU",
    kindServer: "Web", kindApp: "App", kindTerminal: "CLI",
    stIdle: "Stopped", stStarting: "Starting", stRunning: "Running", stStopping: "Stopping", stError: "Error",
    start: "Start", stop: "Stop", open: "Open", terminal: "Terminal", log: "Log", folder: "Folder", more: "More",
    refresh: "Refresh", search: "Search", close: "Close", noLog: "No log",
    noMatch: "No tools match “{q}”", noRunning: "No tools running", noTools: "No tools registered",
    offline: "Cannot reach the launcher: {e}",
    sessionRequired: "Use the tab opened when you started the launcher, or the URL printed in the terminal for this run.",
    vramTitle: "GPU memory may run out",
    vramText: "{name} uses about {need} GB. {free} GB is free.",
    vramAbout: " (about {gb} GB)",
    cancel: "Cancel", startAnyway: "Start anyway", stopAndStart: "Stop and start",
    grpDisplay: "Display", language: "Language", theme: "Color theme",
    langSystem: "Use system setting ({l})", themeSystem: "Use system setting", themeLight: "Light", themeDark: "Dark",
    grpUpdate: "Updates", version: "Version", repo: "Source (GitHub)", autoCheck: "Check on startup",
    updateState: "Status", check: "Check", update: "Update", download: "Download",
    checking: "Checking", updating: "Updating",
    upToDate: "Up to date ({v})", newVersion: "New version available: {v}",
    updated: "Updated to {v} (applies after restart)",
    notChecked: "Not checked",
    add: "Add", edit: "Edit", save: "Save", browse: "Browse",
    expand: "Edit…", cmdTitle: "Edit command", apply: "OK",
    addTitle: "Add tool", editTitle: "Edit tool",
    fName: "Name", fCategory: "Category", fKind: "Type", fCommand: "Command", fCwd: "Working folder",
    fUrl: "URL", fPort: "Port", fDesc: "Description", fVram: "GPU memory (GB)",
    required: "Enter {f}",
    remove: "Remove from list", removeTitle: "Remove {name} from the list?",
    removeText: "The tool's files are not deleted.", removeOk: "Remove",
    gpuUsed: "In use", gpuEstimate: "Estimate",
    grpStartup: "Startup", startAtSignIn: "Start at sign-in",
    startOptions: "Start options", models: "Model", modelNone: "Not specified", noModels: "No GGUF files",
    modelSize: "{name} ({gb} GB)", fModelsDir: "Model folder", fModelArg: "Model argument",
    dupName: "Duplicate name: {name}",
    presets: "Presets", presetDefault: "Default", addPreset: "Add preset", startWith: "Start ({p})",
  },
};
const LANG_NAMES = { ja: "日本語", en: "English" };

const icons = {};
const $ = (id) => document.getElementById(id);

let data = { categories: [], apps: [] };
let gpu = null;
let settings = { language: "system", theme: "system", update_repo: "", update_auto_check: true };
let version = "";
let startup = { supported: false, enabled: false };
let systemLang = "en";
let update = null;        // last check result
let updateBusy = "";      // "", "checking", "updating"
let current = localGet("view") || "all";
let query = "";
let pendingStart = null;
let lastSig = "";

function localGet(k) { try { return localStorage.getItem(k); } catch { return null; } }
function localSet(k, v) { try { localStorage.setItem(k, v); } catch {} }

const SESSION_FRAGMENT = /^#session=([A-Za-z0-9_-]{43})$/;
function readSessionToken() {
  const fragment = SESSION_FRAGMENT.exec(location.hash);
  if (fragment) {
    // Keep reloads working in this tab and remove the credential from its URL.
    try { sessionStorage.setItem("launcher-session", fragment[1]); } catch {}
    history.replaceState(null, "", location.pathname + location.search);
    return fragment[1];
  }
  try { return sessionStorage.getItem("launcher-session") || ""; } catch { return ""; }
}
const sessionToken = readSessionToken();
window.addEventListener("hashchange", () => {
  // Pasting a fresh launch URL into this tab can be a same-document navigation.
  if (SESSION_FRAGMENT.test(location.hash)) location.reload();
});

function lang() {
  if (settings.language === "ja" || settings.language === "en") return settings.language;
  return (navigator.language || "").toLowerCase().startsWith("ja") ? "ja" : "en";
}
function s(key, vars = {}) {
  const table = STR[lang()] || STR.en;
  return (table[key] ?? STR.en[key] ?? key).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
}

async function api(path, method = "GET", body) {
  const headers = { "X-AI-Launcher-Session": sessionToken };
  if (method === "POST") headers["X-AI-Launcher"] = "1";
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(path, { method, headers, redirect: "error", body: body ? JSON.stringify(body) : undefined });
  if (res.status === 403) throw new Error(s("sessionRequired"));
  const json = await res.json().catch(() => ({}));
  if (!res.ok || json.ok === false) throw new Error(json.error || `HTTP ${res.status}`);
  return json;
}

function el(tag, attrs = {}, ...children) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "value") n.value = v;
    else if (k === "checked") n.checked = !!v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c != null) n.append(c);
  return n;
}

function icon(name) {
  const span = document.createElement("span");
  span.innerHTML = icons[name] || icons["cat-other"] || "";
  return span.firstElementChild || span;
}

const isActive = (a) => a.status && (a.status.state === "running" || a.status.state === "starting");
const catName = (id) => (data.categories.find((c) => c.id === id) || { name: id }).name;
const catIcon = (c) => icons[`cat-${c.icon || c.id}`] ? `cat-${c.icon || c.id}` : "cat-other";
const kindLabel = (k) => ({ server: s("kindServer"), app: s("kindApp"), terminal: s("kindTerminal") }[k] || "");
const stateLabel = (st) => ({ idle: s("stIdle"), starting: s("stStarting"), running: s("stRunning"), stopping: s("stStopping"), error: s("stError") }[st]);

// ---------- theme / language ----------

const darkQuery = matchMedia("(prefers-color-scheme: dark)");
function applyTheme() {
  const dark = settings.theme === "dark" || (settings.theme === "system" && darkQuery.matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  localSet("theme", settings.theme);
}
darkQuery.addEventListener("change", applyTheme);

function applyStaticText() {
  document.documentElement.lang = lang();
  localSet("lang", lang());
  $("refresh").title = s("refresh"); $("refresh").setAttribute("aria-label", s("refresh"));
  $("search").placeholder = s("search"); $("search").setAttribute("aria-label", s("search"));
  $("log-close").textContent = s("close");
  $("vram-title").textContent = s("vramTitle");
  $("vram-cancel").textContent = s("cancel");
  $("vram-anyway").textContent = s("startAnyway");
  $("vram-stop").textContent = s("stopAndStart");
  $("add").textContent = s("add");
  $("edit-cancel").textContent = s("cancel");
  $("edit-save").textContent = s("save");
  $("remove-cancel").textContent = s("cancel");
  $("remove-ok").textContent = s("removeOk");
  $("cmd-title").textContent = s("cmdTitle");
  $("cmd-text").setAttribute("aria-label", s("fCommand"));
  $("cmd-cancel").textContent = s("cancel");
  $("cmd-ok").textContent = s("apply");
}

// ---------- sidebar ----------

function navItem(id, ic, name, trailing) {
  return el("button", {
    class: "nav-item", "aria-current": String(current === id), title: name,
    onclick: () => { current = id; localSet("view", id); closeMenu(); render(); },
  }, icon(ic), el("span", { class: "label" }, name), trailing);
}

function renderNav() {
  const counts = {};
  for (const a of data.apps) counts[a.category] = (counts[a.category] || 0) + 1;
  const cats = data.categories.filter((c) => counts[c.id]);
  if (!["all", "running", "settings"].includes(current) && !counts[current]) current = "all";
  const count = (n) => el("span", { class: "count" }, String(n));
  $("nav").replaceChildren(
    navItem("all", "nav-all", s("all"), count(data.apps.length)),
    navItem("running", "nav-running", s("running"), count(data.apps.filter(isActive).length)),
    el("div", { class: "nav-sep", role: "separator" }),
    ...cats.map((c) => navItem(c.id, catIcon(c), c.name, count(counts[c.id]))));
  $("nav-bottom").replaceChildren(
    navItem("settings", "nav-settings", s("settings"), update && update.available ? el("span", { class: "badge" }) : null));
}

// ---------- table ----------

function viewName() {
  if (current === "all") return s("all");
  if (current === "running") return s("running");
  if (current === "settings") return s("settings");
  return catName(current);
}

function visibleApps() {
  let apps = data.apps;
  if (current === "running") apps = apps.filter(isActive);
  else if (current !== "all") apps = apps.filter((a) => a.category === current);
  const q = query.trim().toLowerCase();
  if (q) {
    apps = apps.filter((a) => [a.name, a.description, catName(a.category), a.id]
      .some((x) => x && String(x).toLowerCase().includes(q)));
  }
  if (current === "all" || current === "running") {
    const order = data.categories.map((c) => c.id);
    apps = [...apps].sort((x, y) => order.indexOf(x.category) - order.indexOf(y.category));
  }
  return apps;
}

function addressCell(app, st) {
  const cell = el("div", { class: "cell addr mono col-addr" });
  if (app.kind === "terminal") return cell;
  if (st.state === "starting") cell.append(el("span", { class: "starting" }, s("stStarting")));
  else if (st.state === "stopping") cell.append(el("span", { class: "stopping" }, s("stStopping")));
  else if (st.state === "running" && app.url) {
    cell.append(el("a", { href: app.url, target: "_blank", rel: "noopener", title: app.url },
      app.url.replace(/^https?:\/\//, "").replace(/\/$/, "")));
  } else if (app.port) cell.append(`:${app.port}`);
  return cell;
}

function gpuCell(app, st) {
  if (st.vram_used_gb) {
    return el("div", { class: "cell num col-gpu mono used", title: s("gpuUsed") }, `${st.vram_used_gb.toFixed(1)} GB`);
  }
  return el("div", { class: "cell num col-gpu mono", title: app.vram_gb ? s("gpuEstimate") : null }, app.vram_gb ? `${app.vram_gb} GB` : "");
}

const vramOf = (a) => (a.status && a.status.vram_used_gb) || a.vram_gb;

function actionCells(app, st) {
  const slot = () => el("span");
  const tracked = st.pid && !st.external;
  let main = slot();
  let second = slot();
  const sel = app.selection || { preset: "", model: "" };
  const choice = choiceLabel(sel);
  if (app.kind === "terminal") {
    main = el("button", {
      class: "rbtn main", title: choice ? s("startWith", { p: choice }) : null, onclick: () => start(app, sel),
    }, s("terminal"));
  } else if (st.state === "stopping") {
    if (app.url) main = el("button", { class: "rbtn open", disabled: true }, s("open"));
    second = el("button", { class: "rbtn stop", disabled: true }, s("stop"));
  } else if (st.state === "running" || st.state === "starting") {
    if (app.url) main = el("button", { class: "rbtn open", disabled: st.state !== "running", onclick: () => act(app, "open") }, s("open"));
    if (tracked) second = el("button", { class: "rbtn stop", onclick: () => stopApp(app) }, s("stop"));
  } else {
    main = el("button", {
      class: "rbtn main", disabled: !!app.invalid,
      title: choice ? s("startWith", { p: choice }) : null,
      onclick: () => start(app, sel),
    }, s("start"));
  }
  const hasPresets = app.presets && app.presets.length;
  if ((hasPresets || app.models_dir) && !app.invalid && (app.kind === "terminal" || !["running", "starting", "stopping"].includes(st.state))) {
    second = el("button", {
      class: "rbtn main split", title: s("startOptions"), "aria-label": s("startOptions"), "aria-haspopup": "menu", "aria-expanded": "false",
      onclick: (e) => openChoiceMenu(e.currentTarget, app, sel),
    }, icon("preset-menu"));
  }
  const more = el("button", {
    class: "icon-btn", title: s("more"), "aria-label": s("more"), "aria-haspopup": "menu", "aria-expanded": "false",
    onclick: (e) => openMenu(e.currentTarget, app),
  }, icon("more"));
  return el("div", { class: "actions" }, main, second, more);
}

const choiceLabel = (sel) => [sel.preset, sel.model_name].filter(Boolean).join(" · ");

async function openChoiceMenu(btn, app, sel) {
  let models = [];
  if (app.models_dir) {
    try { models = (await api(`/api/apps/${encodeURIComponent(app.id)}/models`)).models || []; } catch {}
  }
  const choose = (patch) => async () => {
    try { await api(`/api/apps/${encodeURIComponent(app.id)}/select`, "POST", { preset: sel.preset, model: sel.model, ...patch }); }
    catch (e) { alert(e.message); }
    refresh(true);
  };
  const items = [];
  if (app.presets && app.presets.length) {
    items.push({ heading: s("presets") },
      [app.default_name || s("presetDefault"), choose({ preset: "" }), !sel.preset],
      ...app.presets.map((p) => [p.name, choose({ preset: p.name }), sel.preset === p.name]));
  }
  if (app.models_dir) {
    if (items.length) items.push(null);
    items.push({ heading: s("models") }, [s("modelNone"), choose({ model: "" }), !sel.model]);
    if (models.length) {
      items.push(...models.map((m) => [s("modelSize", { name: m.name, gb: m.size_gb }), choose({ model: m.path }), sel.model === m.path]));
    } else {
      items.push({ heading: s("noModels"), muted: true });
    }
  }
  showMenu(btn, items);
}

// Stop requests in flight: id -> deadline (ms). Shown as "stopping" until the server reports the tool down.
const stopping = new Map();
const STOP_TIMEOUT_MS = 20000;

function viewStatus(app) {
  const st = app.status || { state: "idle" };
  const until = stopping.get(app.id);
  if (until === undefined) return st;
  if (st.state === "idle" || st.state === "error" || Date.now() > until) {
    stopping.delete(app.id);
    return st;
  }
  return { ...st, state: "stopping" };
}

async function stopApp(app) {
  stopping.set(app.id, Date.now() + STOP_TIMEOUT_MS);
  setTimeout(render, STOP_TIMEOUT_MS + 100);
  render();
  try {
    await api(`/api/apps/${encodeURIComponent(app.id)}/stop`, "POST");
  } catch (e) {
    stopping.delete(app.id);
    alert(e.message);
  }
  await refresh(true);
  setTimeout(refreshGpu, 1500);
}

function row(app, withCat) {
  const st = viewStatus(app);
  const errText = app.invalid ? app.invalid.join(" / ") : st.error;
  const base = app.description || app.cwd || "";
  const running = st.pid && !st.external && app.kind !== "terminal" && st.state !== "idle";
  const shown = choiceLabel(running ? (app.started || {}) : (app.selection || {}));
  const sub = shown ? (base ? `${shown} · ${base}` : shown) : base;
  return el("div", { class: st.state === "stopping" ? "row is-stopping" : "row" },
    el("span", { class: `dot ${st.state}`, title: stateLabel(st.state) }),
    el("div", { class: "info" },
      el("div", { class: "name", title: app.name }, app.name),
      errText ? el("div", { class: "err" }, errText) : el("div", { class: "sub", title: sub }, sub)),
    withCat ? el("div", { class: "cell col-cat" }, catName(app.category)) : null,
    el("div", { class: "cell col-kind" }, kindLabel(app.kind)),
    addressCell(app, st),
    gpuCell(app, st),
    actionCells(app, st));
}

function renderTable() {
  const withCat = current === "all" || current === "running";
  $("table").classList.toggle("with-cat", withCat);
  $("thead").replaceChildren(...[
    el("span"),
    el("span", {}, s("colName")),
    withCat ? el("span", { class: "col-cat" }, s("colCat")) : null,
    el("span", { class: "col-kind" }, s("colKind")),
    el("span", { class: "col-addr" }, s("colAddr")),
    el("span", { class: "num col-gpu" }, s("colGpu")),
    el("span")].filter(Boolean));
  const apps = visibleApps();
  let body;
  if (apps.length) body = apps.map((a) => row(a, withCat));
  else if (query.trim()) body = [el("p", { class: "empty" }, s("noMatch", { q: query.trim() }))];
  else if (current === "running") body = [el("p", { class: "empty" }, s("noRunning"))];
  else body = [el("p", { class: "empty" }, s("noTools"))];
  $("tbody").replaceChildren(...body);
}

// ---------- settings page ----------

function settingRow(label, control, forId) {
  return el("div", { class: "setting" },
    el(forId ? "label" : "span", { class: "label", for: forId }, label),
    control);
}

async function saveSetting(patch) {
  const prev = { ...settings };
  Object.assign(settings, patch);
  try {
    const res = await api("/api/settings", "POST", patch);
    settings = res.settings;
  } catch (e) {
    settings = prev;
    alert(e.message);
  }
  applyTheme();
  applyStaticText();
  lastSig = "";
  await refresh();
  render();
}

function updateStatus() {
  if (updateBusy) return el("span", { class: "status" }, s(updateBusy));
  if (!update) return el("span", { class: "status" }, s("notChecked"));
  if (update.updated) return el("span", { class: "status new" }, s("updated", { v: update.version }));
  if (update.error) return el("span", { class: "status err" }, update.error);
  if (update.available) return el("span", { class: "status new" }, s("newVersion", { v: update.latest }));
  return el("span", { class: "status" }, s("upToDate", { v: update.current }));
}

function renderSettings() {
  const langSel = el("select", { class: "field", id: "set-lang", onchange: (e) => saveSetting({ language: e.target.value }) },
    el("option", { value: "system" }, s("langSystem", { l: LANG_NAMES[(navigator.language || "").toLowerCase().startsWith("ja") ? "ja" : "en"] })),
    el("option", { value: "ja" }, LANG_NAMES.ja),
    el("option", { value: "en" }, LANG_NAMES.en));
  langSel.value = settings.language;
  const themeSel = el("select", { class: "field", id: "set-theme", onchange: (e) => saveSetting({ theme: e.target.value }) },
    el("option", { value: "system" }, s("themeSystem")),
    el("option", { value: "light" }, s("themeLight")),
    el("option", { value: "dark" }, s("themeDark")));
  themeSel.value = settings.theme;

  const repo = el("input", {
    class: "field mono", id: "set-repo", value: settings.update_repo, placeholder: "owner/repo", spellcheck: "false", autocomplete: "off",
    onchange: async (e) => {
      const v = e.target.value.trim();
      if (v && !/^[A-Za-z0-9-]{1,39}\/[A-Za-z0-9._-]{1,100}$/.test(v)) { e.target.classList.add("invalid"); return; }
      e.target.classList.remove("invalid");
      update = null;
      await saveSetting({ update_repo: v });
    },
  });
  const auto = el("label", { class: "switch" },
    el("input", { type: "checkbox", id: "set-auto", checked: settings.update_auto_check, onchange: (e) => saveSetting({ update_auto_check: e.target.checked }) }),
    el("span"));

  const buttons = el("div", { class: "controls" },
    updateStatus(),
    el("button", { class: "btn", disabled: !!updateBusy || !settings.update_repo, onclick: () => checkUpdate(true) }, s("check")),
    update && update.available && !update.updated
      ? el("button", { class: "btn primary", disabled: !!updateBusy, onclick: applyUpdate }, s(update.method === "exe" ? "download" : "update")) : null);

  const startupSwitch = startup.supported ? el("label", { class: "switch" },
    el("input", {
      type: "checkbox", id: "set-startup", checked: startup.enabled,
      onchange: async (e) => {
        try { startup.enabled = (await api("/api/startup", "POST", { enabled: e.target.checked })).enabled; }
        catch (err) { alert(err.message); }
        render();
      },
    }),
    el("span")) : null;

  const keepFocus = document.activeElement && document.activeElement.id;
  $("settings").replaceChildren(
    el("div", { class: "group" },
      el("h3", {}, s("grpDisplay")),
      settingRow(s("language"), langSel, "set-lang"),
      settingRow(s("theme"), themeSel, "set-theme")),
    ...(startupSwitch ? [el("div", { class: "group" },
      el("h3", {}, s("grpStartup")),
      settingRow(s("startAtSignIn"), startupSwitch, "set-startup"))] : []),
    el("div", { class: "group" },
      el("h3", {}, s("grpUpdate")),
      settingRow(s("version"), el("span", { class: "value mono" }, version)),
      settingRow(s("repo"), repo, "set-repo"),
      settingRow(s("autoCheck"), auto, "set-auto"),
      settingRow(s("updateState"), buttons)));
  if (keepFocus && $(keepFocus)) $(keepFocus).focus();
}

async function checkUpdate(force = false) {
  if (!settings.update_repo) return;
  updateBusy = "checking"; render();
  try { update = await api(`/api/update${force ? "?force=1" : ""}`); }
  catch (e) { update = { error: e.message }; }
  updateBusy = ""; render();
}

async function applyUpdate() {
  if (!update?.commit) return;
  const { repo, tag, commit } = update;
  updateBusy = "updating"; render();
  try {
    const res = await api("/api/update", "POST", { repo, tag, commit });
    if (!res.opened) update = res;  // exe build: the release page opened in the browser; keep the status
  } catch (e) { update = { error: e.message }; }
  updateBusy = ""; render();
}

// ---------- render ----------

function render() {
  renderNav();
  $("view-title").textContent = viewName();
  const onSettings = current === "settings";
  $("table").hidden = onSettings;
  $("settings").hidden = !onSettings;
  $("search-box").hidden = onSettings;
  $("refresh").hidden = onSettings;
  $("add").hidden = onSettings;
  if (onSettings) renderSettings(); else renderTable();
}

// ---------- menu ----------

function closeMenu() {
  const m = $("menu");
  if (m.hidden) return;
  m.hidden = true;
  document.querySelectorAll('[aria-expanded="true"]').forEach((b) => b.setAttribute("aria-expanded", "false"));
}

function openMenu(btn, app) {
  const m = $("menu");
  if (!m.hidden && btn.getAttribute("aria-expanded") === "true") { closeMenu(); return; }
  closeMenu();
  const items = [];
  if (app.kind === "server") items.push([s("log"), () => showLog(app)]);
  if (app.cwd && !app.invalid) items.push([s("folder"), () => act(app, "folder")]);
  if (items.length) items.push(null);
  items.push([s("edit"), () => openEdit(app)]);
  items.push([s("remove"), () => openRemove(app)]);
  showMenu(btn, items, true);
}

// items: [label, fn, checked?] or null for a divider
function showMenu(btn, items, opened = false) {
  const m = $("menu");
  if (!opened) {
    if (!m.hidden && btn.getAttribute("aria-expanded") === "true") { closeMenu(); return; }
    closeMenu();
  }
  const checkable = items.some((it) => Array.isArray(it) && it.length > 2);
  m.classList.toggle("checkable", checkable);
  m.replaceChildren(...items.map((it) => it && it.heading ? el("div", { class: it.muted ? "menu-head muted" : "menu-head" }, it.heading)
    : it ? el("button", {
    role: checkable ? "menuitemradio" : "menuitem", "aria-checked": checkable ? String(!!it[2]) : null,
    onclick: () => { closeMenu(); it[1](); },
  }, checkable ? el("span", { class: "check" }, it[2] ? icon("menu-check") : null) : null, it[0])
    : el("div", { class: "menu-sep", role: "separator" })));
  m.hidden = false;
  btn.setAttribute("aria-expanded", "true");
  const r = btn.getBoundingClientRect();
  const w = m.offsetWidth, h = m.offsetHeight;
  m.style.left = `${Math.max(8, r.right - w)}px`;
  m.style.top = `${r.bottom + 4 + h > innerHeight ? r.top - h - 4 : r.bottom + 4}px`;
  m.querySelector("button")?.focus();
}

document.addEventListener("click", (e) => {
  if (!$("menu").hidden && !e.target.closest("#menu") && !e.target.closest('[aria-haspopup="menu"]')) closeMenu();
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeMenu(); });
$("tbody").addEventListener("scroll", closeMenu);
addEventListener("resize", closeMenu);

// ---------- data ----------

function renderGpu() {
  if (!gpu) { $("gpu").hidden = true; return; }
  $("gpu").hidden = false;
  const ratio = gpu.used_gb / gpu.total_gb;
  $("gpu-name").textContent = gpu.name.replace(/^NVIDIA\s+(GeForce\s+)?/, "");
  $("gpu-fill").style.width = `${Math.min(100, ratio * 100)}%`;
  $("gpu-fill").classList.toggle("high", ratio > 0.85);
  $("gpu-label").textContent = `${gpu.used_gb.toFixed(1)} / ${gpu.total_gb.toFixed(1)} GB`;
}

async function refresh(force = false) {
  try {
    const next = await api("/api/apps");
    const sig = JSON.stringify(next);
    if (!force && sig === lastSig) return;
    lastSig = sig;
    data = next;
    if (current !== "settings") render(); else renderNav();
  } catch (e) {
    if (current !== "settings") $("tbody").replaceChildren(el("p", { class: "empty err" }, s("offline", { e: e.message })));
  }
}

async function refreshGpu() {
  try { gpu = await api("/api/gpu"); } catch { gpu = null; }
  renderGpu();
}

async function act(app, action, body) {
  try { await api(`/api/apps/${encodeURIComponent(app.id)}/${action}`, "POST", body); }
  catch (e) { alert(e.message); }
  refresh();
  if (action === "stop") setTimeout(refreshGpu, 1500);
}

function start(app, sel = {}) {
  const choice = { preset: sel.preset || "", model: sel.model || "" };
  if (gpu && app.vram_gb) {
    const free = gpu.total_gb - gpu.used_gb;
    if (app.vram_gb > free) {
      const others = data.apps.filter((a) => a.id !== app.id && a.status && a.status.pid && isActive(a));
      pendingStart = { app, others, choice };
      $("vram-text").textContent = s("vramText", { name: app.name, need: app.vram_gb, free: free.toFixed(1) });
      $("vram-running").replaceChildren(...others.map((a) => el("li", {}, a.name + (vramOf(a) ? s("vramAbout", { gb: vramOf(a) }) : ""))));
      $("vram-stop").hidden = !others.length;
      $("vram-dialog").showModal();
      return;
    }
  }
  act(app, "start", choice);
}

$("vram-cancel").onclick = () => { pendingStart = null; $("vram-dialog").close(); };
$("vram-anyway").onclick = () => {
  $("vram-dialog").close();
  if (pendingStart) act(pendingStart.app, "start", pendingStart.choice);
  pendingStart = null;
};
$("vram-stop").onclick = async () => {
  $("vram-dialog").close();
  if (!pendingStart) return;
  const { app, others, choice } = pendingStart;
  pendingStart = null;
  for (const o of others) stopping.set(o.id, Date.now() + STOP_TIMEOUT_MS);
  render();
  for (const o of others) { try { await api(`/api/apps/${encodeURIComponent(o.id)}/stop`, "POST"); } catch {} }
  setTimeout(() => act(app, "start", choice), 1500);
};

// ---------- add / edit / remove ----------

const joinCmd = (arr) => (arr || []).map((a) => (a === "" || /\s/.test(a) ? `"${a}"` : a)).join(" ");
const splitCmd = (str) => [...str.matchAll(/"([^"]*)"|[^\s"]+/g)].map((m) => m[1] ?? m[0]);
const picker = () => window.pywebview && window.pywebview.api && window.pywebview.api.pick;
// One line per option: a new line starts at each argument that begins with "-".
const formatCmd = (arr) => (arr || []).reduce((lines, a, i) => {
  const part = joinCmd([a]);
  if (i > 0 && a.startsWith("-")) lines.push(part);
  else if (lines.length) lines[lines.length - 1] += " " + part;
  else lines.push(part);
  return lines;
}, []).join("\n");

let cmdTarget = null;  // the input the command dialog writes back to
function openCmdEditor(input) {
  cmdTarget = input;
  $("cmd-text").value = formatCmd(splitCmd(input.value.trim()));
  $("cmd-dialog").showModal();
  $("cmd-text").focus();
}
function applyCmdEditor() {
  if (cmdTarget) {
    cmdTarget.value = joinCmd(splitCmd($("cmd-text").value.trim()));
    cmdTarget.dispatchEvent(new Event("input", { bubbles: true }));
  }
  $("cmd-dialog").close();
}
$("cmd-ok").onclick = applyCmdEditor;
$("cmd-cancel").onclick = () => $("cmd-dialog").close();
$("cmd-text").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); applyCmdEditor(); }
});
$("cmd-dialog").addEventListener("close", () => { if (cmdTarget) cmdTarget.focus(); cmdTarget = null; });

function commandFor(path) {
  const ext = (path.match(/\.[^.\\/]+$/) || [""])[0].toLowerCase();
  if (ext === ".bat" || ext === ".cmd") return { command: ["cmd", "/c", path], kind: "terminal" };
  if (ext === ".ps1") return { command: ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path], kind: "terminal" };
  return { command: [path], kind: ext === ".exe" ? "app" : null };
}

let editing = null;  // { id, kindTouched, portAuto }

async function openEdit(app) {
  let entry = {};
  if (app) {
    try { entry = (await api(`/api/apps/${encodeURIComponent(app.id)}/entry`)).entry; }
    catch (e) { alert(e.message); return; }
  }
  const defaultCat = data.categories.some((c) => c.id === current) ? current : "other";
  editing = { id: app ? app.id : null, kindTouched: !!app, portAuto: false };

  const field = (id, value, attrs = {}) => el("input", { class: "field", id, value: value ?? "", spellcheck: "false", autocomplete: "off", ...attrs });
  const name = field("f-name", entry.name);
  const cat = el("select", { class: "field", id: "f-cat" },
    ...data.categories.map((c) => el("option", { value: c.id }, c.name)));
  cat.value = entry.category || defaultCat;
  const kind = el("select", { class: "field", id: "f-kind", onchange: () => { editing.kindTouched = true; syncKind(); } },
    el("option", { value: "server" }, s("kindServer")),
    el("option", { value: "app" }, s("kindApp")),
    el("option", { value: "terminal" }, s("kindTerminal")));
  kind.value = entry.kind || "app";
  const command = field("f-cmd", joinCmd(entry.command), { class: "field mono" });
  const cwd = field("f-cwd", entry.cwd, { class: "field mono" });
  const url = field("f-url", entry.url, { class: "field mono" });
  const port = field("f-port", entry.port, { class: "field mono", inputmode: "numeric" });
  const desc = field("f-desc", entry.description);
  const vram = field("f-vram", entry.vram_gb, { inputmode: "decimal" });
  const modelsDir = field("f-models", entry.models_dir, { class: "field mono" });
  const modelArg = field("f-model-arg", entry.model_arg || "-m", { class: "field mono" });

  url.addEventListener("input", () => {
    if (port.value && !editing.portAuto) return;
    const m = url.value.match(/^https?:\/\/[^/:]+:(\d+)/);
    port.value = m ? m[1] : "";
    editing.portAuto = true;
  });
  port.addEventListener("input", () => { editing.portAuto = false; });

  const browse = (onPick, mode, startFrom) => picker()
    ? el("button", {
      class: "btn", type: "button",
      onclick: async () => {
        const p = await window.pywebview.api.pick(mode, startFrom());
        if (p) onPick(p);
      },
    }, s("browse"))
    : null;
  const parentOf = (p) => p.replace(/[\\/][^\\/]*$/, "");

  const cmdBrowse = browse((p) => {
    const g = commandFor(p);
    command.value = joinCmd(g.command);
    if (!name.value.trim()) name.value = p.replace(/^.*[\\/]/, "").replace(/\.[^.]+$/, "");
    if (!cwd.value.trim()) cwd.value = parentOf(p);
    if (!editing.kindTouched && g.kind) { kind.value = g.kind; syncKind(); }
  }, "file", () => cwd.value.trim());
  const cwdBrowse = browse((p) => { cwd.value = p; }, "folder", () => cwd.value.trim());
  const modelsBrowse = browse((p) => { modelsDir.value = p; }, "folder", () => modelsDir.value.trim() || cwd.value.trim());

  const frow = (label, forId, ...controls) => el("div", { class: "frow", "data-for": forId },
    el("label", { for: forId }, label),
    controls.filter(Boolean).length > 1 ? el("div", { class: "with-btn" }, ...controls) : controls[0]);

  $("edit-title").textContent = s(app ? "editTitle" : "addTitle");
  $("edit-fields").replaceChildren(
    frow(s("fName"), "f-name", name),
    frow(s("fCategory"), "f-cat", cat),
    frow(s("fKind"), "f-kind", kind),
    frow(s("fCommand"), "f-cmd", presetBox(entry.presets || [], command, cmdBrowse, entry.default_name)),
    frow(s("fCwd"), "f-cwd", cwd, cwdBrowse),
    frow(s("fUrl"), "f-url", url),
    frow(s("fPort"), "f-port", port),
    frow(s("fDesc"), "f-desc", desc),
    frow(s("fModelsDir"), "f-models", modelsDir, modelsBrowse),
    frow(s("fModelArg"), "f-model-arg", modelArg),
    frow(s("fVram"), "f-vram", vram));
  $("edit-error").hidden = true;

  function syncKind() {
    const server = kind.value === "server";
    for (const id of ["f-url", "f-port", "f-models", "f-model-arg"]) $("edit-fields").querySelector(`[data-for="${id}"]`).hidden = !server;
  }
  syncKind();
  $("edit-dialog").showModal();
  name.focus();
}

// The command field is the default row (named 標準 unless renamed); the presets follow it in the same block.
function presetBox(presets, command, browseBtn, defaultName) {
  const editBtn = (input) => el("button", { class: "btn p-edit", type: "button", onclick: () => openCmdEditor(input) }, s("expand"));
  command.classList.add("p-cmd");
  if (browseBtn) browseBtn.classList.add("p-side");
  const defaultRow = el("div", { class: "preset-row is-default" },
    el("input", {
      class: "field p-name", id: "f-default-name", value: defaultName || s("presetDefault"),
      "aria-label": s("fName"), spellcheck: "false", autocomplete: "off",
    }),
    command, editBtn(command), browseBtn);
  const list = el("div", { class: "preset-list", id: "f-presets" });
  const addRow = (p = { name: "", command: [] }) => {
    const cmd = el("input", { class: "field mono p-cmd", value: joinCmd(p.command), "aria-label": s("fCommand"), spellcheck: "false", autocomplete: "off" });
    const rowEl = el("div", { class: "preset-row" },
      el("input", { class: "field p-name", value: p.name, "aria-label": s("fName"), spellcheck: "false", autocomplete: "off" }),
      cmd,
      editBtn(cmd),
      el("button", { class: "btn p-side", type: "button", onclick: () => rowEl.remove() }, s("removeOk")));
    list.append(rowEl);
    return rowEl;
  };
  presets.forEach((p) => addRow(p));
  return el("div", { class: "presets" }, defaultRow, list,
    el("button", {
      class: "btn", type: "button",
      onclick: () => {
        const r = addRow({ name: "", command: splitCmd($("f-cmd").value.trim()) });
        r.querySelector(".p-name").focus();
      },
    }, s("addPreset")));
}

function readPresets() {
  return [...document.querySelectorAll("#f-presets .preset-row")].map((r) => ({
    name: r.querySelector(".p-name").value.trim(),
    command: splitCmd(r.querySelector(".p-cmd").value.trim()),
    el: r,
  }));
}

function formError(msg, focusId) {
  $("edit-error").textContent = msg;
  $("edit-error").hidden = false;
  if (focusId) $(focusId).focus();
}

$("edit-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const v = (id) => $(id).value.trim();
  const kind = v("f-kind");
  const command = splitCmd(v("f-cmd"));
  if (!v("f-name")) return formError(s("required", { f: s("fName") }), "f-name");
  if (kind !== "terminal" && !command.length) return formError(s("required", { f: s("fCommand") }), "f-cmd");
  if (!v("f-cwd")) return formError(s("required", { f: s("fCwd") }), "f-cwd");
  const presets = readPresets();
  for (const p of presets) {
    if (!p.name) { formError(s("required", { f: s("fName") })); p.el.querySelector(".p-name").focus(); return; }
    if (!p.command.length) { formError(s("required", { f: s("fCommand") })); p.el.querySelector(".p-cmd").focus(); return; }
  }
  const defaultName = v("f-default-name");
  if (presets.some((p) => p.name === (defaultName || s("presetDefault")))) {
    return formError(s("dupName", { name: defaultName || s("presetDefault") }), "f-default-name");
  }
  const server = kind === "server";
  const num = (str, parse) => (str === "" ? "" : (Number.isFinite(parse(str)) ? parse(str) : str));
  const body = {
    name: v("f-name"), category: v("f-cat"), kind, command, cwd: v("f-cwd"),
    url: server ? v("f-url") : "", port: server ? num(v("f-port"), (x) => Number(x)) : "",
    description: v("f-desc"), vram_gb: num(v("f-vram"), (x) => Number(x)),
    presets: presets.map(({ name, command }) => ({ name, command })),
    default_name: defaultName === s("presetDefault") ? "" : defaultName,
    models_dir: server ? v("f-models") : "",
    model_arg: server && v("f-models") && v("f-model-arg") !== "-m" ? v("f-model-arg") : "",
  };
  $("edit-save").disabled = true;
  try {
    const res = editing.id
      ? await api(`/api/apps/${encodeURIComponent(editing.id)}/save`, "POST", body)
      : await api("/api/apps", "POST", body);
    $("edit-dialog").close();
    if (!editing.id && current !== "all" && current !== res.entry.category) { current = res.entry.category; localSet("view", current); }
    await refresh(true);
  } catch (err) {
    formError(err.message);
  } finally {
    $("edit-save").disabled = false;
  }
});
$("edit-cancel").onclick = () => $("edit-dialog").close();
$("add").onclick = () => openEdit(null);

let removing = null;
function openRemove(app) {
  removing = app;
  $("remove-title").textContent = s("removeTitle", { name: app.name });
  $("remove-text").textContent = s("removeText");
  $("remove-error").hidden = true;
  $("remove-dialog").showModal();
}
$("remove-cancel").onclick = () => $("remove-dialog").close();
$("remove-ok").onclick = async () => {
  if (!removing) return;
  try {
    await api(`/api/apps/${encodeURIComponent(removing.id)}/remove`, "POST");
    $("remove-dialog").close();
    removing = null;
    await refresh(true);
  } catch (err) {
    $("remove-error").textContent = err.message;
    $("remove-error").hidden = false;
  }
};

let logTimer = null;
async function showLog(app) {
  $("log-title").textContent = app.name;
  const load = async () => {
    const body = $("log-body");
    const atBottom = body.scrollTop + body.clientHeight >= body.scrollHeight - 8;
    try { body.textContent = (await api(`/api/apps/${encodeURIComponent(app.id)}/log`)).log || s("noLog"); }
    catch (e) { body.textContent = e.message; }
    if (atBottom) body.scrollTop = body.scrollHeight;
  };
  await load();
  $("log-body").scrollTop = $("log-body").scrollHeight;
  $("log-dialog").showModal();
  logTimer = setInterval(load, 2000);
}
$("log-close").onclick = () => $("log-dialog").close();
$("log-dialog").addEventListener("close", () => clearInterval(logTimer));

$("search").addEventListener("input", (e) => { query = e.target.value; render(); });
$("refresh").addEventListener("click", (e) => {
  const b = e.currentTarget;
  b.classList.remove("spin"); void b.offsetWidth; b.classList.add("spin");
  refresh(true); refreshGpu();
});

(async () => {
  const loadIcons = Promise.all(ICON_NAMES.map(async (n) => {
    try { icons[n] = await (await fetch(`icons/${n}.svg`)).text(); } catch {}
  }));
  refreshGpu();
  const [, conf, apps] = await Promise.all([
    loadIcons, api("/api/settings").catch(() => null), api("/api/apps").catch(() => null),
  ]);
  if (conf) { settings = conf.settings; version = conf.version; systemLang = conf.system_language; startup = conf.startup || startup; }
  if (!conf && !apps) current = "all";
  applyTheme();
  applyStaticText();
  $("refresh").append(icon("refresh"));
  $("search-icon").append(icon("search"));
  if (apps) { data = apps; lastSig = JSON.stringify(apps); render(); } else refresh();
  if (settings.update_repo && settings.update_auto_check) checkUpdate(false);
  setInterval(() => { if (!document.hidden) refresh(); }, 2000);
  setInterval(() => { if (!document.hidden) refreshGpu(); }, 5000);
})();
