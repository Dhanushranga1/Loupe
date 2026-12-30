"""The dashboard's browser code. Text is always set with textContent, so nothing a model or file says becomes markup."""

SCRIPT = r"""
const $ = (id) => document.getElementById(id);
const state = {budget: 0, steps: {}, pending: null, calls: 0, modelTokens: 0, seconds: 0, seen: new Set(), read: new Set(), chosen: 0, inContext: null};
const IN_LOUPE = {
  search: 'Loupe scores every symbol by keyword match (BM25), meaning (embeddings), how connected it is (PageRank) and recent churn, fuses the rankings, then reranks the best.',
  list_file: 'Loupe lists every symbol in that file with its signature only, which is cheap.',
  read_symbol: 'Loupe returns that one symbol\'s source and charges it to the session token budget.',
  finish: 'The agent commits to its picks. The context builder then fetches their exact source until the token cap is reached.'
};

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}
function add(parent, ...children) { children.forEach((c) => parent.appendChild(c)); return parent; }
function pre(text) { return el('pre', '', text); }
function setNode(key) {
  document.querySelectorAll('.node').forEach((n) => n.classList.toggle('active', n.dataset.node === key));
}
function now(headline, detail) {
  const box = $('now'); box.textContent = headline;
  if (detail) box.appendChild(el('small', '', detail));
}
function pill(text, cls) { const p = $('pill'); p.textContent = text; p.className = 'pill ' + (cls || ''); }
function args(call) { return Object.entries(call.arguments).map(([k, v]) => k + '=' + JSON.stringify(v)).join(', '); }

function stats() {
  const box = $('stats'); box.textContent = '';
  const percent = state.budget ? Math.min(100, Math.round(100 * state.modelTokens / state.budget)) : 0;
  const rows = [['model calls', state.calls], ['time in the model', state.seconds.toFixed(1) + 's'],
    ['model tokens', state.modelTokens + ' of ' + state.budget]];
  rows.forEach(([k, v]) => add(box, add(el('div', 'stat'), el('span', '', k), el('b', '', String(v)))));
  const bar = el('div', 'bar'); const fill = el('i'); fill.style.width = percent + '%'; add(box, add(bar, fill));
}

function funnel() {
  const box = $('funnel'); box.textContent = '';
  const rows = [['symbols shown to the agent', state.seen.size], ['symbols it read in full', state.read.size],
    ['symbols it chose', state.chosen], ['symbols in the final context', state.inContext === null ? '...' : state.inContext]];
  const top = Math.max(1, state.seen.size);
  rows.forEach(([label, n]) => {
    const bar = el('div', 'bar'); const fill = el('i'); fill.style.width = (typeof n === 'number' ? 100 * n / top : 0) + '%';
    add(box, add(el('div', 'stat'), el('span', '', label), el('b', '', String(n))), add(bar, fill));
  });
}
const DIAGNOSIS = [
  [/429|rate/i, 'The model API rate-limited the agent.', 'Wait a minute and run again, or lower the call rate. Retries are listed under each call.'],
  [/ToolCallRejected|not in request.tools|tool_use_failed/i, 'The model called a tool that does not exist, or sent broken JSON.', 'The agent explains the mistake and asks once more. If this keeps happening, try another model.'],
  [/no finish call/i, 'The agent kept exploring and never committed to an answer.', 'Whatever it had seen was handed on instead. This is the main thing hurting recall.'],
  [/BudgetExceeded|budget/i, 'The model token budget ran out.', 'Raise --budget or lower the number of steps.']
];
function diagnosis(reason) {
  const hit = DIAGNOSIS.find(([re]) => re.test(reason));
  const box = el('div', 'why');
  add(box, el('b', '', hit ? hit[1] : 'The run stopped early.'), el('div', '', hit ? hit[2] : reason));
  return box;
}

function messageList(e) {
  const details = el('details'); add(details, el('summary', '', 'What the model was shown (' + e.new_messages.length + ' new)'));
  e.new_messages.forEach((m) => add(details, add(el('div'), el('span', 'role r-' + m.role, m.role), pre(m.content))));
  if (e.earlier) add(details, el('div', 'meta', 'plus ' + e.earlier + ' earlier message(s) repeated from previous calls'));
  return details;
}

function startCard(e) {
  const card = el('section', 'card pending'); card.id = 'call-' + e.n;
  const head = add(el('header'), el('b', '', 'Call ' + e.n), el('span', 'meta waiting', 'waiting for the model...'));
  const body = el('div', 'body'); add(body, messageList(e), el('div', 'label', 'Tools offered'));
  e.tools.forEach((t) => add(body, el('span', 'chip', t)));
  head.style.cursor = 'pointer'; head.onclick = () => { body.hidden = !body.hidden; };
  Object.values(state.steps).forEach((old) => { if (!old.card.classList.contains('err')) old.body.hidden = true; });
  add(card, head, body); $('timeline').appendChild(card);
  state.steps[e.n] = {card, head, body, started: performance.now()};
  state.pending = e.n; card.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  setNode('agent'); now('Call ' + e.n + ': asking the model what to do next', 'The whole conversation so far is sent again.');
}

function fillCall(s, e) {
  s.card.className = e.error ? 'card err' : 'card'; s.head.textContent = '';
  const cost = e.prompt_tokens + ' in, ' + e.completion_tokens + ' out, ' + e.tokens_so_far + ' so far';
  const summary = e.error ? 'failed: ' + e.error.split(':')[0] : (e.calls.map((c) => c.name + '(' + args(c) + ')').join(', ') || 'no tool call');
  add(s.head, el('b', '', 'Call ' + e.n), el('code', '', summary.length > 90 ? summary.slice(0, 90) + '...' : summary), el('span', 'meta', e.model || 'no reply'), el('span', 'meta', e.seconds.toFixed(2) + 's'), el('span', 'meta', cost));
  add(s.body, el('div', 'label', 'Model replied'));
  if (e.text.trim()) add(s.body, pre(e.text.trim()));
  if (!e.calls.length && !e.error) add(s.body, el('div', 'meta', 'no tool call'));
  e.calls.forEach((c) => {
    const row = add(el('div'), el('span', 'tag', c.name), document.createTextNode(' '), el('code', '', args(c)));
    add(s.body, row, el('div', 'why', 'What happens: ' + (IN_LOUPE[c.name] || 'This tool does not exist, so the call is rejected.')));
    const out = el('div'); out.id = 'res-' + e.n + '-' + c.id; add(out, el('div', 'meta', 'running...')); add(s.body, out);
  });
  if (e.error) add(s.body, el('div', 'label bad', 'Error'), el('pre', 'bad', e.error));
}

function chartRow(e) {
  const total = e.prompt_tokens + e.completion_tokens; state.maxTokens = Math.max(state.maxTokens || 1, total);
  const row = el('div', 'trow'), bar = el('div', 'tbar'), a = el('i'), b = el('i');
  a.style.width = (100 * e.prompt_tokens / state.maxTokens) + '%'; b.style.width = (100 * e.completion_tokens / state.maxTokens) + '%';
  add($('chart'), add(row, el('span', '', 'call ' + e.n), add(bar, a, b), el('span', '', total + ' · ' + e.seconds.toFixed(1) + 's')));
}

function endCall(e) {
  const s = state.steps[e.n]; if (!s) return;
  fillCall(s, e); chartRow(e);
  state.calls = e.n; state.seconds += e.seconds; state.modelTokens = e.tokens_so_far; stats();
  const call = e.calls[0];
  e.calls.forEach((c) => {
    if (c.name === 'read_symbol' && c.arguments.id) state.read.add(c.arguments.id);
    if (c.name === 'finish' && Array.isArray(c.arguments.symbol_ids)) state.chosen = c.arguments.symbol_ids.length;
  });
  funnel();
  if (e.error) { now('Call ' + e.n + ' was refused by the model API', 'The agent will explain and ask again, once.'); setNode('agent'); }
  else if (call && call.name === 'finish') { setNode('builder'); now('The agent chose its symbols', 'Now the builder fetches their exact source.'); }
  else if (call) { setNode(call.name === 'search' ? 'loupe' : 'tools'); now('Call ' + e.n + ': the model asked for ' + call.name + '(' + args(call) + ')', IN_LOUPE[call.name]); }
}

function results(e) {
  const s = state.steps[e.n]; if (!s) return;
  Object.values(e.results).forEach((text) => text.split('\n').forEach((line) => {
    const m = line.match(/^([0-9a-f]{8,}) \S+:\d+ /); if (m) state.seen.add(m[1]);
  }));
  funnel();
  Object.entries(e.results).forEach(([id, text]) => {
    const out = $('res-' + e.n + '-' + id); if (!out) return;
    out.textContent = ''; add(out, el('div', 'label', 'Tool result'), pre(text));
  });
  setNode('agent'); now('Loupe answered', 'The result goes back to the model for the next call.');
}

function done(e) {
  setNode(e.finished ? 'coder' : 'builder'); pill(e.finished ? 'finished' : 'stopped early', e.finished ? 'ok' : 'bad');
  now(e.finished ? 'Done: the context is ready for a coding agent' : 'Stopped early', e.finished ? undefined : e.stopped_because);
  $('result-title').hidden = false; const box = $('result'); box.textContent = '';
  const banner = el('div', 'banner ' + (e.finished ? 'ok' : 'bad'), e.finished ? 'The agent called finish.' : 'Stopped early');
  state.inContext = e.selected.length; funnel();
  const total = e.model_tokens + e.context_tokens;
  add(box, banner, el('p', 'meta', e.model_tokens + ' model tokens + ' + e.context_tokens + ' context tokens = ' + total + ' in total.'));
  if (!e.finished) add(box, diagnosis(e.stopped_because), pre(e.stopped_because));
  if (e.unknown_ids.length) add(box, el('p', 'bad', e.unknown_ids.length + ' id(s) the model named were never returned by a tool and were dropped.'));
  if (!e.selected.length) { add(box, el('p', 'meta', 'No symbols reached the final context.'), add(el('details'), el('summary', '', 'The context text itself'), pre(e.context_text))); return; }
  const table = el('table'); const head = el('tr');
  ['Location', 'Signature', 'First shown by'].forEach((h) => add(head, el('th', '', h))); add(table, head);
  e.selected.forEach((r) => {
    const link = el('a', '', 'call ' + r.step); link.href = '#call-' + r.step;
    add(table, add(el('tr'), add(el('td'), el('code', '', r.file + ':' + r.line)), add(el('td'), el('code', '', r.signature.split(/\s+/).join(' '))),
      add(el('td'), link, document.createTextNode(': '), el('code', '', r.via))));
  });
  add(box, table, add(el('details'), el('summary', '', 'The context text itself'), pre(e.context_text)));
}

function retry(e) {
  const s = state.steps[state.pending]; if (!s) return;
  add(s.body, el('div', 'why', 'Retry ' + e.attempt + ': the API answered ' + e.status + ', waiting ' + e.wait.toFixed(0) + 's before trying again.'));
  now('The model API is rate limiting us (' + e.status + ')', 'Waiting ' + e.wait.toFixed(0) + 's, then retrying (attempt ' + e.attempt + ').');
}

function handle(e) {
  if (e.type === 'start') { state.budget = e.budget; funnel(); $('task').textContent = e.task; pill('running', 'running'); setNode('task'); now('Run started', 'Budget: ' + e.budget + ' model tokens, up to ' + e.max_steps + ' calls.'); stats(); }
  else if (e.type === 'call_start') startCard(e);
  else if (e.type === 'call_end') endCall(e);
  else if (e.type === 'results') results(e);
  else if (e.type === 'done') done(e);
  else if (e.type === 'retry') retry(e);
  else if (e.type === 'crash') { pill('crashed', 'bad'); now('The run crashed', e.message); }
}

setInterval(() => {
  const s = state.steps[state.pending]; const w = s && s.head.querySelector('.waiting');
  if (w) w.textContent = 'waiting for the model... ' + ((performance.now() - s.started) / 1000).toFixed(1) + 's';
}, 200);

const embedded = $('events');
if (embedded) {
  const events = JSON.parse(embedded.textContent); events.forEach(handle);
  $('pill').textContent += ' (replay)';
}
else {
  const source = new EventSource('/events');
  source.onmessage = (m) => handle(JSON.parse(m.data));
  source.onerror = () => { if (!$('result-title').hidden) source.close(); };
}
"""
