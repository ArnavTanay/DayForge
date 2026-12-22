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

const settings = { hours: 3, start: "17:00" };
let editingId = null;

/* ---------- Date helpers (all in the device's local time) ---------- */
const dayStart = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; };
const dayEnd = () => { const d = dayStart(); d.setDate(d.getDate() + 1); return d; };
const pad = n => String(n).padStart(2, "0");
const dateValue = d => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
const timeValue = d => pad(d.getHours()) + ":" + pad(d.getMinutes());
const clock = d => d.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
const noTime = d => d.getHours() === 23 && d.getMinutes() === 59; // 23:59 means "date only"
const isToday = iso => iso && new Date(iso) >= dayStart() && new Date(iso) < dayEnd();

function todayTasks() {
  return state.tasks
    .filter(t => isToday(t.planned_start) || isToday(t.due_date) || (!t.completed && t.due_date && new Date(t.due_date) < dayStart()))
    .sort((a, b) => (a.planned_start ? Date.parse(a.planned_start) : Infinity) - (b.planned_start ? Date.parse(b.planned_start) : Infinity) || 0);
}

async function planDay() {
  const [h, m] = settings.start.split(":").map(Number);
  const begin = dayStart(); begin.setHours(h, m);
  const now = new Date(Math.ceil(Date.now() / 300000) * 300000); // next 5 minutes
  try {
    const result = await api("/plan/", { method: "POST", body: JSON.stringify({
      start: (now > begin ? now : begin).toISOString(),
      day_start: dayStart().toISOString(), day_end: dayEnd().toISOString(),
      study_minutes: Math.round(settings.hours * 60)
    }) });
    toast(result.planned + " planned" + (result.skipped.length ? ", " + result.skipped.length + " did not fit today" : ""));
    await loadTasks();
  } catch (e) { toast("Could not plan: " + e.message); }
}

function applySettings(meta = {}) {
  settings.hours = Number(meta.study_hours) || 3;
  settings.start = meta.study_start || "17:00";
  $("#study-value").textContent = settings.hours + "h";
}

