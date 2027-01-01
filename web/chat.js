// The customer's chat on the store page.
import { api, drawMessages, el, icon, messageNode } from './common.js';
import { startThinking } from './thinking.js';

const $ = (id) => document.getElementById(id);
const START = ['Where is my order?', 'How do I return something?', 'How long does delivery take?'];
const STATUS = {
  ai: 'AI assistant, replies in seconds',
  waiting: 'Asking a person to join',
  human: 'You are talking to a person',
  closed: 'This chat is closed',
};
const greeting = { sender: 'ai', text: 'Hi 👋 Ask me about delivery, returns, payments or your orders. You can switch to a person at any time.', details: {}, created_at: new Date().toISOString() };

// The browser tab remembers the chat, so a page reload does not lose it.
const saved = JSON.parse(sessionStorage.getItem('chat') ?? '{}');
let { customer, token, id } = saved;
let conversation = null;
let waitingFor = null; // the message being sent, shown at once
let seen = 0;
let queue = []; // messages written while an earlier one is still being answered
let thinking = null; // the "Pondering…" bubble of the message being answered
let turn = 0; // goes up when the chat changes, so a late answer to an old chat is ignored
const MAX_QUEUE = 5;

const written = () => (conversation?.messages ?? []).filter((m) => m.sender === 'customer').length;
const newMessage = (text) => ({ sender: 'customer', text, details: {}, created_at: new Date().toISOString() });

function remember() { sessionStorage.setItem('chat', JSON.stringify({ customer, token, id })); }
function isOpen() { return !$('chat').hidden; }

function draw() {
  const status = conversation?.status ?? 'ai';
  const messages = [greeting, ...(conversation?.messages ?? [])];
  if (waitingFor && written() <= waitingFor.before) messages.push(waitingFor);
  const after = waitingFor && status === 'ai' ? [thinking.node] : [];
  queue.forEach((message, i) => {
    const node = messageNode(message, 'customer');
    node.classList.add('queued');
    node.querySelector('.meta').textContent = i ? `Waiting, number ${i + 1} in line` : 'Waiting, next in line';
    after.push(node);
  });
  drawMessages($('log'), messages, 'customer', after);

  const person = status === 'human' || status === 'waiting';
  $('status').textContent = STATUS[status];
  $('dot').className = `dot ${status}`;
  $('face').className = `face${person ? ' person' : ''}`;
  $('face').replaceChildren(icon(person ? 'person' : 'spark'));
  $('human').hidden = status !== 'ai';
  $('human').classList.toggle('offer', conversation?.messages.at(-1)?.details.risk_level === 'medium');
  $('hint').textContent = queue.length ? 'Your messages are answered one at a time.' : { ai: 'Answers come from an AI first.', closed: 'Start a new chat with the + button.' }[status] ?? 'The AI no longer replies in this chat.';
  $('text').disabled = status === 'closed';
  $('send').disabled = status === 'closed';
  $('chips').hidden = Boolean(conversation?.messages.length || waitingFor);

  const answers = (conversation?.messages ?? []).filter((m) => m.sender !== 'customer').length;
  if (isOpen()) seen = answers;
  $('badge').hidden = answers <= seen;
  $('badge').textContent = answers - seen;
  $('launcher').setAttribute('aria-label', isOpen() ? 'Close support chat' : answers > seen ? `Open support chat, ${answers - seen} new` : 'Open support chat');
}

function problem(error) {
  $('error').hidden = !error;
  $('error').textContent = error?.message ?? '';
}

function reset() {
  id = conversation = waitingFor = null;
  queue = [];
  turn += 1;
  thinking?.stop();
  seen = 0;
  remember();
  problem(null);
  draw();
}

/** A chat is created with its first message, so staff never see empty ones. */
async function ensureChat() {
  if (!token) token = (await api('POST', '/demo/login', { body: { customer_id: customer } })).token;
  if (!id) id = (await api('POST', '/conversations', { token })).id;
  remember();
}

/** Run a request; if the sign-in or chat is no longer valid, start fresh once. */
async function request(method, path, body, retry = true) {
  try {
    await ensureChat();
    return await api(method, `/conversations/${id}${path}`, { token, body });
  } catch (error) {
    if (!retry || ![401, 404].includes(error.status)) throw error;
    token = id = null;
    return request(method, path, body, false);
  }
}

