"use strict";

let currentSessionId = null;
let allSessions = [];
let isSending = false;
let toolsLoaded = false;

const elShell = document.querySelector(".app-shell");
const elChatMain = document.getElementById("chat-main");
const elMessages = document.getElementById("messages");
const elSessionList = document.getElementById("session-list");
const elSessionSearch = document.getElementById("session-search");
const elTitle = document.getElementById("chat-title");
const elGreeting = document.getElementById("greeting-text");
const elBadge = document.getElementById("status-badge");
const elStatusText = document.getElementById("status-text");
const elModelChip = document.getElementById("model-chip");
const elForm = document.getElementById("chat-form");
const elInput = document.getElementById("message-input");
const elSend = document.getElementById("send-btn");
const elNewBtn = document.getElementById("new-chat-btn");
const elSidebarClose = document.getElementById("sidebar-close");
const elSidebarOpen = document.getElementById("sidebar-open");
const elThemeBtn = document.getElementById("theme-btn");
const elThemeLabel = document.getElementById("theme-label");
const elSun = document.getElementById("theme-icon-sun");
const elMoon = document.getElementById("theme-icon-moon");
const elToolsBtn = document.getElementById("tools-btn");
const elToolsCount = document.getElementById("tools-count");
const elDrawer = document.getElementById("tools-drawer");
const elDrawerClose = document.getElementById("drawer-close");
const elDrawerBackdrop = document.getElementById("drawer-backdrop");
const elDrawerSub = document.getElementById("drawer-sub");
const elToolsList = document.getElementById("tools-list");

function setGreeting() {
  const hr = new Date().getHours();
  if (hr < 12) elGreeting.textContent = "Good morning";
  else if (hr < 17) elGreeting.textContent = "Good afternoon";
  else elGreeting.textContent = "Good evening";
}

function setEmptyMode(empty) {
  elChatMain.classList.toggle("is-empty", empty);
}

function syncSendState() {
  elSend.disabled = isSending || !elInput.value.trim();
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderInline(text) {
  let out = escHtml(text);
  out = out.replace(/`([^`]+)`/g, "<code>$1</code>");
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  return out;
}

function isNumericCell(raw) {
  const s = String(raw || "").trim().replace(/[,$%]/g, "");
  return s !== "" && /^-?\d+(\.\d+)?$/.test(s);
}

function csvEscape(val) {
  const s = String(val ?? "");
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function renderMarkdown(md) {
  const lines = String(md || "").replace(/\r\n/g, "\n").split("\n");
  let html = "";
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (line.trim().startsWith("```")) {
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(escHtml(lines[i]));
        i++;
      }
      i++;
      html += `<pre><code>${codeLines.join("\n")}</code></pre>`;
      continue;
    }

    if (line.includes("|") && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(lines[i + 1])) {
      const splitRaw = (r) => r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
      const rawHeaders = splitRaw(line);
      i += 2;
      const rawBody = [];
      while (i < lines.length && lines[i].includes("|") && lines[i].trim() !== "") {
        rawBody.push(splitRaw(lines[i]));
        i++;
      }
      const numericCols = rawHeaders.map((_, ci) =>
        rawBody.length > 0 && rawBody.every((row) => isNumericCell(row[ci]))
      );
      const csvText = [rawHeaders, ...rawBody].map((r) => r.map(csvEscape).join(",")).join("\n");

      html += `<div class="table-wrap">`;
      html += `<div class="table-toolbar"><span>${rawBody.length} rows</span>`;
      html += `<button type="button" class="mini-btn copy-csv-btn" data-csv="${escHtml(csvText)}">Copy CSV</button></div>`;
      html += `<div class="table-scroll"><table><thead><tr>`;
      html += rawHeaders.map((h, ci) => `<th class="${numericCols[ci] ? "num" : ""}">${renderInline(h)}</th>`).join("");
      html += `</tr></thead><tbody>`;
      html += rawBody
        .map((r) => "<tr>" + r.map((c, ci) => `<td class="${numericCols[ci] ? "num" : ""}">${renderInline(c)}</td>`).join("") + "</tr>")
        .join("");
      html += `</tbody></table></div></div>`;
      continue;
    }

    const hm = line.match(/^(#{1,3})\s+(.*)$/);
    if (hm) {
      const lvl = hm[1].length;
      html += `<h${lvl}>${renderInline(hm[2])}</h${lvl}>`;
      i++;
      continue;
    }

    if (/^\s*[-*]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        items.push(`<li>${renderInline(lines[i].replace(/^\s*[-*]\s+/, ""))}</li>`);
        i++;
      }
      html += `<ul>${items.join("")}</ul>`;
      continue;
    }

    if (/^\s*\d+\.\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(`<li>${renderInline(lines[i].replace(/^\s*\d+\.\s+/, ""))}</li>`);
        i++;
      }
      html += `<ol>${items.join("")}</ol>`;
      continue;
    }

    if (line.trim() === "") {
      i++;
      continue;
    }

    html += `<p>${renderInline(line)}</p>`;
    i++;
  }
  return html;
}

