// Connects the screens in app.js to the backend and Supabase login.
// app.js keeps changing `db` as before; save() sends whatever changed.
const API = window.DAYFORGE_API;
const SESSION = 'dayforge.session';

// The fields the backend accepts for each list
const FIELDS = {
  areas: ['title', 'about'],
  goals: ['title', 'about', 'steps', 'level', 'parent', 'area', 'due', 'progress'],
  projects: ['title', 'about', 'steps', 'status', 'goal', 'area', 'due', 'progress'],
  tasks: ['title', 'about', 'steps', 'priority', 'status', 'due', 'repeat', 'tags', 'goal', 'project', 'area', 'done'],
  habits: ['title', 'routine', 'area'],
  events: ['title', 'date', 'time'],
  notes: ['title', 'body', 'tags', 'area'],
  focus: ['d', 'm', 't']
};
const ORDER = Object.keys(FIELDS); // things that are linked to come first
const PATH = { focus: '/focus/' };
const path = c => PATH[c] || `/${c}/`;

const blank = () => ({ name: '', dark: 0, in: 0, study_hours: 3, study_start: '17:00', ...Object.fromEntries(ORDER.map(c => [c, []])) });

let config, session = null, sent, timer = null, chain = Promise.resolve(), loaded = false, planInfo = null;
try { session = JSON.parse(localStorage.getItem(SESSION)) } catch (e) {}

// ---------- login (Supabase) ----------
function keep(data) {
  session = data && data.access_token
    ? { access_token: data.access_token, refresh_token: data.refresh_token, expires_at: Date.now() + data.expires_in * 1000 }
    : null;
  try { session ? localStorage.setItem(SESSION, JSON.stringify(session)) : localStorage.removeItem(SESSION) } catch (e) {}
}

