const API_BASE = ""; // same server serves the frontend and the API
let sb = null; // Supabase client
let userId = null;
const $ = s => document.querySelector(s);
const today = new Date();
const state = { tasks: [], notes: [], loading: true, error: "" };

const escapeHtml = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- API layer: the only place that talks to the backend ---------- */
async function api(path, options = {}) {
  const { data: { session } } = await sb.auth.getSession(); // refreshes an expired token
  const headers = { "Content-Type": "application/json" };
  if (session) headers.Authorization = "Bearer " + session.access_token;
  const res = await fetch(API_BASE + path, { ...options, headers });
  if (res.status === 401) {
    await sb.auth.signOut({ scope: "local" });
    throw new Error("Session expired, please log in again");
  }
  if (!res.ok) {
    let msg = "Server returned " + res.status;
    try {
      const data = await res.json();
      msg = Array.isArray(data.detail) ? data.detail.map(x => x.msg).join(", ") : (data.detail || msg);
    } catch (e) {}
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}

async function loadTasks() {
  try {
    const tasks = await api("/tasks/");
    state.tasks = tasks.sort((a, b) => b.id - a.id);
    state.error = "";
  } catch (e) {
    state.error = "Can't reach the DayForge server. Check that the backend is running. (" + e.message + ")";
  }
  state.loading = false;
  render();
}

async function createTask(title, category, priority) {
  try {
    await api("/tasks/", { method: "POST", body: JSON.stringify({ title, category, priority }) });
    toast("Task added");
    await loadTasks();
  } catch (e) { toast("Could not add task: " + e.message); }
}

async function toggleTask(id) {
  const task = state.tasks.find(t => t.id === id);
  if (!task) return;
  try {
    await api("/tasks/" + id, { method: "PUT", body: JSON.stringify({ completed: !task.completed }) });
  } catch (e) { toast("Could not update task: " + e.message); }
  await loadTasks();
}

async function deleteTask(id) {
  try {
    await api("/tasks/" + id, { method: "DELETE" });
    toast("Task removed");
  } catch (e) { toast("Could not delete task: " + e.message); }
  await loadTasks();
}

/* ---------- Notes stay in the browser for now (no notes API yet) ---------- */
const notesKey = () => "dayforge.notes." + userId; // one list per account
function loadNotes() { try { state.notes = JSON.parse(localStorage.getItem(notesKey())) || []; } catch (e) { state.notes = []; } }
const saveNotes = () => { try { localStorage.setItem(notesKey(), JSON.stringify(state.notes)); } catch (e) {} };

/* ---------- Header, greeting, week strip ---------- */
const hour = today.getHours();
const greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
$("#full-date").textContent = today.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
$("#date").textContent = today.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const offset = (today.getDay() + 6) % 7;
$("#week").innerHTML = ["M", "T", "W", "T", "F", "S", "S"].map((d, i) => {
  const x = new Date(today); x.setDate(today.getDate() - offset + i);
  return `<div class="day ${i === offset ? "today" : ""}"><span>${d}</span><b>${x.getDate()}</b></div>`;
}).join("");

/* ---------- Rendering ---------- */
const prioLabel = { high: "High", medium: "Normal", low: "Low" };
function taskMarkup(t) {
  return `<div class="task"><button class="check ${t.completed ? "done" : ""}" data-toggle="${t.id}" aria-label="Mark task ${t.completed ? "not done" : "done"}">${t.completed ? "✓" : ""}</button><div class="task-main"><div class="task-title ${t.completed ? "done" : ""}">${escapeHtml(t.title)}</div><div class="chips"><span class="chip">${escapeHtml(t.category)}</span><span class="chip ${t.priority}">${prioLabel[t.priority] || "Normal"}</span></div></div><button class="task-actions" data-delete="${t.id}" aria-label="Delete task">×</button></div>`;
}

function render() {
  const tasks = state.tasks;
  const done = tasks.filter(t => t.completed).length, left = tasks.length - done;
  const rate = tasks.length ? Math.round(done / tasks.length * 100) : 0;
  $("#completed-count").textContent = done;
  $("#pending-count").textContent = left;
  $("#progress-count").textContent = rate + "%";
  $("#high-count").textContent = tasks.filter(t => !t.completed && t.priority === "high").length;
  $("#ring").style.setProperty("--p", rate);
  $("#task-total").textContent = tasks.length + (tasks.length === 1 ? " task" : " tasks");

  let list;
  if (state.loading) list = '<div class="empty">Loading your tasks...</div>';
  else if (state.error) list = '<div class="empty" style="color:var(--rose)">' + escapeHtml(state.error) + "</div>";
  else if (!tasks.length) list = '<div class="empty">Nothing here yet. Add one small task to begin.</div>';
  else list = tasks.map(taskMarkup).join("");
  $("#task-list").innerHTML = list; $("#myday-list").innerHTML = list; $("#all-list").innerHTML = list;

  const focus = tasks.find(t => !t.completed && t.priority === "high") || tasks.find(t => !t.completed);
  $("#focus-title").textContent = focus ? focus.title : (tasks.length ? "You've cleared your list. Take a breath." : "Choose your most important task.");
  $("#focus-status").textContent = focus ? "Start here, then tick it off." : "All caught up";
  $("#report-total").textContent = tasks.length; $("#report-done").textContent = done;
  $("#report-left").textContent = left; $("#report-rate").textContent = rate + "%";

  $("#saved-notes").innerHTML = state.notes.length
    ? state.notes.map((n, i) => `<div class="panel" style="margin-bottom:10px"><div style="font-weight:700;margin-bottom:6px">${escapeHtml(n.title)}</div><div style="white-space:pre-wrap;color:var(--muted);font-size:13px">${escapeHtml(n.body)}</div><button class="ghost" style="margin-top:12px" data-note-delete="${i}">Delete note</button></div>`).join("")
    : '<div class="section-meta">No saved notes yet.</div>';
}

/* ---------- UI wiring ---------- */
function toast(msg) { const el = document.createElement("div"); el.className = "toast"; el.textContent = msg; document.body.appendChild(el); setTimeout(() => el.remove(), 2600); }
function openModal() { $("#modal").classList.add("show"); $("#task-title").focus(); }
function closeModal() { $("#modal").classList.remove("show"); }

document.querySelectorAll(".nav").forEach(btn => btn.addEventListener("click", () => {
  document.querySelectorAll(".nav").forEach(n => n.classList.remove("active"));
  btn.classList.add("active");
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  $("#" + btn.dataset.view).classList.add("active");
  $("#crumb-current").textContent = btn.querySelector("span:last-child").textContent;
}));
$("#open-add").onclick = openModal; $("#open-add-2").onclick = openModal; $("#cancel").onclick = closeModal;
$("#modal").addEventListener("click", e => { if (e.target === $("#modal")) closeModal(); });

$("#task-form").addEventListener("submit", async e => {
  e.preventDefault();
  const title = $("#task-title").value.trim();
  if (!title) return;
  const category = $("#task-category").value, priority = $("#task-priority").value;
  $("#task-form").reset(); closeModal();
  await createTask(title, category, priority);
});
$("#quick-form").addEventListener("submit", async e => {
  e.preventDefault();
  const title = $("#quick-input").value.trim();
  if (!title) return;
  $("#quick-input").value = "";
  await createTask(title, "Personal", "medium");
});

document.addEventListener("click", e => {
  const toggle = e.target.closest("[data-toggle]"), del = e.target.closest("[data-delete]"), noteDel = e.target.closest("[data-note-delete]");
  if (toggle) toggleTask(Number(toggle.dataset.toggle));
  if (del) deleteTask(Number(del.dataset.delete));
  if (noteDel) { state.notes.splice(+noteDel.dataset.noteDelete, 1); saveNotes(); render(); }
});
$("#save-note").onclick = () => {
  const title = $("#note-title").value.trim(), body = $("#note-body").value.trim();
  if (!title && !body) { toast("Write something first"); return; }
  state.notes.unshift({ title: title || "Untitled note", body });
  $("#note-title").value = ""; $("#note-body").value = "";
  saveNotes(); render(); toast("Note saved");
};
document.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openModal(); }
  if (e.key === "Escape") closeModal();
});

