// The store page around the chat: products, filter and the example conversation.
import { el, icon, messageNode, ring, setRing, setUpTheme, typingNode } from './common.js';

const $ = (id) => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
setUpTheme($('theme'));

// ---- products ----
const GOODS = [
  { name: 'Wireless headphones', price: 5400, kind: 'tech', image: 'headphones', icon: 'headphones', wide: true, alt: 'Black over-ear headphones on a white desk' },
  { name: 'Electric kettle', price: 3900, kind: 'home', image: 'kettle', icon: 'kettle', alt: 'Glass electric kettle with boiling water' },
  { name: 'Running shoes', price: 7800, kind: 'wear', image: 'shoes', icon: 'shoe', alt: 'Dark grey running shoe' },
  { name: 'Cotton kurta', price: 2200, kind: 'wear', image: 'kurta', icon: 'shirt', alt: 'Golden embroidered kurta' },
  { name: 'Phone case', price: 650, kind: 'tech', image: 'phone-case', icon: 'case', alt: 'Phone cases in four colours', sale: true },
];
const KINDS = { all: 'All', tech: 'Tech', home: 'Home', wear: 'Wear' };

function card(item) {
  // The icon is always there. The photo covers it once it has loaded, and is removed if it cannot load.
  const photo = el('img', { alt: item.alt, width: 640, height: 640, onload: () => photo.classList.add('ready'), onerror: () => photo.remove() });
  photo.src = `/static/images/${item.image}.webp`;
  return el('article', { class: `good glass${item.wide ? ' wide' : ''}`, 'data-kind': item.kind },
    el('div', { class: 'pic' }, icon(item.icon), photo),
    el('div', { class: 'words' },
      el('h3', {}, item.name), el('span', { class: 'price' }, `Rs. ${item.price.toLocaleString('en')}`),
      el('small', {}, item.sale ? 'Final Sale, cannot be returned' : item.price > 3000 ? 'Free standard delivery' : 'Standard delivery Rs. 200'),
      el('button', { class: 'btn small', type: 'button', onclick: () => ask(`I have a question about the ${item.name.toLowerCase()}: `) }, icon('chat'), 'Ask about this')));
}
/** Open the chat with a started message. The customer finishes and sends it. */
const ask = (text) => document.dispatchEvent(new CustomEvent('open-chat', { detail: text }));

const cards = GOODS.map(card);
$('goods').append(...cards);
const pill = el('span', { class: 'pill', 'aria-hidden': 'true' });
$('kinds').append(pill, ...Object.entries(KINDS).map(([kind, label]) => el('button', { type: 'button', 'data-kind': kind, onclick: () => show(kind) }, label)));

function show(kind) {
  const change = () => cards.forEach((c, i) => {
    c.hidden = kind !== 'all' && c.dataset.kind !== kind;
    c.classList.toggle('wide', kind === 'all' && Boolean(GOODS[i].wide));
  });
  if (document.startViewTransition && !calm) document.startViewTransition(change); else change();
  for (const b of $('kinds').querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.kind === kind);
  movePill();
}
function movePill() {
  const chosen = $('kinds').querySelector('[aria-pressed=true]');
  pill.style.width = `${chosen.offsetWidth}px`;
  pill.style.transform = `translateX(${chosen.offsetLeft}px)`;
}
show('all');
document.fonts?.ready.then(movePill);
addEventListener('resize', movePill);

// ---- example conversation: shows in ten seconds what the system does ----
const STORY = [
  { sender: 'customer', text: 'Where is my order?', risk: 0 },
  { sender: 'ai', text: 'It has shipped but is running late. You can ask for the delivery charge back.', risk: 0, think: true, status: 'AI is answering' },
  { sender: 'customer', text: 'This is the third time! I am furious!', risk: 70 },
  { sender: 'system', text: 'Risk is high, so a person takes over', risk: 70, status: 'Passing to a person' },
  { sender: 'person', text: 'Hi, I am Omar from the team. I am sorry about this. Let me sort it out with you.', risk: 70, status: 'A person is helping' },
];
const wait = (ms) => new Promise((done) => { setTimeout(done, ms); });
const meter = ring(0);
$('demo-risk').replaceWith(meter);
const onScreen = new Promise((done) => { new IntersectionObserver((e, o) => { if (e.some((x) => x.isIntersecting)) { o.disconnect(); done(); } }).observe($('demo')); });

function play(step, animate) {
  const node = messageNode(step, 'customer');
  if (animate) node.classList.add('fresh');
  $('demo-log').append(node);
  setRing(meter, step.risk);
  if (step.status) $('demo-status').textContent = step.status;
}
async function tell() {
  await onScreen;
  if (calm) { STORY.forEach((s) => play(s, false)); return; }
  for (;;) {
    $('demo-log').replaceChildren();
    setRing(meter, 0);
    $('demo-status').textContent = 'A customer writes';
    for (const step of STORY) {
      while (document.hidden) await wait(1000);
      if (step.think) { const dots = typingNode(); $('demo-log').append(dots); await wait(1400); dots.remove(); }
      play(step, true);
      await wait(2200);
    }
    await wait(5000);
  }
}
tell();
