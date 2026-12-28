// Presentation only: page layouts, icons and the AI chat screen.
const ICONS = {
  overview: 'M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z', life: 'M12 3a9 9 0 100 18 9 9 0 000-18zM12 8a4 4 0 100 8 4 4 0 000-8z',
  goals: 'M5 21V4h11l-2 4 2 4H5', tasks: 'M9 11l3 3 8-8M20 13v7H4V4h11', projects: 'M3 6h6l2 3h10v11H3z', habits: 'M20 8a8 8 0 00-15 1M4 4v5h5M4 16a8 8 0 0015-1M20 20v-5h-5',
  focus: 'M12 5a8 8 0 100 16 8 8 0 000-16zM12 9v4l3 2M9 2h6', calendar: 'M4 5h16v16H4zM4 10h16M8 3v4M16 3v4', notes: 'M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3',
  ai: 'M12 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2z', analytics: 'M4 20V10M10 20V4M16 20v-7M22 20H2', settings: 'M4 7h10M18 7h2M4 17h2M10 17h10M16 4v6M8 14v6', search: 'M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4'
};
const icon = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[k]}"/></svg>`;
const head = (title, sub, action = '') => `<div class="head"><div><h1>${title}</h1><p>${sub}</p></div>${action}</div>`;
const count = (n, word) => `${n} ${word}${n == 1 ? '' : 's'}`;
const column = (title, c, items) => `<section class="col"><h2>${title}<span class="m">${items.length}</span></h2>${list(c, items)}</section>`;

V.life = () => head('My Life', 'Where your goals and tasks are going.', add('areas', 'Area')) + `<div class="areas">${db.areas.map(a => {
  const of = c => db[c].filter(x => x.area == a.title), g = of('goals'), p = g.length ? Math.round(g.reduce((s, x) => s + +x.progress, 0) / g.length) : 0;
  return `<button class="card" data-a="area" data-id="${a.id}"><span class="top"><i>${esc(a.title[0])}</i><b>${p}%</b></span><span><b>${esc(a.title)}</b><br><span class="m">${count(g.length, 'goal')}, ${count(of('tasks').length, 'task')}</span>${bar(p)}</span></button>`;
}).join('')}</div>`;

V.goals = () => head('Goals', 'A year, broken into months and weeks.', add('goals', 'Goal')) +
  `<div class="cols">${['Yearly', 'Monthly', 'Weekly'].map(l => column(l, 'goals', db.goals.filter(g => g.level == l))).join('')}</div>`;
V.projects = () => head('Projects', count(db.projects.filter(p => p.status == 'Active').length, 'active project'), add('projects', 'Project')) +
  `<div class="cols">${['Planned', 'Active', 'Done'].map(s => column(s, 'projects', db.projects.filter(p => p.status == s))).join('')}</div>`;
V.habits = () => head('Habits & Routines', `${db.habits.filter(h => h.log.includes(today())).length} of ${db.habits.length} done today`, add('habits', 'Habit')) +
  `<div class="cols">${[...new Set(['Morning', 'Evening', 'Anytime', ...db.habits.map(h => h.routine || 'Anytime')])].map(r => column(esc(r), 'habits', db.habits.filter(h => (h.routine || 'Anytime') == r))).join('')}</div>`;

const stringsView = V.overview;
V.overview = () => {
  // Reuse the existing date, sun and strings, arranged in two columns
  const box = document.createElement('div');
  box.innerHTML = stringsView();
  const part = s => box.querySelector(s)?.outerHTML || '';
  const t = today(), events = db.events.filter(e => e.date >= t).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time)).slice(0, 4);
  const nums = [[open().length, 'Open tasks'], [db.focus.filter(f => f.d == t).reduce((s, f) => s + f.m, 0), 'Focus minutes'], [db.tasks.filter(x => x.done == t).length, 'Done today']];
  return `<div class="dash"><div><div class="panel">${part('.big-date')}${part('.sky')}${part('.epi')}<label>One line about today${part('#line')}</label></div>
<div class="panel"><h2>Coming up</h2>${list('events', events)}</div></div>
<div><div class="nums">${nums.map(([n, l]) => `<div><b>${n}</b><span class="m">${l}</span></div>`).join('')}</div>${part('.neck')}
<div class="panel"><h2>Habits</h2>${part('.pills') || ''}${db.habits.length ? '' : `<p class="m">No habits yet.</p>${add('habits', 'Habit')}`}<button class="btn" data-a="closeday">Close the day</button></div></div></div>`;
};

