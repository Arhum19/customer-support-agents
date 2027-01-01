// The staff screen: every chat, live, with the reasons behind the AI's decisions.
import { api, clock, drawMessages, el, ring, setUpTheme, sourceName } from './common.js';

const $ = (id) => document.getElementById(id);
const STATUS = { waiting: 'Needs a person', ai: 'AI', human: 'With staff', closed: 'Closed' };
const FILTERS = { all: 'All', waiting: 'Waiting', ai: 'AI', human: 'Staff', closed: 'Closed' };
const QUICK = ['Thank you for waiting. I am looking into this now.', 'I am sorry about this. Let me check your order.', 'Is there anything else I can help with?'];
const STEPS = {
  check: 'Safety check', plan: 'Orchestrator planned the work', emotion: 'Emotion agent read the mood',
  knowledge: 'Knowledge agent searched the policies', orders: 'Order tool looked up orders',
  reply: 'Reply agent wrote an answer', review: 'Reviewer agent checked it',
};

let token = sessionStorage.getItem('staff');
let chats = [];
let filter = 'all';
let chosen = null; // id of the open chat
let open = null; // its full content

const level = (risk) => (risk >= 60 ? 'high' : risk >= 30 ? 'medium' : 'low');
let known = null; // chats already on screen, so only new ones are animated

function showDesk(signedIn) {
  $('gate').hidden = signedIn;
  $('desk').hidden = !signedIn;
  if (!signedIn) $('password').focus();
}

function signOut() {
  token = chosen = open = null;
  chats = [];
  sessionStorage.removeItem('staff');
  drawChat();
  showDesk(false);
}

async function staffApi(method, path, body) {
  try {
    return await api(method, `/staff/conversations${path}`, { token, body });
  } catch (error) {
    if (error.status === 401) signOut();
    throw error;
  }
}

// ---- list ----
function drawStats() {
  const count = (status) => (status === 'all' ? chats.length : chats.filter((c) => c.status === status).length);
  if (!$('stats').children.length) {
    $('stats').append(...Object.entries(FILTERS).map(([key, label]) => el('button', {
      class: 'stat', type: 'button', 'data-filter': key, 'aria-label': label, onclick: () => { filter = key; drawList(); },
    }, el('b', {}, '0'), el('span', {}, label))));
  }
  for (const button of $('stats').children) {
    const key = button.dataset.filter;
    button.firstChild.textContent = count(key);
    button.title = `${FILTERS[key]}: ${count(key)}`;
    button.setAttribute('aria-pressed', key === filter);
    button.classList.toggle('hot', key === 'waiting' && count(key) > 0);
  }
  document.title = count('waiting') ? `(${count('waiting')}) ShopNest support desk` : 'ShopNest support desk';
}

function drawList() {
  drawStats();
  const words = $('search').value.trim().toLowerCase();
  const shown = chats.filter((c) => (filter === 'all' || c.status === filter)
    && `${c.customer} ${c.last_text} ${c.reasons.join(' ')}`.toLowerCase().includes(words));
  const focused = document.activeElement?.dataset?.chat;
  $('list').replaceChildren(...(shown.length ? shown.map((c) => el('button', {
    class: `item${known && !known.has(c.id) ? ' fresh' : ''}`, type: 'button', 'data-chat': c.id, 'aria-current': c.id === chosen, onclick: () => choose(c.id),
  }, ring(c.risk), el('strong', {}, c.customer), el('time', { datetime: c.updated_at }, clock(c.updated_at)),
  el('p', {}, c.last_text), el('span', { class: `tag ${c.status}` }, STATUS[c.status]))) : [
    el('p', { class: 'empty' }, chats.length ? 'No chats match.' : 'No chats yet. They appear here as soon as a customer writes.')]));
  if (chats.length) known = new Set(chats.map((c) => c.id));
  if (focused) $('list').querySelector(`[data-chat="${CSS.escape(focused)}"]`)?.focus();
}

// ---- open chat ----
function drawChat() {
  for (const part of ['head', 'log', 'form']) $(part).hidden = !open;
  $('nothing').hidden = Boolean(open);
  $('desk').classList.toggle('reading', Boolean(chosen));
  if (!open) { $('info').replaceChildren(el('p', { class: 'empty' }, 'Risk, mood, agent steps and orders appear here.')); return; }

  $('name').textContent = open.customer;
  $('about').replaceChildren(el('span', { class: `tag ${open.status}` }, STATUS[open.status]), `${open.messages.length} messages`);
  $('takeover').hidden = !['ai', 'waiting'].includes(open.status);
  $('close').hidden = open.status === 'closed';
  const canWrite = ['waiting', 'human'].includes(open.status);
  $('text').disabled = $('send').disabled = !canWrite;
  $('text').placeholder = { ai: 'The AI is handling this chat. Take over to reply.', closed: 'This chat is closed.' }[open.status] ?? 'Write a reply';
  $('quick').hidden = !canWrite;
  drawMessages($('log'), open.messages, 'staff');
  drawInfo();
}