async function supabase(route, body) {
  config = config || await (await fetch(API + '/config')).json();
  const res = await fetch(`${config.supabase_url}/auth/v1/${route}`, {
    method: 'POST',
    headers: { apikey: config.supabase_key, 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.msg || data.error_description || 'Sign in failed'), { status: res.status });
  return data;
}

let refreshing = null;
async function token() {
  if (!session) throw Object.assign(new Error('Please sign in'), { status: 401 });
  if (Date.now() > session.expires_at - 60000) {
    refreshing = refreshing || supabase('token?grant_type=refresh_token', { refresh_token: session.refresh_token })
      .then(keep).finally(() => refreshing = null);
    try { await refreshing } catch (e) { if (e.status) e.status = 401; throw e }
  }
  return session.access_token;
}

async function api(method, route, body) {
  const res = await fetch(API + route, {
    method,
    headers: { Authorization: `Bearer ${await token()}`, ...(body && { 'Content-Type': 'application/json' }) },
    body: body && JSON.stringify(body)
  });
  if (res.status == 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    const message = Array.isArray(d) ? `${d[0].loc.at(-1)}: ${d[0].msg}` : d || 'Request failed';
    throw Object.assign(new Error(message), { status: res.status });
  }
  return data;
}

// ---------- saving ----------
function payload(c, item) {
  const out = {};
  for (const f of FIELDS[c]) if (item[f] !== undefined && item[f] !== null) out[f] = item[f];
  if (out.title !== undefined) out.title = String(out.title).slice(0, 200);
  return out;
}

// A deleted goal or project leaves its title behind on other items
function dropDeadLinks() {
  const has = (c, title) => db[c].some(x => x.title == title);
  const targets = { goal: 'goals', parent: 'goals', project: 'projects', area: 'areas' };
  for (const c of ORDER) for (const item of db[c])
    for (const [field, list] of Object.entries(targets))
      if (FIELDS[c].includes(field) && item[field] && !has(list, item[field])) item[field] = '';
}

async function flush() {
  if (!loaded || !session) return;
  dropDeadLinks();
  let repeated = false;

  const profile = { name: db.name.slice(0, 100), dark: !!db.dark, study_hours: db.study_hours };
  const changedProfile = Object.fromEntries(Object.entries(profile).filter(([k, v]) => sent.profile[k] !== v));
  if (Object.keys(changedProfile).length) {
    await api('PUT', '/profile', changedProfile);
    Object.assign(sent.profile, changedProfile);
  }

  for (const c of ORDER) {
    for (const item of [...db[c]]) {
      const now = payload(c, item);
      if (c != 'focus' && !String(now.title || '').trim()) continue;

      if (!item.sid) {
        const made = await api('POST', path(c), now);
        item.sid = made.id;
        sent[c].set(item.sid, { ...now, log: [] });
        if (c == 'tasks' && now.done && now.repeat && now.repeat != 'Never') repeated = true;
      }

      const before = sent[c].get(item.sid);
      if (!before) continue;
      const changed = Object.fromEntries(Object.entries(now).filter(([k, v]) => String(before[k] ?? '') !== String(v)));
      if (Object.keys(changed).length) {
        await api('PUT', path(c) + item.sid, changed);
        Object.assign(before, changed);
        if (c == 'tasks' && changed.done && item.repeat && item.repeat != 'Never') repeated = true;
      }

      if (c == 'habits') {
        const log = [...(item.log || [])];
        for (const day of log.filter(d => !before.log.includes(d))) await api('PUT', `/habits/${item.sid}/log/${day}`);
        for (const day of before.log.filter(d => !log.includes(d))) await api('DELETE', `/habits/${item.sid}/log/${day}`);
        before.log = log;
      }
    }
  }

  for (const c of [...ORDER].reverse()) {
    const here = new Set(db[c].map(x => x.sid));
    for (const sid of [...sent[c].keys()]) {
      if (here.has(sid)) continue;
      await api('DELETE', path(c) + sid);
      sent[c].delete(sid);
    }
  }

  if (repeated) { await pull(['tasks']); redraw() } // the backend made the next copy
}

async function pull(lists) {
  for (const c of lists) {
    const rows = await api('GET', path(c));
    const items = rows.map(r => ({ ...r, sid: r.id }));
    if (c == 'notes') items.reverse(); // newest first
    db[c] = items;
    sent[c] = new Map(items.map(x => [x.sid, { ...payload(c, x), log: [...(x.log || [])] }]));
  }
}

async function load() {
  loaded = false;
  const profile = await api('GET', '/profile');
  db = { ...blank(), in: 1, name: profile.name, dark: profile.dark ? 1 : 0, study_hours: profile.study_hours, study_start: profile.study_start };
  sent = { profile: { name: db.name, dark: !!db.dark, study_hours: db.study_hours } };
  plan = planInfo = null;
  chat = []; draft = ''; // never carry one account's chat into another
  await pull(ORDER);
  loaded = true;
}

// Don't redraw under someone who is typing
function redraw() {
  if (!/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) && !$('#dlg').open) render();
}

async function failed(error) {
  if (error.status == 401) return signOut();
  if (error.status && error.status < 500) { // the backend refused: show what is really saved
    toast(error.message);
    try { await load(); render() } catch (e) {}
    return;
  }
  toast('Can’t reach the server. Your change will be retried.');
  clearTimeout(timer);
  timer = setTimeout(sync, 5000);
}

// One save at a time, in order
function sync() {
  clearTimeout(timer);
  timer = null;
  chain = chain.then(flush).catch(failed);
  return chain;
}

save = () => { clearTimeout(timer); timer = setTimeout(sync, 400) };
addEventListener('beforeunload', e => { if (timer) { sync(); e.preventDefault() } });

// ---------- sign in screen (same look as before) ----------
function signOut() {
  keep(null);
  loaded = false;
  db = blank();
  if ($('#dlg').open) $('#dlg').close();
  render();
  gate();
}