const STARTS = ['Plan my day', 'Add revise DBMS tomorrow, high priority', 'What is overdue?', 'Move unfinished tasks to tomorrow'];
const sun = '<svg viewBox="0 0 32 32" width="30" height="30" fill="currentColor" aria-hidden="true"><path d="M6 20a10 10 0 0 1 20 0z"/><rect x="3" y="23" width="26" height="4"/></svg>';
const ask = (s) => `<button data-a="ask" data-id="${esc(s)}">${esc(s)}</button>`;
const bubble = m => {
  const lines = m.text.split('\n'), receipt = l => m.role == 'assistant' && /^((Added|Updated) (task|event|habit|note):|Skipped an action)/.test(l);
  return `<div class="msg ${m.role}">${(m.role == 'user' ? esc : md)(lines.filter(l => !receipt(l)).join('\n'))}${lines.filter(receipt).map(l => `<span class="did">${l.startsWith('Skipped') ? '!' : '✓'} ${esc(l)}</span>`).join('')}</div>`;
};

V.ai = () => {
  const talking = chat.length || planInfo || busy;
  return `<div class="chat${talking ? '' : ' empty'}">
<div class="thread" aria-live="polite">${talking ? chat.map(bubble).join('') : `<div class="hello"><h2>What shall we do today${db.name ? ', ' + esc(db.name) : ''}?</h2></div>`}
${planInfo ? `<div class="msg assistant">${planHtml()}</div>` : ''}${busy ? `<div class="msg assistant" aria-label="Thinking">${bones(3)}</div>` : ''}</div>
<div class="dock"><div class="compose"><textarea id="chat" rows="1" maxlength="2000" placeholder="Ask anything, or tell me a task" aria-label="Message the AI">${esc(draft)}</textarea><button class="btn pri" data-a="send" aria-label="Send">↑</button></div>
${talking ? '' : `<div class="chips"><button data-a="plan">Build a timed plan</button>${STARTS.map(ask).join('')}</div>
<p class="note">${count(open().length, 'open task')}, ${db.study_hours} study hours a day. It can add and update, never delete. Messages and titles go to Google Gemini.</p>`}</div></div>`;
};

A.ask = b => { draft = b.dataset.id; send(); return 1 };
redraw = () => { if (!$('#dlg').open && (document.activeElement?.id == 'chat' || !/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName))) render() };

const plainRender = render;
render = () => {
  const typing = document.activeElement?.id == 'chat';
  plainRender();
  document.body.classList.toggle('at-ai', location.hash == '#ai');
  $('#nav').querySelectorAll('a').forEach(a => { const k = a.dataset.a == 'search' ? 'search' : a.hash.slice(1); if (ICONS[k]) a.querySelector('i').innerHTML = icon(k) });
  const thread = $('.thread');
  if (thread) thread.scrollTop = thread.scrollHeight;
  if (typing) $('#chat')?.focus();
};
render();

// Tapping outside the menu closes it
document.addEventListener('click', e => { if (!e.target.closest('#side, #nav')) document.body.classList.remove('open') });

