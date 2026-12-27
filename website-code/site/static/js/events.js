/* events.js: the Events page.  A competition's paper, or the paper with its solutions, is compiled in the browser when
   asked for (bank-compile.js::compileDocument, which also keeps the PDF) and shown under their names, one at a time: the
   name of the one on the screen is lit and has its ×, a press on the other name swaps them (bank-page.js::lightName).
   The build writes both documents to static/competitions/<folder>.json (bank/competitions.py): {title, paper,
   solutions, files}. */

// the other modules are imported with this file's own ?v=<build>, as in bank-ui.js
const V = new URL(import.meta.url).search;
const [C, D] = await Promise.all([import(`./bank-compile.js${V}`), import(`./bank-page.js${V}`)]);
const { el, pdfLinks, failureBox, resetButton, lightName, lost } = D;
const inlinePdf = navigator.pdfViewerEnabled !== false;     // no built-in PDF viewer (Chrome on Android): links, no frame
const smooth = () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
const NAMES = { paper: 'the paper', solutions: 'the paper with its solutions' };

const list = document.querySelector('.events');
const announce = document.getElementById('event-announce');
let busy = null;              // {event, job, making, waiting}: one PDF at a time on the page, as the engine makes one at a time;
                              // making: its variant; waiting: the variant greyed on the screen until then, or null
let said = '';

if (list) {
  C.expectBuild({ engine: list.dataset.engine || null });     // an engine of another deploy: "reload the page", not a PDF of mixed parts
  C.onStatus(msg => { if (busy && msg && msg.text) setStatus(busy.event, msg.text); });
  list.addEventListener('click', e => {
    const t = e.target.closest ? e.target : null;
    const event = t && t.closest('.event');
    if (!event) return;
    if (t.closest('.pdf-make')) press(event, t.closest('.pdf-name').dataset.variant);
    else if (t.closest('.event-cancel') && busy && busy.job) busy.job.abort();
    else if (t.closest('.pdf-x') && !busy) clear(event);
  });
}

const row = event => event.querySelector('.pdf-names');
const maker = (event, variant) => row(event).querySelector(`[data-variant="${variant}"] > .pdf-make`);
const place = (event, variant) => event.querySelector(`.event-out > [data-variant="${variant}"]`);
const made = (event, variant) => !!(variant && place(event, variant)?.querySelector('a[download]'));

/* A press on a name: its PDF takes the screen, made first if need be.  While the other one is made, the name of the PDF
   that waits goes back to it. */
function press(event, variant) {
  if (busy) { if (busy.event === event && busy.waiting === variant) busy.job.abort(); }
  else if (made(event, variant)) { turnTo(event, variant); setStatus(event, ''); }
  else build(event, variant);
}

/* What is on the screen under the names: the PDF of `variant` (or why it could not be made), null for nothing.  The other
   PDF stays in the page, hidden, where it was read. */
function turnTo(event, variant) {
  event._on = variant;
  for (const p of event.querySelectorAll('.event-out > [data-variant]')) p.hidden = p.dataset.variant !== variant;
  event.querySelector('.event-out').hidden = !variant;
  lightNames();
}

function lightNames() {
  for (const event of list.querySelectorAll('.event')) {
    const here = busy && busy.event === event;
    lightName(row(event), here && busy.making ? busy.making : event._on || null, { busy: !!busy, back: here ? busy.waiting : null });
  }
}

/* The words after the names are seen, not read out at each step (the engine's bytes move every 100 ms): a screen reader
   is told each new stage, or an error, once and without the counter ("… 5.2 MB / 16.3 MB", "… 3 / 5"). */
function setStatus(event, text, kind = 'muted') {
  const s = event.querySelector('.event-status');
  s.textContent = text;
  s.className = 'event-status small ' + (kind === 'muted' ? 'text-muted' : `text-${kind}-emphasis`);
  const stage = text.replace(/… \d.*$/, '…');
  if (announce && stage && stage !== said) announce.textContent = stage;
  said = stage;
}

/* While a PDF is made: nothing else is made or cleared, and Cancel stands beside the names of its event. */
function setBusy(now) {
  busy = now;
  for (const b of list.querySelectorAll('.event-cancel')) b.hidden = !(now && now.job && b.closest('.event') === now.event);
  lightNames();
}

/* What the build wrote for this competition, read once (again after a failure, or a cancel: `signal`).  noReset: a
   failure here is not the engine's (bank-page.js::resetButton). */
function documents(event, signal) {
  if (!event._documents) {
    event._documents = fetch(event.dataset.paper, { cache: 'no-cache', signal })
      .then(r => { if (!r.ok) throw new Error(`Could not download the paper's text (HTTP ${r.status}).`); return r.json(); },
        err => { throw err.name === 'AbortError' ? err : new Error("Could not download the paper's text (network error)."); })
      .catch(err => { event._documents = null; throw Object.assign(err.name === 'SyntaxError' ? new Error("Could not read the paper's text.") : err, { noReset: true }); });
  }
  return event._documents;
}