async function createTask(title, category, priority, extra = {}) {
  try {
    await api("/tasks/", { method: "POST", body: JSON.stringify({ title, category, priority, ...extra }) });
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
function taskMeta(t) {
  const chips = [];
  if (t.planned_start && isToday(t.planned_start)) chips.push(clock(new Date(t.planned_start)));
  if (t.due_date) {
    const d = new Date(t.due_date);
    const late = !t.completed && d < new Date();
    const day = isToday(t.due_date) ? "today" : d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
    chips.push((late ? "Overdue: " : "Due ") + day + (noTime(d) ? "" : " " + clock(d)));
  }
  if (t.estimated_minutes) chips.push(t.estimated_minutes + " min");
  return chips.map(c => `<span class="chip">${escapeHtml(c)}</span>`).join("");
}

function taskMarkup(t) {
  return `<div class="task"><button class="check ${t.completed ? "done" : ""}" data-toggle="${t.id}" aria-label="Mark task ${t.completed ? "not done" : "done"}">${t.completed ? "✓" : ""}</button><div class="task-main" data-edit="${t.id}"><div class="task-title ${t.completed ? "done" : ""}">${escapeHtml(t.title)}</div><div class="chips" style="flex-wrap:wrap">${taskMeta(t)}<span class="chip">${escapeHtml(t.category)}</span><span class="chip ${t.priority}">${prioLabel[t.priority] || "Normal"}</span></div></div><button class="task-actions" data-delete="${t.id}" aria-label="Delete task" style="opacity:1">×</button></div>`;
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

  const today_ = todayTasks();
  const listFor = (items, empty) => {
    if (state.loading) return '<div class="empty">Loading your tasks...</div>';
    if (state.error) return '<div class="empty" style="color:var(--rose)">' + escapeHtml(state.error) + "</div>";
    return items.length ? items.map(taskMarkup).join("") : '<div class="empty">' + empty + "</div>";
  };
  const todayList = listFor(today_, "Nothing for today. Add a task due today, or press Plan my day.");
  $("#task-list").innerHTML = todayList; $("#myday-list").innerHTML = todayList;
  $("#all-list").innerHTML = listFor(tasks, "Nothing here yet. Add one small task to begin.");
  $("#task-total").textContent = today_.length + (today_.length === 1 ? " task" : " tasks");
  const minutes = today_.filter(t => isToday(t.planned_start)).reduce((n, t) => n + (t.estimated_minutes || 30), 0);
  $("#plan-info").textContent = minutes ? minutes + " of " + settings.hours * 60 + " study minutes planned." : "Today and overdue tasks.";

  const focus = today_.find(t => !t.completed) || tasks.find(t => !t.completed && t.priority === "high") || tasks.find(t => !t.completed);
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
function openModal(task) {
  $("#task-form").reset();
  editingId = task ? task.id : null;
  $("#modal-title").textContent = task ? "Edit task" : "Add a task";
  $("#task-submit").textContent = task ? "Save changes" : "Create task";
  $("#task-date").value = dateValue(new Date());
  if (task) {
    $("#task-title").value = task.title;
    $("#task-category").value = task.category;
    $("#task-priority").value = task.priority;
    $("#task-minutes").value = task.estimated_minutes || 30;
    const due = task.due_date ? new Date(task.due_date) : null;
    $("#task-date").value = due ? dateValue(due) : "";
    $("#task-time").value = due && !noTime(due) ? timeValue(due) : "";
  }
  $("#modal").classList.add("show"); $("#task-title").focus();
}
function closeModal() { $("#modal").classList.remove("show"); }

document.querySelectorAll(".nav").forEach(btn => btn.addEventListener("click", () => {
  document.querySelectorAll(".nav").forEach(n => n.classList.remove("active"));
  btn.classList.add("active");
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  $("#" + btn.dataset.view).classList.add("active");
  $("#crumb-current").textContent = btn.querySelector("span:last-child").textContent;
}));
$("#open-add").onclick = () => openModal(); $("#open-add-2").onclick = () => openModal(); $("#cancel").onclick = closeModal;
$("#modal").addEventListener("click", e => { if (e.target === $("#modal")) closeModal(); });

$("#task-form").addEventListener("submit", async e => {
  e.preventDefault();
  const title = $("#task-title").value.trim();
  if (!title) return;
  const category = $("#task-category").value, priority = $("#task-priority").value;
  const day = $("#task-date").value, time = $("#task-time").value;
  const date = day || (time ? dateValue(new Date()) : "");
  const extra = {
    due_date: date ? new Date(date + "T" + (time || "23:59")).toISOString() : null,
    estimated_minutes: Number($("#task-minutes").value) || null
  };
  const id = editingId;
  closeModal();
  if (!id) { await createTask(title, category, priority, extra); return; }
  try {
    await api("/tasks/" + id, { method: "PUT", body: JSON.stringify({ title, category, priority, ...extra }) });
    toast("Task saved");
  } catch (err) { toast("Could not save task: " + err.message); }
  await loadTasks();
});
$("#quick-form").addEventListener("submit", async e => {
  e.preventDefault();
  const title = $("#quick-input").value.trim();
  if (!title) return;
  $("#quick-input").value = "";
  const due = dayEnd(); due.setMinutes(due.getMinutes() - 1);
  await createTask(title, "Personal", "medium", { due_date: due.toISOString() });
});

document.addEventListener("click", e => {
  const toggle = e.target.closest("[data-toggle]"), del = e.target.closest("[data-delete]"), noteDel = e.target.closest("[data-note-delete]");
  const edit = e.target.closest("[data-edit]");
  if (edit) openModal(state.tasks.find(t => t.id === Number(edit.dataset.edit)));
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
  applySettings(user.user_metadata);
  loadNotes(); render(); renderChat(); loadTasks(); syncSettings();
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

/* ---------- Study settings live on the account, so every device sees them ---------- */
async function syncSettings() {
  const { data } = await sb.auth.getUser();
  if (data.user) { applySettings(data.user.user_metadata); render(); }
}
$("#open-settings").onclick = () => {
  $("#set-hours").value = settings.hours; $("#set-start").value = settings.start;
  $("#settings").classList.add("show");
};
$("#settings-cancel").onclick = () => $("#settings").classList.remove("show");
$("#settings-form").addEventListener("submit", async e => {
  e.preventDefault();
  const meta = { study_hours: Number($("#set-hours").value), study_start: $("#set-start").value };
  const { error } = await sb.auth.updateUser({ data: meta });
  if (error) { toast("Could not save: " + error.message); return; }
  applySettings(meta); render();
  $("#settings").classList.remove("show"); toast("Saved. Press Plan my day to re-plan.");
});
$("#plan-btn").onclick = planDay; $("#plan-btn-2").onclick = planDay;

/* ---------- Phone and PC stay fresh: reload when the app comes back ---------- */
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && userId) { loadTasks(); syncSettings(); }
});
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

initAuth();