function flashBtn(btn, label) {
  const prev = btn.textContent;
  btn.textContent = label;
  setTimeout(() => { btn.textContent = prev; }, 1400);
}

function appendMessage(role, content, opts = {}) {
  setEmptyMode(false);

  const row = document.createElement("div");
  row.className = `msg-row ${role}`;

  if (role === "assistant" && Array.isArray(opts.toolTrace) && opts.toolTrace.length > 0) {
    const details = document.createElement("details");
    details.className = "tool-trace";
    const totalMs = opts.toolTrace.reduce((acc, it) => acc + Number(it.duration_ms || 0), 0).toFixed(0);
    const summary = document.createElement("summary");
    summary.textContent = `Used ${opts.toolTrace.length} tool${opts.toolTrace.length === 1 ? "" : "s"} · ${totalMs} ms`;
    details.appendChild(summary);

    for (const item of opts.toolTrace) {
      const div = document.createElement("div");
      div.className = "trace-item";
      const cls = item.status === "ok" ? "ok" : "err";
      div.innerHTML =
        `<div class="trace-head">` +
          `<span class="trace-tool">${escHtml(item.tool)}</span>` +
          `<span class="trace-status ${cls}">${escHtml(item.status)}</span>` +
          `<span class="trace-time">${escHtml(item.duration_ms)} ms</span>` +
        `</div>` +
        `<pre class="trace-args">${escHtml(JSON.stringify(item.arguments || {}, null, 2))}</pre>`;
      details.appendChild(div);
    }
    row.appendChild(details);
  }

  const bubble = document.createElement("div");
  if (role === "user") {
    bubble.className = "msg-bubble";
    bubble.textContent = content;
  } else {
    bubble.className = `msg-bubble assistant-body${opts.error ? " error" : ""}`;
    bubble.innerHTML = renderMarkdown(content);
    bubble.querySelectorAll(".copy-csv-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        navigator.clipboard?.writeText(btn.getAttribute("data-csv") || "");
        flashBtn(btn, "Copied");
      });
    });
  }
  row.appendChild(bubble);

  if (role === "assistant" && !opts.error) {
    const foot = document.createElement("div");
    foot.className = "msg-foot";
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "mini-btn";
    copyBtn.textContent = "Copy";
    copyBtn.onclick = () => {
      navigator.clipboard?.writeText(content);
      flashBtn(copyBtn, "Copied");
    };
    foot.appendChild(copyBtn);
    if (opts.meta) {
      const meta = document.createElement("span");
      meta.className = "msg-meta";
      meta.textContent = opts.meta;
      foot.appendChild(meta);
    }
    row.appendChild(foot);
  }

  elMessages.appendChild(row);
  elMessages.scrollTop = elMessages.scrollHeight;
  return row;
}

async function fetchStatus() {
  try {
    const r = await fetch("/api/health");
    const data = await r.json();
    elStatusText.textContent = "Ready";
    elBadge.className = "status-pill ok";
    const shortModel = String(data.model || "").split("/").pop();
    elModelChip.textContent = shortModel;
  } catch {
    elStatusText.textContent = "Offline";
    elBadge.className = "status-pill err";
  }
}

function renderSessionList() {
  const filter = (elSessionSearch.value || "").trim().toLowerCase();
  const filtered = filter
    ? allSessions.filter((s) => (s.title || "").toLowerCase().includes(filter))
    : allSessions;

  elSessionList.innerHTML = "";
  if (filtered.length === 0) {
    const empty = document.createElement("div");
    empty.className = "session-empty";
    empty.textContent = filter ? "No matches" : "No chats yet";
    elSessionList.appendChild(empty);
    return;
  }

  for (const s of filtered) {
    const div = document.createElement("div");
    div.className = `session-item${s.session_id === currentSessionId ? " active" : ""}`;
    const title = document.createElement("span");
    title.className = "session-title";
    title.textContent = s.title;
    title.onclick = () => openSession(s.session_id);
    const del = document.createElement("button");
    del.className = "session-del";
    del.textContent = "×";
    del.title = "Delete chat";
    del.onclick = async (e) => {
      e.stopPropagation();
      await fetch(`/api/sessions/${s.session_id}`, { method: "DELETE" });
      if (currentSessionId === s.session_id) resetToNewChat();
      loadSessions();
    };
    div.appendChild(title);
    div.appendChild(del);
    elSessionList.appendChild(div);
  }
}

async function loadSessions() {
  try {
    const r = await fetch("/api/sessions");
    const data = await r.json();
    allSessions = data.sessions || [];
    renderSessionList();
  } catch {}
}

function resetToNewChat() {
  currentSessionId = null;
  elTitle.textContent = "";
  elMessages.innerHTML = "";
  setGreeting();
  setEmptyMode(true);
  renderSessionList();
  elInput.focus();
}

