// Shared by the store page and the admin screen.

/** Call the API. Throws an Error with a message people can read, and the HTTP status. */
export async function api(method, path, { token, body } = {}) {
  let response;
  try {
    response = await fetch(path, {
      method,
      headers: { ...(token && { Authorization: `Bearer ${token}` }), ...(body && { 'Content-Type': 'application/json' }) },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw Object.assign(new Error('Support is not reachable right now. Please try again.'), { status: 0 });
  }
  const data = await response.json().catch(() => ({}));
  if (response.ok) return data;
  const message = typeof data.detail === 'string' ? data.detail : 'That message could not be sent. Please check it and try again.';
  throw Object.assign(new Error(message), { status: response.status });
}

/** Build an element. Text always goes in as text, so a message can never become part of the page's code. */
export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
    else if (value !== null && value !== undefined && value !== false) node.setAttribute(name, value === true ? '' : value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  use.setAttribute('href', `/static/icons.svg#${name}`);
  svg.append(use);
  return svg;
}

/** The time for today, the date for older messages. */
export function clock(iso) {
  const when = new Date(iso);
  return when.toDateString() === new Date().toDateString()
    ? when.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
    : when.toLocaleDateString([], { day: 'numeric', month: 'short' });
}

/** "returns/return_window" -> "Return window" */
export function sourceName(id) {
  const words = id.split('/').pop().replaceAll('_', ' ');
  return words[0].toUpperCase() + words.slice(1);
}

const TEAM = ['ai', 'person'];
const FACES = { ai: 'spark', person: 'person', customer: 'person' };

export const face = (sender) => el('span', { class: `face ${sender}`, 'aria-hidden': 'true' }, icon(FACES[sender]));

/** view: "customer" (shop) or "staff" (support desk). Your own side is always on the right:
 *  the customer in the shop, and the AI together with staff on the support desk. */
export function messageNode(message, view) {
  const { sender } = message;
  if (sender === 'system') return el('div', { class: 'msg system' }, el('div', { class: 'bubble' }, message.text));
  const mine = view === 'customer' ? sender === 'customer' : TEAM.includes(sender);
  const name = { ai: 'AI assistant', person: view === 'staff' ? 'You' : 'Support team', customer: view === 'customer' ? 'You' : 'Customer' }[sender];
  return el('div', { class: `msg ${sender}${mine ? ' mine' : ''}` },
    face(sender),
    el('div', { class: 'bubble' }, message.text),
    el('div', { class: 'meta' },
      el('span', {}, message.created_at ? `${name}, ${clock(message.created_at)}` : name),
      ...(message.details?.sources ?? []).map((s) => el('span', { class: 'source' }, icon('doc'), sourceName(s)))));
}

export const typingNode = () => el('div', { class: 'msg ai' }, face('ai'),
  el('div', { class: 'bubble typing', role: 'status', 'aria-label': 'The assistant is typing' }, el('i'), el('i'), el('i')));

/** Draw messages again only when something changed, and scroll down only if the reader was at the bottom. */
export function drawMessages(log, messages, view, extra = []) {
  const signature = `${messages.length}|${messages.at(-1)?.created_at}|${extra.length}`;
  if (log.dataset.signature === signature) return;
  const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 96;
  const known = Number(log.dataset.count ?? 0);
  log.dataset.signature = signature;
  log.dataset.count = messages.length;
  log.replaceChildren(...messages.map((m, i) => {
    const node = messageNode(m, view);
    if (known && i >= known) node.classList.add('fresh');
    return node;
  }), ...extra);
  if (atBottom || !known) log.scrollTop = log.scrollHeight;
}

/** The risk ring. It counts from its last value, so a change is easy to notice. */
export function ring(value, { big = false, from = value } = {}) {
  const node = el('span', { class: `risk${big ? ' big' : ''}`, role: 'img', 'aria-label': `Risk score ${value} of 100` });
  setRing(node, from);
  if (from !== value) requestAnimationFrame(() => requestAnimationFrame(() => setRing(node, value)));
  return node;
}
export function setRing(node, value) {
  node.textContent = value;
  node.style.setProperty('--value', value);
  node.classList.toggle('high', value >= 60);
  node.classList.toggle('medium', value >= 30 && value < 60);
}

/** The light and dark switch, on both pages. */
export function setUpTheme(button) {
  const root = document.documentElement;
  const show = () => button.setAttribute('aria-checked', root.dataset.theme === 'dark');
  button.append(icon('sun'), icon('moon'));
  button.onclick = () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch { /* storage may be blocked */ }
    show();
  };
  show();
}