async function send(text) {
  text = text.trim();
  if (!text) return;
  if (waitingFor && queue.length >= MAX_QUEUE) {
    problem(new Error('Please wait for an answer before you write more.'));
    return;
  }
  $('text').value = '';
  grow();
  problem(null);
  queue.push(newMessage(text));
  if (waitingFor) draw(); else await answerQueue();
  $('log').scrollTop = $('log').scrollHeight;
}

/** Send the waiting messages one by one. The next one goes only after the one before has its answer. */
async function answerQueue() {
  const mine = turn;
  while (queue.length) {
    waitingFor = { ...queue.shift(), before: written() };
    thinking = startThinking($('account').selectedOptions[0]?.text.split(' ')[0]);
    followSteps(thinking);
    draw();
    $('log').scrollTop = $('log').scrollHeight;
    try {
      const latest = await request('POST', '/messages', { text: waitingFor.text });
      if (mine !== turn) return; // the customer started a new chat meanwhile
      conversation = latest;
    } catch (error) {
      if (mine !== turn) return;
      // Nothing the customer wrote is lost: everything that was not sent goes back into the box.
      $('text').value = [waitingFor, ...queue].map((m) => m.text).concat($('text').value || []).join('\n').slice(0, 1000);
      grow();
      queue = [];
      problem(error);
    }
    thinking.stop();
    waitingFor = null;
    draw();
    $('log').scrollTop = $('log').scrollHeight;
  }
}

/** Ask the backend twice a second which step it is on, until this message has its answer. */
async function followSteps(mine) {
  while (thinking === mine && waitingFor) {
    if (id && token) {
      try {
        const { steps } = await api('GET', `/conversations/${id}/progress`, { token });
        if (mine.show(steps)) $('log').scrollTop = $('log').scrollHeight;
      } catch { /* only decoration: the answer itself does not depend on it */ }
    }
    await new Promise((done) => { setTimeout(done, 400); });
  }
}

async function refresh() {
  if (!id || !token || waitingFor || document.hidden) return;
  const asked = id;
  try {
    const latest = await api('GET', `/conversations/${id}`, { token });
    if (asked === id && !waitingFor) { conversation = latest; draw(); }
  } catch (error) {
    if ([401, 404].includes(error.status) && asked === id) { token = null; reset(); }
  }
}

function hideTeaser() {
  $('teaser').hidden = true;
  sessionStorage.setItem('teaser', 'seen');
}

function toggle(open) {
  hideTeaser();
  $('chat').hidden = !open;
  $('launcher').setAttribute('aria-expanded', open);
  draw();
  if (open) { $('log').scrollTop = $('log').scrollHeight; $('text').focus(); } else $('launcher').focus();
}

function grow() {
  $('text').style.height = 'auto';
  $('text').style.height = `${Math.min($('text').scrollHeight + 2, 120)}px`;
}

$('launcher').onclick = () => toggle(!isOpen());
$('ask').onclick = () => toggle(true);
$('hide').onclick = () => toggle(false);
$('teaser-open').onclick = () => toggle(true);
$('teaser-close').onclick = hideTeaser;
// "Ask about this" on a product starts the message; the customer finishes it.
document.addEventListener('open-chat', (event) => {
  toggle(true);
  if ($('text').disabled) reset();
  $('text').value = event.detail;
  grow();
  $('text').setSelectionRange(event.detail.length, event.detail.length);
});
$('restart').onclick = () => { if (!waitingFor) { reset(); $('text').focus(); } };
$('form').onsubmit = (event) => { event.preventDefault(); send($('text').value); };
$('text').oninput = grow;
$('text').onkeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); send($('text').value); }
};
$('human').onclick = async () => {
  $('human').disabled = true;
  try { conversation = await request('POST', '/human'); problem(null); } catch (error) { problem(error); }
  $('human').disabled = false;
  draw();
};
document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && isOpen()) toggle(false); });
$('chips').append(...START.map((text) => el('button', { class: 'btn tiny', type: 'button', onclick: () => send(text) }, text)));
$('account').onchange = () => { customer = $('account').value; token = null; reset(); };

try {
  const customers = await api('GET', '/demo/customers');
  $('account').append(...Object.entries(customers).map(([key, c]) => el('option', { value: key }, c.name)));
  if (!(customer in customers)) customer = Object.keys(customers)[0];
  $('account').value = customer;
} catch (error) { problem(error); }
draw();
await refresh();
setInterval(refresh, 3000);
setTimeout(() => { if (!isOpen() && !sessionStorage.getItem('teaser')) $('teaser').hidden = false; }, 2500);