gate = function (message = '') {
  $('#gate')?.remove();
  if (db.in && db.name) return;
  const body = db.in
    ? `<h1>What should we call you?</h1><input id="gn" placeholder="Your name"><input id="gg" placeholder="One thing for this year (optional)"><button class="btn pri" data-a="hello">Enter my day</button>`
    : `<h1>Welcome back.</h1><p class="m">Forge the day, quietly.</p><input id="ge" type="email" placeholder="Email" autocomplete="email"><input id="gp" type="password" placeholder="Password" autocomplete="current-password"><button class="btn pri" data-a="signin">Sign in</button><p class="m" style="margin-top:14px;font-size:12px"><a href="#" data-a="signup" style="color:inherit">Create account</a></p>`;
  document.body.insertAdjacentHTML('beforeend', `<div id="gate"><div><div class="brand" style="padding:0">DayForge</div>${body}<p class="m" id="gm" role="alert" style="font-size:12px">${esc(message)}</p></div></div>`);
};

async function enter(route) {
  const email = $('#ge').value.trim(), password = $('#gp').value;
  const say = m => { if ($('#gm')) $('#gm').textContent = m };
  if (!email || password.length < 6) return say('Enter your email and a password of at least 6 characters.');
  say('One moment…');
  try {
    const data = await supabase(route, { email, password });
    if (!data.access_token) return say('Check your email to confirm your account, then sign in.');
    keep(data);
    await load();
    render();
    gate();
  } catch (e) {
    say(e.status ? e.message : 'Can’t reach the server. Is the backend running?');
  }
}

A.signin = () => { enter('token?grant_type=password'); return 1 };
A.signup = () => { enter('signup'); return 1 };
A.signout = () => {
  sync().then(() => {
    if (session) supabase('logout', {}).catch(() => {});
    signOut();
  });
  return 1;
};
document.addEventListener('click', e => { if (e.target.closest('[data-a=signup]')) e.preventDefault() });
document.addEventListener('keydown', e => {
  if (e.key == 'Enter' && ['ge', 'gp'].includes(e.target.id)) A.signin();
  if (e.key == 'Enter' && ['gn', 'gg'].includes(e.target.id)) document.querySelector('[data-a=hello]').click();
});

// ---------- backup and reset ----------
A.export = () => {
  sync().then(() => api('GET', '/backup/export')).then(data => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: 'application/json' }));
    a.download = 'dayforge-backup.json';
    a.click();
  }).catch(e => toast(e.message));
  return 1;
};

A.reset = b => {
  if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Confirm reset'; return 1 }
  sync().then(() => api('DELETE', '/backup/data')).then(load).then(() => { render(); toast('All data reset') }).catch(failed);
  return 1;
};

document.addEventListener('change', e => {
  if (e.target.id == 'hours') {
    db.study_hours = Math.min(16, Math.max(0.25, +e.target.value || 3));
    save();
  }
  if (e.target.id != 'imp' || !e.target.files[0]) return;
  const file = e.target.files[0];
  sync()
    .then(() => file.text())
    .then(text => api('POST', '/backup/import', JSON.parse(text)))
    .then(load)
    .then(() => { render(); gate(); toast('Backup restored') })
    .catch(() => toast('That file is not a DayForge backup'));
});

const oldSettings = V.settings;
V.settings = () => oldSettings().replace('</div>\n<h2>Appearance',
  `<label>Study hours per day<input id="hours" type="number" min="0.25" max="16" step="0.25" value="${+db.study_hours}"></label></div>\n<h2>Appearance`);

// ---------- AI planner ----------
A.plan = () => {
  const now = new Date(), [h, m] = db.study_start.split(':');
  const begin = new Date(now); begin.setHours(+h, +m, 0, 0);
  const end = new Date(now); end.setHours(24, 0, 0, 0);
  planInfo = 'loading';
  render();
  sync()
    .then(() => api('POST', '/plan/suggest', { today: today(), start: (now > begin ? now : begin).toISOString(), day_end: end.toISOString() }))
    .then(result => { planInfo = result; redraw() })
    .catch(e => { planInfo = null; redraw(); toast(e.message) });
  return 1;
};

