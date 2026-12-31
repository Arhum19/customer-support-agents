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

const NAMES = { ai: 'AI assistant', person: 'Support team', customer: 'Customer' };

/** mine: whose messages sit on the right ("customer" in the shop, "person" in the admin screen) */
export function messageNode(message, mine) {
  const sources = message.details.sources ?? [];
  const isMine = message.sender === mine;
  return el('div', { class: `msg ${message.sender}${isMine ? ' mine' : ''}` },
    el('div', { class: 'bubble' }, message.text),
    message.sender !== 'system' && el('div', { class: 'meta' },
      el('span', {}, `${isMine ? 'You' : NAMES[message.sender]}, ${clock(message.created_at)}`),
      ...sources.map((s) => el('span', { class: 'source' }, icon('doc'), sourceName(s)))));
}

/** Draw messages again only when something changed, and scroll down only if the reader was at the bottom. */
export function drawMessages(log, messages, mine, extra = []) {
  const signature = `${messages.length}|${messages.at(-1)?.created_at}|${extra.length}`;
  if (log.dataset.signature === signature) return;
  const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 80;
  const known = Number(log.dataset.count ?? 0);
  log.dataset.signature = signature;
  log.dataset.count = messages.length;
  const nodes = messages.map((m) => messageNode(m, mine));
  nodes.slice(0, known).forEach((n) => { n.style.animation = 'none'; });
  log.replaceChildren(...nodes, ...extra);
  if (atBottom || !known) log.scrollTop = log.scrollHeight;
}
