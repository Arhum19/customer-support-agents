// What the customer sees while the AI works: a playful word that changes, and the real steps below it.
// The words are only decoration. The steps come from the backend and show what is really happening.
import { el, face, icon } from './common.js';

const WORDS = ['Pondering', 'Untangling', 'Rummaging', 'Connecting the dots', 'Mulling it over', 'Piecing it together',
  'Brewing an answer', 'Leafing through pages', 'Sorting it out', 'Polishing words'];
const WORD_TIME = 1900;
const SLOW_AFTER = 12;

const label = (step, name) => ({
  check: 'Reading your message',
  plan: 'Working out what you need',
  emotion: 'Noticing how you feel',
  knowledge: 'Searching the store policies',
  orders: `Finding ${name ? `${name}'s` : 'your'} orders`,
  reply: 'Writing your answer',
  review: 'Checking the facts',
}[step]);

export function startThinking(name) {
  const words = [...WORDS].sort(() => Math.random() - 0.5);
  const word = el('span', { class: 'word', 'aria-hidden': 'true' }, `${words[0]}…`);
  const time = el('span', { class: 'time', 'aria-hidden': 'true' });
  const list = el('ol', { 'aria-live': 'polite', 'aria-label': 'What the assistant is doing' });
  const node = el('div', { class: 'msg ai thinking' }, face('ai'),
    el('div', { class: 'bubble' }, el('div', { class: 'now' }, word, time), list));
  const started = Date.now();
  let shown = 0;
  const timers = [
    setInterval(() => {
      const turn = Math.floor((Date.now() - started) / WORD_TIME);
      word.textContent = (Date.now() - started) / 1000 > SLOW_AFTER ? 'Taking a little longer than usual…' : `${words[turn % words.length]}…`;
      word.getAnimations().forEach((a) => { a.cancel(); a.play(); });
    }, WORD_TIME),
    setInterval(() => { time.textContent = `${Math.round((Date.now() - started) / 1000)}s`; }, 1000),
  ];
  return {
    node,
    /** steps: the names of the steps started so far; the last one is still running */
    show(steps) {
      for (const step of steps.slice(shown)) {
        list.lastElementChild?.classList.add('done');
        list.append(el('li', {}, el('span', { class: 'mark' }, icon('check')), label(step, name) ?? 'Working'));
      }
      const grew = steps.length > shown;
      shown = Math.max(shown, steps.length);
      return grew;
    },
    stop() { timers.forEach(clearInterval); },
  };
}