let lastShown = null;
function drawInfo() {
  const signature = `${open.id}|${open.updated_at}|${open.status}`;
  if ($('info').dataset.signature === signature) return;
  $('info').dataset.signature = signature;
  const shownChat = lastShown ?? ' ';
  lastShown = open.id;
  const work = open.messages.map((m) => m.details.work).filter(Boolean).at(-1);
  const sources = open.messages.at(-1)?.details.sources ?? [];
  const anger = el('div', { class: `anger${open.anger >= 4 ? ' hot' : ''}`, role: 'img', 'aria-label': `Anger ${open.anger} of 5` },
    ...[1, 2, 3, 4, 5].map((n) => el('i', { class: n <= open.anger && open.anger > 1 ? 'on' : null })));
  const section = (title, node) => el('section', {}, el('h3', {}, title), node);
  $('info').replaceChildren(
    el('div', { class: 'score' }, ring(open.risk, { big: true, from: signature.startsWith(shownChat) ? open.risk : 0 }), el('div', {},
      el('strong', {}, { low: 'Low risk', medium: 'Medium risk', high: 'High risk' }[level(open.risk)]),
      el('p', {}, `Customer seems ${open.emotion}`), anger)),
    open.reasons.length ? section('Why this score', el('ul', { class: 'plain' }, ...open.reasons.map((r) => el('li', {}, r[0].toUpperCase() + r.slice(1))))) : '',
    work ? section(`What the agents did (${work.seconds} s)`, el('ol', { class: 'steps' },
      ...[...work.steps.map((s) => [STEPS[s] ?? s]), work.risk >= 60 ? ['Passed to a person', 'handoff'] : ['Answer sent']]
        .map(([text, kind], i) => { const li = el('li', { class: kind }, text); li.style.setProperty('--n', i); return li; }))) : '',
    sources.length ? section('Policy used', el('ul', { class: 'plain' }, ...sources.map((s) => el('li', {}, sourceName(s))))) : '',
    section('Orders', el('ul', { class: 'plain' }, ...open.orders.map((o) => el('li', {}, `${o.item}, Rs. ${o.price_rs.toLocaleString()}`, el('small', {}, `${o.order_id}: ${o.status}`))))),
  );
}

async function choose(id) {
  if (id !== chosen) { $('text').value = ''; $('log').dataset.count = 0; $('log').dataset.signature = ''; fail(null); }
  chosen = id;
  drawList();
  await refreshChat();
}

function fail(error) {
  $('error').hidden = !error;
  $('error').textContent = error?.message ?? '';
}

async function refreshChat() {
  const id = chosen;
  if (!id) return;
  const latest = await staffApi('GET', `/${id}`).catch((error) => { fail(error); return null; });
  if (latest && id === chosen) { open = latest; drawChat(); }
}

async function refresh() {
  if (!token || document.hidden) return;
  try {
    const latest = await staffApi('GET', '');
    if (JSON.stringify(latest) !== JSON.stringify(chats)) { chats = latest; drawList(); }
  } catch { return; } // the next refresh tries again; a lost sign-in is handled in staffApi
  await refreshChat();
}

async function act(path, body) {
  try {
    open = await staffApi('POST', `/${chosen}${path}`, body);
    fail(null);
    drawChat();
    $('log').scrollTop = $('log').scrollHeight;
    await refresh();
    return true;
  } catch (error) { fail(error); return false; }
}

// ---- events ----
$('login').onsubmit = async (event) => {
  event.preventDefault();
  try {
    token = (await api('POST', '/staff/login', { body: { password: $('password').value } })).token;
    sessionStorage.setItem('staff', token);
    $('password').value = '';
    $('login-error').hidden = true;
    showDesk(true);
    drawList();
    refresh();
  } catch (error) { $('login-error').hidden = false; $('login-error').textContent = error.message; }
};
$('logout').onclick = signOut;
$('search').oninput = drawList;
$('back').onclick = () => { details(false); chosen = open = null; drawChat(); drawList(); };
$('takeover').onclick = async () => { if (await act('/takeover')) $('text').focus(); };
$('close').onclick = () => act('/close');
$('form').onsubmit = async (event) => {
  event.preventDefault();
  const text = $('text').value.trim();
  if (!text || $('send').disabled) return;
  $('send').disabled = true;
  if (await act('/reply', { text })) $('text').value = '';
  else $('send').disabled = false;
};
$('text').onkeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); $('form').requestSubmit(); }
};
$('quick').append(...QUICK.map((text) => el('button', { class: 'btn tiny', type: 'button', onclick: () => { $('text').value = text; $('text').focus(); } }, text)));

function details(show) {
  $('desk').classList.toggle('details', show);
  $('details').setAttribute('aria-expanded', show);
}
$('details').onclick = () => details(!$('desk').classList.contains('details'));
$('log').addEventListener('click', () => details(false));
document.addEventListener('keydown', (event) => { if (event.key === 'Escape') details(false); });
setUpTheme($('theme'));

drawChat();
showDesk(Boolean(token));
if (token) { drawList(); refresh(); }
setInterval(refresh, 3000);