/* ---------- Assistant: UI only. Replace askAssistant() with a fetch to /chat later. ---------- */
const chat = [{ role: "ai", text: "Hi. I'm not connected to a model yet. Once the DayForge backend has a chat endpoint, I'll help you plan your day here." }];
async function askAssistant(text) {
  // FUTURE: const data = await api("/chat", { method: "POST", body: JSON.stringify({ message: text }) }); return data.reply;
  return "The assistant isn't connected yet, so I can't answer \"" + text + "\" for now.";
}
function renderChat() {
  const box = $("#msgs");
  box.innerHTML = chat.map(m => `<div class="msg ${m.role === "me" ? "me" : "ai"}">${escapeHtml(m.text)}</div>`).join("");
  box.scrollTop = box.scrollHeight;
}
async function sendChat(text) {
  text = text.trim(); if (!text) return;
  chat.push({ role: "me", text }); renderChat();
  let reply;
  try { reply = await askAssistant(text); } catch (e) { reply = "Couldn't reach the assistant. Check that the backend is running."; }
  chat.push({ role: "ai", text: reply }); renderChat();
}
$("#chat-form").addEventListener("submit", e => { e.preventDefault(); const v = $("#chat-input").value; $("#chat-input").value = ""; sendChat(v); });
$("#suggest").addEventListener("click", e => { const b = e.target.closest("button"); if (b) sendChat(b.textContent); });

/* ---------- Auth ---------- */
const authMsg = text => { $("#auth-msg").textContent = text; };

function showApp(user) {
  if (userId === user.id) return; // token refresh, nothing to redo
  userId = user.id;
  const name = user.email.split("@")[0];
  $("#greeting").textContent = greeting + ", " + name;
  $("#avatar").textContent = name.slice(0, 2).toUpperCase();
  $("#auth").hidden = true;
  $("#app").hidden = false;
  loadNotes(); render(); renderChat(); loadTasks();
}

async function initAuth() {
  try {
    const cfg = await (await fetch(API_BASE + "/config")).json();
    sb = supabase.createClient(cfg.supabase_url, cfg.supabase_key);
  } catch (e) { authMsg("Could not start. Refresh the page."); return; }
  authMsg("");
  sb.auth.onAuthStateChange((event, session) => {
    // setTimeout: Supabase warns against calling its methods inside this callback
    setTimeout(() => {
      if (session) showApp(session.user);
      else if (userId) location.reload(); // wipes the previous user's data from the page
    }, 0);
  });
}

$("#auth-form").addEventListener("submit", async e => {
  e.preventDefault();
  if (!sb) return;
  const email = $("#auth-email").value.trim(), password = $("#auth-password").value;
  const signup = e.submitter && e.submitter.value === "signup";
  authMsg("Please wait...");
  const { data, error } = signup
    ? await sb.auth.signUp({ email, password, options: { emailRedirectTo: location.origin } })
    : await sb.auth.signInWithPassword({ email, password });
  if (error) authMsg(error.message);
  else if (signup && !data.session) authMsg("Check your email and click the link to confirm.");
  else authMsg("");
});
$("#logout").onclick = () => sb.auth.signOut({ scope: "local" });

initAuth();