A.approve = () => {
  if (!planInfo?.items?.length) return 1;
  const items = planInfo.items.map(i => ({ id: i.id, start: i.start }));
  sync()
    .then(() => api('POST', '/plan/approve', { today: today(), items }))
    .then(() => pull(['tasks']))
    .then(() => { planInfo = null; render(); toast('Plan applied') })
    .catch(failed);
  return 1;
};

const clockTime = iso => new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });

function planHtml() {
  const p = planInfo;
  if (!p) return '';
  if (p == 'loading') return '<p class="m">Planning your day…</p>';
  return `<h2>Suggested plan</h2>${p.notice ? `<p class="m">${esc(p.notice)}</p>` : ''}
${p.items.map(i => `<div class="row"><div><b>${clockTime(i.start)} ${esc(i.title)}</b><small>${i.minutes} min. ${esc(i.reason)}</small></div></div>`).join('')}
${p.dropped.length ? `<h2>Not today</h2>${p.dropped.map(d => `<div class="row"><div>${esc(d.title)}<small>${esc(d.reason)}</small></div></div>`).join('')}` : ''}
${p.items.length ? '<p style="margin-top:12px"><button class="btn pri" data-a="approve">Approve: set these due today</button></p>' : ''}`;
}

V.ai = () => `<h1>AI Space</h1><p class="card">AI suggests a plan that fits your study hours, using task titles, priorities, due dates and time estimates. This button changes nothing until you approve.</p><button class="btn pri" data-a="plan">Plan my day</button>${planHtml()}${chatHtml()}`;

// ---------- AI chat ----------
let chat = [], draft = '', busy = false;

async function send() {
  const text = draft.trim();
  if (!text || busy) return;
  chat.push({ role: 'user', text });
  draft = '';
  busy = true;
  render();
  try {
    await sync(); // the AI should see your latest changes
    const messages = chat.filter(m => !m.error).slice(-10).map(m => ({ role: m.role, text: m.text.slice(0, 2000) }));
    const res = await api('POST', '/chat/', { today: today(), messages });
    const did = res.actions.join('\n');
    chat.push({ role: 'assistant', text: res.reply + (did ? '\n' + did : '') });
    if (did) await (chain = chain.then(flush).then(() => pull(['tasks', 'events', 'habits', 'notes'])).catch(failed));
  } catch (e) {
    if (e.status == 401) return signOut();
    chat.push({ role: 'assistant', text: e.status ? e.message : 'Can’t reach the server.', error: true });
  } finally {
    busy = false;
  }
  if (location.hash == '#ai') { render(); $('#chat')?.focus() }
}

A.send = () => { send(); return 1 };
document.addEventListener('input', e => { if (e.target.id == 'chat') draft = e.target.value });
document.addEventListener('keydown', e => { if (e.key == 'Enter' && !e.shiftKey && e.target.id == 'chat') { e.preventDefault(); send() } });

const chatHtml = () => `<h2>Chat</h2><p class="m">Ask it to add or move tasks, add events, habits and notes, or plan your day. It does this straight away and lists what it did. It can't delete. Your messages and task titles are sent to Google Gemini.</p>
${chat.map(m => `<div class="card" style="white-space:pre-wrap"><b>${m.role == 'user' ? 'You' : 'DayForge AI'}</b><br>${esc(m.text)}</div>`).join('')}
${busy ? '<p class="m">Thinking…</p>' : ''}
<input id="chat" maxlength="2000" value="${esc(draft)}" placeholder="Add revise DBMS tomorrow, high priority" aria-label="Message the AI"><p style="margin-top:10px"><button class="btn pri" data-a="send">Send</button></p>`;

// ---------- start ----------
db = blank();
render();
if (session) {
  $('#gate')?.remove();
  load().then(() => { render(); gate() }).catch(e => {
    if (e.status == 401) return signOut();
    gate('Can’t reach the server. Start the backend, then reload.');
  });
} else gate();