async function openSession(sid) {
  const r = await fetch(`/api/sessions/${sid}`);
  if (!r.ok) return;
  const s = await r.json();
  currentSessionId = s.session_id;
  elTitle.textContent = s.title;
  elMessages.innerHTML = "";
  for (const m of s.messages || []) {
    appendMessage(m.role, m.content, { toolTrace: m.tool_trace });
  }
  setEmptyMode((s.messages || []).length === 0);
  renderSessionList();
}

async function sendMessage(text) {
  const msg = String(text || "").trim();
  if (isSending || !msg) return;
  isSending = true;
  syncSendState();

  appendMessage("user", msg);
  elInput.value = "";
  elInput.style.height = "auto";
  if (!elTitle.textContent) elTitle.textContent = msg.slice(0, 56);

  const startedAt = performance.now();
  const thinking = document.createElement("div");
  thinking.className = "thinking-card";
  thinking.innerHTML = `<i class="pulse-dot"></i><span class="thinking-label">Thinking…</span>`;
  elMessages.appendChild(thinking);
  elMessages.scrollTop = elMessages.scrollHeight;
  const labelEl = thinking.querySelector(".thinking-label");
  const timer = setInterval(() => {
    const sec = ((performance.now() - startedAt) / 1000).toFixed(1);
    labelEl.textContent = `Querying data… ${sec}s`;
  }, 200);

  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: currentSessionId, message: msg }),
    });
    const data = await r.json();
    clearInterval(timer);
    thinking.remove();

    if (!r.ok) {
      appendMessage("assistant", data?.error?.message || "Something went wrong.", { error: true });
    } else {
      currentSessionId = data.session_id;
      const meta = `${(data.elapsed_ms / 1000).toFixed(1)}s`;
      appendMessage("assistant", data.answer, { toolTrace: data.tool_trace, meta });
      loadSessions();
    }
  } catch {
    clearInterval(timer);
    thinking.remove();
    appendMessage("assistant", "Unable to reach the QueryBridge backend.", { error: true });
  } finally {
    isSending = false;
    syncSendState();
    elInput.focus();
  }
}

async function openToolsDrawer() {
  elDrawer.classList.add("open");
  elDrawerBackdrop.classList.add("open");
  elDrawer.setAttribute("aria-hidden", "false");
  if (toolsLoaded) return;
  try {
    const r = await fetch("/api/tools");
    const data = await r.json();
    const tools = data.tools || [];
    elToolsCount.textContent = `Tools (${tools.length})`;
    elDrawerSub.textContent = `${tools.length} read-only tools active`;
    elToolsList.innerHTML = tools
      .map(
        (t) =>
          `<div class="tool-card">` +
            `<div class="tool-card-name">${escHtml(t.name)}</div>` +
            `<div class="tool-card-desc">${escHtml(t.description || "")}</div>` +
          `</div>`
      )
      .join("");
    toolsLoaded = true;
  } catch {
    elToolsList.innerHTML = `<div class="drawer-empty">Unable to load tools.</div>`;
  }
}

function closeToolsDrawer() {
  elDrawer.classList.remove("open");
  elDrawerBackdrop.classList.remove("open");
  elDrawer.setAttribute("aria-hidden", "true");
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("qb_desk_theme", theme);
  elThemeLabel.textContent = theme === "light" ? "Dark" : "Light";
  elSun.style.display = theme === "dark" ? "" : "none";
  elMoon.style.display = theme === "light" ? "" : "none";
}

elForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(elInput.value);
});

elInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage(elInput.value);
  }
});

elInput.addEventListener("input", () => {
  elInput.style.height = "auto";
  elInput.style.height = Math.min(elInput.scrollHeight, 180) + "px";
  syncSendState();
});

elSessionSearch.addEventListener("input", renderSessionList);
elNewBtn.addEventListener("click", resetToNewChat);
elSidebarClose.addEventListener("click", () => elShell.classList.add("sidebar-collapsed"));
elSidebarOpen.addEventListener("click", () => elShell.classList.remove("sidebar-collapsed"));
elThemeBtn.addEventListener("click", () => {
  const cur = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(cur === "light" ? "dark" : "light");
});
elToolsBtn.addEventListener("click", openToolsDrawer);
elDrawerClose.addEventListener("click", closeToolsDrawer);
elDrawerBackdrop.addEventListener("click", closeToolsDrawer);

document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    resetToNewChat();
  } else if (e.key === "Escape") {
    closeToolsDrawer();
  }
});

document.querySelectorAll(".prompt-chip").forEach((btn) => {
  btn.addEventListener("click", () => sendMessage(btn.getAttribute("data-prompt")));
});

setGreeting();
applyTheme(localStorage.getItem("qb_desk_theme") || "light");
fetchStatus();
loadSessions();
syncSendState();
elInput.focus();