async function build(event, variant) {
  const job = new AbortController(), p = place(event, variant);
  // the other PDF, if it is made, stays on the screen, greyed, until this one takes its place
  const waiting = Object.keys(NAMES).find(v => v !== variant && made(event, v)) || null, w = waiting && place(event, waiting);
  let leaving = false;                 // the focus stands in the PDF that goes
  setBusy({ event, job, making: variant, waiting });
  if (waiting) { turnTo(event, waiting); w.classList.add('is-stale'); }
  else {
    p.replaceChildren(el('div', { class: 'small text-muted', text: 'Compiling…' }));
    turnTo(event, variant);
    p.scrollIntoView({ behavior: smooth(), block: 'nearest' });
  }
  setStatus(event, `Compiling ${NAMES[variant]}…`);
  try {
    const data = await documents(event, job.signal);
    if (!data || typeof data[variant] !== 'string') throw C.staleError();     // the page says more than the data: another deploy
    const res = await C.compileDocument(data[variant], data.files || {}, { label: data.title || '', signal: job.signal });
    leaving = !!w && w.contains(document.activeElement);
    show(event, variant, res);
    turnTo(event, variant);
    setStatus(event, '');
    if (announce) announce.textContent = variant === 'solutions' ? 'The paper with its solutions is ready.' : 'The paper is ready.';
  } catch (err) {
    if (err && err.name === 'AbortError') {
      p.replaceChildren();
      turnTo(event, waiting);
      setStatus(event, 'Cancelled.');
    } else {
      console.error(err);
      const message = ((err && err.message) || String(err)).split('\n')[0];
      leaving = !!w && w.contains(document.activeElement);
      drop(p);
      p.replaceChildren(failureBox(message, resetButton(err, () => reset(event))));
      turnTo(event, variant);
      setStatus(event, `${NAMES[variant][0].toUpperCase()}${NAMES[variant].slice(1)} could not be built: ${message}`, 'danger');
    }
  } finally {
    if (waiting) w.classList.remove('is-stale');
    const name = maker(event, variant), a = document.activeElement;
    const onCancel = a && a.classList.contains('event-cancel');
    setBusy(null);
    if (lost() || onCancel || leaving) name.focus({ preventScroll: true });
    if (!job.signal.aborted && document.activeElement === name) bring(event);
  }
}

/* A PDF is ready and nobody has gone elsewhere: its names, with it under them, come into sight. */
function bring(event) {
  const r = row(event).getBoundingClientRect();
  if (r.top < 0 || r.top > innerHeight * .5) row(event).scrollIntoView({ block: 'start', behavior: smooth() });
}

function drop(p) {
  if (p._url) URL.revokeObjectURL(p._url);
  p._url = null;
}

/* The PDF in its place: the two links always, the problems and pages, the PDF itself where the browser has a viewer. */
function show(event, variant, res) {
  const p = place(event, variant), n = Number(event.querySelector('.event-out').dataset.problems) || 0;
  drop(p);
  const url = p._url = URL.createObjectURL(new Blob([res.pdf], { type: 'application/pdf' }));
  const name = event.dataset.paper.split('/').pop().replace(/\.json$/, '') + (variant === 'solutions' ? '-solutions' : '') + '.pdf';
  p.replaceChildren(pdfLinks(url, name),
    el('div', { class: 'small text-muted', text: `${n} problem${n === 1 ? '' : 's'}${res.pages ? `, ${res.pages} page${res.pages === 1 ? '' : 's'}` : ''}` }));
  if (inlinePdf) p.append(el('iframe', { class: 'bank-pdf', src: url, 'aria-label': `${event.querySelector('h2').textContent}: ${NAMES[variant]}` }));
}

/* The ×: nothing is on the screen any more, and a keyboard user goes back to the name that was lit. */
function clear(event) {
  if (!event._on) return;                // a second press while the × fades
  const was = event._on, a = document.activeElement, inside = row(event).contains(a) || event.querySelector('.event-out').contains(a);
  for (const p of event.querySelectorAll('.event-out > [data-variant]')) { drop(p); p.replaceChildren(); }
  turnTo(event, null);
  setStatus(event, '');
  if (inside || lost()) maker(event, was).focus({ preventScroll: true });
}

/* "Reset the LaTeX engine", offered with a failure, as on the Problems page. */
async function reset(event) {
  if (busy) return;
  setBusy({ event, job: null });
  setStatus(event, 'Resetting the LaTeX engine…');
  try {
    await C.resetEngine();
    setStatus(event, 'The LaTeX engine was reset. Try again.', 'success');
  } catch (e) {
    if (!(e && e.name === 'AbortError')) setStatus(event, 'The LaTeX engine could not be reset: ' + ((e && e.message) || e), 'danger');
  } finally {
    setBusy(null);
  }
}

document.documentElement.setAttribute('data-ready', '');          // read by site.js, which has kept a press made before now
const early = document.querySelector('[data-pressed]');
if (early) early.click();