// Soft entrance when you move between pages
addEventListener('hashchange', () => { if (!matchMedia('(prefers-reduced-motion: reduce)').matches) $('#view').animate([{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 420, easing: 'cubic-bezier(.2,.8,.2,1)' }) });

// Phones: size the chat to the space actually visible, keyboard included
const fitChat = () => {
  const c = $('.chat');
  if (!c) return;
  c.style.height = '';
  if (innerWidth > 760) return;
  const vv = window.visualViewport;
  c.style.height = `${Math.max(260, (vv?.height || innerHeight) - c.getBoundingClientRect().top - scrollY - 8)}px`;
  const t = $('.thread');
  t.scrollTop = t.scrollHeight;
};
const unfitted = render;
render = () => { unfitted(); fitChat() };
(window.visualViewport || window).addEventListener('resize', fitChat);
render();

// ---------- motion ----------
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const fine = matchMedia('(pointer: fine)');
const EASE = 'cubic-bezier(.2,.8,.2,1)';

// 2. Skeleton handoff: placeholders while data loads, then the real page fades in over them
const bones = n => `<div class="bones" aria-busy="true" aria-label="Loading">${'<i></i>'.repeat(n)}</div>`;
let waiting = false;
const plain = render;
render = () => {
  plain();
  const wait = typeof session !== 'undefined' && !!session && !loaded;
  if (wait) $('#view').innerHTML = bones(6);
  else if (waiting && !calm.matches) [...$('#view').children].forEach((el, i) =>
    el.animate([{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], { duration: 450, delay: i * 70, easing: EASE, fill: 'backwards' }));
  waiting = wait;
};
const planText = planHtml;
planHtml = () => planInfo === 'loading' ? bones(3) : planText();

// 3. Origin-aware menu and dialogs: they grow out of whatever you pressed
let from = { x: 0, y: 0 };
addEventListener('pointerdown', e => { from = { x: e.clientX, y: e.clientY } }, true);
let wasOpen = false;
new MutationObserver(() => {
  const open = document.body.classList.contains('open');
  const panel = $('#nav')?.closest('aside') || $('#nav')?.parentElement;
  if (open && !wasOpen && panel && !calm.matches) {
    const at = `at ${from.x}px ${from.y}px`;
    panel.animate([{ transform: 'none', clipPath: `circle(0px ${at})` }, { transform: 'none', clipPath: `circle(150% ${at})` }], { duration: 480, easing: EASE });
  }
  wasOpen = open;
}).observe(document.body, { attributes: true, attributeFilter: ['class'] });
const dialog = $('#dlg');
if (dialog) new MutationObserver(() => {
  if (!dialog.open || calm.matches) return;
  const r = dialog.getBoundingClientRect();
  dialog.style.transformOrigin = `${from.x - r.left}px ${from.y - r.top}px`;
  dialog.animate([{ opacity: 0, transform: 'scale(.3)' }, { opacity: 1, transform: 'scale(1)' }], { duration: 320, easing: EASE });
}).observe(dialog, { attributes: true, attributeFilter: ['open'] });


render();

// ---------- notes: subjects, then pages, then an open book ----------
const inline = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
const prose = text => {
  let out = '', list = '';
  const close = () => { if (list) { out += `</${list}>`; list = '' } };
  for (const line of text.split('\n')) {
    const h = line.match(/^(#{1,3})\s+(.*)/), li = line.match(/^\s*(?:([-*])|\d+[.)])\s+(.*)/);
    if (li) {
      const tag = li[1] ? 'ul' : 'ol';
      if (list !== tag) { close(); list = tag; out += `<${tag}>` }
      out += `<li>${inline(li[2])}</li>`;
      continue;
    }
    close();
    if (h) out += `<h${h[1].length + 2}>${inline(h[2])}</h${h[1].length + 2}>`;
    else if (line.trim()) out += `<p>${inline(line)}</p>`;
  }
  close();
  return out;
};
md = body => {
  const p = String(body || '').replace(/\r/g, '').split(/```([\w+-]*)[ \t]*\n([\s\S]*?)(?:```|$)/);
  let h = '';
  for (let i = 0; i < p.length; i += 3) {
    if (p[i].trim()) h += `<div class="txt">${prose(p[i])}</div>`;
    if (i + 2 < p.length) h += `<div class="code"><small>${esc(p[i + 1] || 'code')}</small><pre>${paint(p[i + 2].replace(/\n$/, ''), p[i + 1])}</pre></div>`;
  }
  return h;
};

let book = null;
const subject = n => (n.tags || '').trim() || (String(n.title).includes(':') ? n.title.split(':')[0].trim() : 'General');
const heading = n => String(n.title).startsWith(subject(n) + ':') ? n.title.slice(subject(n).length + 1).trim() : n.title;
V.notes = () => {
  const books = {};
  db.notes.forEach(n => (books[subject(n)] ||= []).push(n));
  if (book && !books[book]) book = null;
  const tools = `<div class="tools"><button class="btn pri" data-a="write">New note</button>${book ? '' : '<button class="btn" data-a="journal">Today’s journal</button>'}</div>`;
  if (!book) return `<h1>Notes & Journal</h1>${tools}<div class="shelf">${Object.entries(books).map(([name, all]) => `<button class="volume" data-a="book" data-id="${esc(name)}"><b>${esc(name)}</b><small>${count(all.length, 'note')}</small></button>`).join('') || '<p class="m">No notes yet.</p>'}</div>`;
  return `<button class="btn" data-a="shelf">← All subjects</button><h1>${esc(book)}</h1>${tools}<div class="pages">${books[book].map(n => `<button class="page" data-a="read" data-id="${n.id}"><b>${esc(heading(n))}</b><small>${esc(String(n.body || '').replace(/[#*`>]/g, '').slice(0, 130))}</small></button>`).join('')}</div>`;
};
A.book = b => { book = b.dataset.id; render(); scrollTo(0, 0); return 1 };
A.shelf = () => { book = null; render(); return 1 };
A.write = () => { edit('notes', undefined, book ? { tags: book } : undefined); return 1 };
A.read = b => {
  const n = db.notes.find(x => x.id == b.dataset.id);
  show(`<article class="leaf"><small>${esc(subject(n))}</small><h2>${esc(heading(n))}</h2>${md(n.body)}</article><button class="btn pri" data-a="edit" data-c="notes" data-id="${n.id}">Edit</button> <button class="btn" data-a="close">Close</button>`);
  $('#dlg').classList.add('reader');
  $('#dlg').scrollTop = 0;
  return 1;
};
const openEditor = edit;
edit = (...args) => { $('#dlg').classList.remove('reader'); openEditor(...args) };
$('#dlg').addEventListener('close', () => $('#dlg').classList.remove('reader'));
render();

// ---------- right click or long press: quick actions ----------
let menu, hold, held = false;
const closeMenu = () => { menu?.remove(); menu = null };
const itemAt = el => {
  const card = el.closest?.('.row, .page, .str');
  if (!card) return;
  if (card.matches('.page')) return { c: 'notes', id: card.dataset.id, card };
  const tag = card.querySelector('[data-c][data-id]');
  return tag && tag.dataset.c !== 'areas' ? { c: tag.dataset.c, id: tag.dataset.id, card } : undefined;
};
const openMenu = (item, x, y) => {
  closeMenu();
  menu = document.createElement('div');
  menu.className = 'quick';
  menu.setAttribute('role', 'menu');
  const add = (label, act) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.onclick = e => { e.stopPropagation(); act(b) };
    menu.append(b);
  };
  if (item.c === 'notes') add('Open', () => { closeMenu(); A.read({ dataset: { id: item.id } }) });
  add('Edit', () => { closeMenu(); edit(item.c, +item.id) });
  add('Delete', b => {
    if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Confirm delete'; return }
    closeMenu();
    db[item.c] = db[item.c].filter(v => v.id != item.id);
    if ($('#dlg').open) $('#dlg').close();
    save(); render(); toast('Deleted');
  });
  (item.card.closest('dialog') || document.body).append(menu);
  const left = Math.min(x, innerWidth - menu.offsetWidth - 8), top = Math.min(y, innerHeight - menu.offsetHeight - 8);
  Object.assign(menu.style, { left: `${left}px`, top: `${top}px`, transformOrigin: `${x - left}px ${y - top}px` });
};
addEventListener('contextmenu', e => {
  const item = itemAt(e.target);
  if (!item) return;
  e.preventDefault();
  openMenu(item, e.clientX, e.clientY);
});
addEventListener('pointerdown', e => {
  held = false;
  if (menu && !menu.contains(e.target)) closeMenu();
  const item = e.pointerType === 'touch' && itemAt(e.target);
  if (!item) return;
  const { clientX: x, clientY: y } = e;
  hold = { x, y, t: setTimeout(() => { held = true; openMenu(item, x, y) }, 500) };
});
const letGo = () => { clearTimeout(hold?.t); hold = null };
addEventListener('pointermove', e => { if (hold && Math.hypot(e.clientX - hold.x, e.clientY - hold.y) > 10) letGo() });
['pointerup', 'pointercancel'].forEach(type => addEventListener(type, letGo));
// the tap that ends a long press must not also open the item
addEventListener('click', e => { if (held && !menu?.contains(e.target)) { e.preventDefault(); e.stopPropagation() } held = false }, true);
addEventListener('keydown', e => { if (e.key === 'Escape') closeMenu() });
addEventListener('hashchange', closeMenu);
addEventListener('scroll', closeMenu, true);

// ---------- home: a fresh line each visit, and today's temperature ----------
const LINES = [
  'Begin badly if you must. Begin.', 'One honest hour outweighs a perfect plan.', 'The page stays blank only until you touch it.',
  'Small, again. That is how walls get built.', 'You don’t need the mood. You need the first minute.', 'Finish one thing and let the room get quieter.',
  'A string only sings once it is pulled.', 'Tomorrow is built out of what you don’t postpone.', 'Slow is still a direction.',
  'Do it before the doubt wakes up.',
];
const pickLine = () => {
  let i = Math.floor(Math.random() * LINES.length);
  try { if (i == localStorage.getItem('df-line')) i = (i + 1) % LINES.length; localStorage.setItem('df-line', i) } catch {}
  return LINES[i];
};
const line = pickLine();
let temp = null;
const home = V.overview;
V.overview = () => {
  const box = document.createElement('div');
  box.innerHTML = home();
  box.querySelector('#line')?.closest('label').remove();
  const epi = box.querySelector('.epi');
  if (epi) epi.textContent = line;
  box.querySelector('.big-date')?.insertAdjacentHTML('beforeend', `<em class="temp">${temp ?? ''}</em>`);
  if (!db.events.some(e => e.date >= today())) [...box.querySelectorAll('.panel')].find(p => p.querySelector('h2')?.textContent === 'Coming up')?.remove();
  if ('Notification' in window && Notification.permission === 'default') epi?.insertAdjacentHTML('afterend', '<button class="btn" data-a="remind">Turn on reminders</button>');
  return box.innerHTML;
};
navigator.geolocation?.getCurrentPosition(async ({ coords }) => {
  try {
    const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${coords.latitude.toFixed(2)}&longitude=${coords.longitude.toFixed(2)}&current=temperature_2m`);
    temp = `${Math.round((await r.json()).current.temperature_2m)}°C`;
    const el = $('.temp');
    if (el) el.textContent = temp;
  } catch {}
}, () => {}, { maximumAge: 18e5, timeout: 8000 });

// ---------- tasks: one quick bar, then Missed, Today, Later, Someday, Done ----------
V.tasks = () => {
  const t = today(), rank = { High: 0, Normal: 1, Low: 2 };
  const sort = a => a.sort((x, y) => (x.due || '9').localeCompare(y.due || '9') || (rank[x.priority] ?? 1) - (rank[y.priority] ?? 1));
  const todo = db.tasks.filter(x => !x.done), done = db.tasks.filter(x => x.done).sort((x, y) => String(y.done).localeCompare(String(x.done)));
  const groups = [['Missed', todo.filter(x => x.due && x.due < t)], ['Today', todo.filter(x => x.due === t)], ['Later', todo.filter(x => x.due > t)], ['No date', todo.filter(x => !x.due)]];
  return `<h1>Tasks</h1><div class="quickadd"><input id="new-task" placeholder="What needs doing?" aria-label="New task" maxlength="200"><input id="new-due" type="date" value="${t}" aria-label="Due date"><button class="btn pri" data-a="quickadd">Add</button></div>
${groups.filter(([, a]) => a.length).map(([name, a]) => `<h2 class="tgroup ${name === 'Missed' ? 'missed' : ''}">${name} <small>${a.length}</small></h2>${list('tasks', sort(a))}`).join('') || '<p class="m">Nothing pending.</p>'}
${done.length ? `<details class="donebox"><summary>Completed (${done.length})</summary>${list('tasks', done)}</details>` : ''}`;
};
A.quickadd = () => {
  const title = $('#new-task').value.trim();
  if (!title) { $('#new-task').focus(); return 1 }
  db.tasks.push({ id: Date.now(), title, due: $('#new-due').value });
  save(); render(); $('#new-task').focus();
  return 1;
};
addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'new-task') A.quickadd() });

// ---------- tap for details; hold or right click for edit and delete ----------
const details = (c, id) => {
  const x = db[c].find(v => v.id == id);
  if (!x) return;
  const facts = [['Due', x.due], ['Date', x.date], ['Time', x.time], ['Priority', x.priority], ['Status', x.done ? 'Done' : x.status], ['Repeats', x.repeat], ['Project', x.project], ['Goal', x.goal], ['Area', x.area], ['Tags', x.tags]].filter(([, v]) => v && v !== 'Never');
  show(`<h2>${esc(x.title)}</h2>${x.about ? md(x.about) : ''}${x.steps ? `<ul>${x.steps.split('\n').filter(Boolean).map(v => `<li>${esc(v)}</li>`).join('')}</ul>` : ''}<dl class="facts">${facts.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('')}</dl><button class="btn pri" data-a="edit" data-c="${c}" data-id="${x.id}">Edit</button> <button class="btn" data-a="close">Close</button>`);
};
addEventListener('click', e => {
  if (held || e.target.closest('.quick, #dlg')) return;
  const title = e.target.closest('.neck .t'), row = !e.target.closest('button, input, select, a') && e.target.closest('.row');
  const item = title ? title.dataset : row && itemAt(row);
  if (!item || !db[item.c]) return;
  e.preventDefault(); e.stopPropagation();
  details(item.c, item.id);
}, true);
addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches?.('#view .row')) e.target.click() });

// ---------- reminders (while DayForge is open or in the background) ----------
navigator.serviceWorker?.register('/sw.js').catch(() => {});
const notify = async (key, title, body) => {
  try {
    if (localStorage.getItem(key)) return;
    localStorage.setItem(key, '1');
    const sw = await navigator.serviceWorker?.getRegistration();
    sw ? sw.showNotification(title, { body, icon: '/icon-192.png', tag: key }) : new Notification(title, { body });
  } catch {}
};
const remind = () => {
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  const now = new Date(), t = today(), pending = db.tasks.filter(x => !x.done && x.due && x.due <= t);
  db.events.filter(e => e.date === t && e.time).forEach(e => {
    const mins = (new Date(`${t}T${e.time}`) - now) / 60000;
    if (mins > 0 && mins <= 10) notify(`df-event-${e.id}-${t}-soon`, e.title, `At ${e.time}`);
    if (mins <= 0 && mins > -30) notify(`df-event-${e.id}-${t}-${e.time}`, `Reminder: ${e.title}`, `It’s ${e.time}`);
  });
  if (pending.length && now.getHours() >= 9) notify(`df-morning-${t}`, `${count(pending.length, 'task')} waiting`, pending[0].title);
  if (pending.length && now.getHours() >= 19) notify(`df-evening-${t}`, 'Still open today', pending.map(x => x.title).slice(0, 3).join(', '));
};
A.remind = () => { Notification.requestPermission().then(() => { render(); remind() }); return 1 };
setInterval(remind, 15000);
addEventListener('visibilitychange', remind);

const beforeFocus = render;
render = () => { beforeFocus(); document.querySelectorAll('#view .row').forEach(r => { r.tabIndex = 0 }) };
render();

// ---------- a short form: essentials first, the rest folded away ----------
const KEEP = { tasks: ['title', 'due', 'priority'], goals: ['title', 'due', 'progress'], projects: ['title', 'status', 'due'], habits: ['title', 'routine'], events: ['title', 'date', 'time'], notes: ['title', 'body', 'tags'], areas: ['title'] };
const fullEditor = edit;
edit = (c, id, preset) => {
  fullEditor(c, id, preset);
  const form = $('#dlg #f');
  if (!form || !KEEP[c]) return;
  form.classList.add('short');
  const extra = [...form.querySelectorAll('[name]')].filter(el => !KEEP[c].includes(el.name)).map(el => el.closest('label')).filter(Boolean);
  if (!extra.length) return;
  const more = document.createElement('details');
  more.innerHTML = '<summary>More options</summary>';
  more.append(...extra);
  form.querySelector('.btn.pri').before(more);
};

// ---------- no sound ----------
tone = () => {};
const soundHome = V.overview;
V.overview = () => soundHome().replace(/<button class="hear"[^>]*>[^<]*<\/button>/, '');
render();

// ---------- Compass: areas, goals, projects and habits on one page ----------
P.find(p => p[0] === 'life')[1] = 'Compass';
const TABS = { life: 'Areas', goals: 'Goals', projects: 'Projects', habits: 'Habits' };
const parts = { life: V.life, goals: V.goals, projects: V.projects, habits: V.habits };
let tab = 'life';
V.life = () => `<h1>Compass</h1><div class="tabs">${Object.entries(TABS).map(([k, name]) => `<button class="${k === tab ? 'on' : ''}" data-a="tab" data-id="${k}">${name}</button>`).join('')}</div>${parts[tab]().replace(/<h1>.*?<\/h1>/, '')}`;
A.tab = b => { tab = b.dataset.id; render(); return 1 };

// one planning button instead of two
STARTS.splice(STARTS.indexOf('Plan my day'), 1);
const twoPlans = V.ai;
V.ai = () => twoPlans().replace('>Build a timed plan<', '>Plan my day<');

// ---------- a soft light that follows the cursor ----------
addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse') return;
  const el = e.target.closest?.('#nav a, .row, .volume, .page, .areas .card, .nums div, .quick button');
  if (!el) return;
  const r = el.getBoundingClientRect();
  el.style.setProperty('--mx', `${e.clientX - r.left}px`);
  el.style.setProperty('--my', `${e.clientY - r.top}px`);
});
render();

// ---------- a dotted clock in place of the sun arc ----------
const at = (r, turn) => [100 + r * Math.sin(turn * 2 * Math.PI), 100 - r * Math.cos(turn * 2 * Math.PI)].map(n => n.toFixed(1));
const face = Array.from({ length: 60 }, (_, i) => { const [x, y] = at(92, i / 60); return `<circle cx="${x}" cy="${y}" r="${i % 5 ? 1.1 : 2.8}" opacity="${i % 5 ? .4 : 1}"/>` }).join('');
const hand = (id, length, size) => `<line id="${id}" x1="100" y1="100" x2="100" y2="${100 - length}" stroke="currentColor" stroke-width="${size}" stroke-linecap="round" stroke-dasharray="0 ${size * 1.45}"/>`;
const clockFace = `<svg class="dial" viewBox="0 0 200 200" role="img" aria-label="Clock"><g fill="currentColor">${face}</g>${hand('hh', 45, 7)}${hand('mh', 68, 5)}<circle id="sh" r="4" fill="currentColor"/><circle cx="100" cy="100" r="6" fill="currentColor"/></svg>`;
const tickClock = () => {
  if (!$('#hh')) return;
  const d = new Date(), sec = d.getSeconds() / 60, min = (d.getMinutes() + sec) / 60, hour = (d.getHours() % 12 + min) / 12;
  $('#hh').setAttribute('transform', `rotate(${hour * 360} 100 100)`);
  $('#mh').setAttribute('transform', `rotate(${min * 360} 100 100)`);
  const [x, y] = at(80, sec);
  $('#sh').setAttribute('cx', x);
  $('#sh').setAttribute('cy', y);
};
setInterval(tickClock, 1000);
const arcHome = V.overview;
V.overview = () => {
  const box = document.createElement('div');
  box.innerHTML = arcHome();
  const sky = box.querySelector('.sky');
  if (sky) { sky.closest('.panel')?.classList.add('timecard'); sky.outerHTML = clockFace }
  return box.innerHTML;
};

// ---------- hide empty sections ----------
const EMPTY = '<p class="m">Nothing here yet. Add your first one.</p>';
['habits', 'goals', 'projects'].forEach(k => {
  const full = parts[k];
  parts[k] = V[k] = () => {
    const box = document.createElement('div');
    box.innerHTML = full();
    box.querySelectorAll('h2').forEach(h => {
      const next = h.nextElementSibling;
      if (next?.outerHTML !== EMPTY) return;
      const section = h.parentElement.tagName === 'SECTION' && h.parentElement;
      if (section) section.remove(); else { next.remove(); h.remove() }
    });
    return box.innerHTML + (db[k].length ? '' : `<p class="m">No ${k} yet.</p>`);
  };
});

// ---------- a pencil on every row ----------
const bareRow = row;
row = (c, x) => bareRow(c, x).replace(/<\/div>$/, `<button class="pencil" data-a="edit" data-c="${c}" data-id="${x.id}" aria-label="Edit ${esc(x.title)}">✎</button></div>`);
const clocked = render;
render = () => { clocked(); tickClock() };
render();

// ---------- missed reminders wait inside the app until you acknowledge them ----------
const seenKey = e => `df-seen-${e.id}-${e.date}-${e.time}`;
const isSeen = e => { try { return !!localStorage.getItem(seenKey(e)) } catch { return false } };
const waitingReminders = () => {
  const now = Date.now();
  return db.events.filter(e => {
    if (!e.date || !e.time || isSeen(e)) return false;
    const age = now - new Date(`${e.date}T${e.time.slice(0, 5)}`);
    return age >= 0 && age < 7 * 864e5;
  }).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time));
};
const showReminders = () => {
  const view = $('#view'), due = location.hash === '#ai' ? [] : waitingReminders();
  const html = due.map(e => `<div class="alarm"><div><b>${esc(e.title)}</b><small>${e.date === today() ? 'Today' : esc(e.date)} at ${esc(e.time.slice(0, 5))}</small></div><button class="btn pri" data-a="seen" data-id="${e.id}">Got it</button></div>`).join('');
  let box = $('#view .alarms');
  if (!html) { box?.remove(); return }
  if (!box) { box = document.createElement('div'); box.className = 'alarms'; box.setAttribute('role', 'status'); view.prepend(box) }
  if (box.innerHTML !== html) box.innerHTML = html;
};
A.seen = b => {
  const e = db.events.find(v => v.id == b.dataset.id);
  try { if (e) localStorage.setItem(seenKey(e), '1') } catch {}
  showReminders();
  return 1;
};
const beforeAlarms = render;
render = () => { beforeAlarms(); showReminders() };
setInterval(showReminders, 15000);
render();

// ---------- focus: a title, real start and end times, history, and a finish alert ----------
let focusTitle = '', startedAt = null, endsAt = null;
const hm = d => `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
const timing = () => run ? `Started ${hm(startedAt)} · ends ${hm(endsAt)}` : startedAt ? `Paused · started ${hm(startedAt)}` : `${len} minute session`;
const finishFocus = () => {
  clearInterval(run); run = null;
  const end = new Date(), name = (focusTitle.trim() || focusTask || 'Focus session').slice(0, 80);
  // times travel inside the session name, so they sync without a database change
  if (len != 5 && len != 15) db.focus.push({ d: today(), m: len, t: `${name} [${hm(startedAt)}-${hm(end)}]` });
  if ('Notification' in window && Notification.permission === 'granted') notify(`df-focus-${end.getTime()}`, 'Focus session complete', `${name} · ${len} min`);
  startedAt = null; focusTitle = ''; left = len * 60; document.title = 'DayForge';
  save(); render(); toast(`${name}: session complete`);
};
A.run = () => {
  if (run) { clearInterval(run); run = null; return }
  if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission();
  startedAt ||= new Date();
  endsAt = new Date(Date.now() + left * 1000);
  run = setInterval(() => {
    left = Math.max(0, Math.round((endsAt - Date.now()) / 1000));
    if ($('#clk')) $('#clk').textContent = clock();
    document.title = `${clock()} DayForge`;
    if (!left) finishFocus();
  }, 250);
};
const setLength = A.len;
A.len = b => { startedAt = null; setLength(b) };
document.addEventListener('input', e => { if (e.target.id === 'ftitle') focusTitle = e.target.value });
const oldFocus = V.focus;
V.focus = () => {
  const rows = [...db.focus].reverse().slice(0, 30).map(f => {
    const m = String(f.t || 'Focus session').match(/^(.*?)(?: \[(\d\d:\d\d)-(\d\d:\d\d)\])?$/s);
    return `<div class="row hist"><div><b>${esc(m[1])}</b><small>${esc(f.d)}${m[2] ? ` · ${m[2]} to ${m[3]}` : ''}</small></div><strong>${f.m} min</strong></div>`;
  }).join('');
  const mins = db.focus.filter(f => f.d === today()).reduce((sum, f) => sum + Number(f.m || 0), 0);
  return oldFocus().split('<h2>History</h2>')[0]
    .replace('<div class="timer">', `<div class="timer"><input id="ftitle" maxlength="80" placeholder="What are you focusing on?" aria-label="Session title" value="${esc(focusTitle)}">`)
    .replace('</output>', `</output><p class="timing">${timing()}</p>`)
    + `<h2 class="tgroup">History <small>${mins} min today</small></h2>${rows || '<p class="m">Finish a session to see it here.</p>'}`;
};
render();
