/**
 * CFG → CNF & GNF Visual Simulator  |  script.js
 * ================================================
 * Handles: API calls, step rendering, navigation,
 * auto-play, tooltips, validation, and UI state.
 */

'use strict';

// ── State ────────────────────────────────────────────
const state = {
  cnf: { steps: [], current: 0, playing: false, timer: null },
  gnf: { steps: [], current: 0, playing: false, timer: null },
  activeTab: 'cnf'
};

// ── DOM Refs ─────────────────────────────────────────
const $ = id => document.getElementById(id);
const grammarInput    = $('grammar-input');
const alertArea       = $('alert-area');
const outputSection   = $('output-section');
const loadingOverlay  = $('loading-overlay');
const tooltip         = $('tooltip');
const lineCounter     = $('line-counter');

// ── Examples Library (15 Examples) ─────────────────────
const GRAMMAR_LIBRARY = [
  { title: "Simple XA/BB Grammar",    desc: "S derives XA or BB; classic two-variable starter.",          text: "S -> XA | BB\nB -> b | SB\nX -> b\nA -> a" },
  { title: "Equal a's and b's",       desc: "Strings over {a, b} with an equal count of each.",            text: "S -> aB | bA\nA -> a | aS | bAA\nB -> b | bS | aBB" },
  { title: "Odd-Length Palindrome",   desc: "Palindromes of odd length over {a, b}.",                      text: "S -> aSa | bSb | a | b" },
  { title: "a^n b^n Language",        desc: "Exactly n copies of a followed by n copies of b.",            text: "S -> aSb | ab" },
  { title: "Simple Left-Linear",      desc: "Left-linear grammar generating a regular language.",           text: "S -> Aa | b\nA -> Sa | c" },
  { title: "Simple Right-Linear",     desc: "Right-linear grammar generating a regular language.",          text: "S -> aA | b\nA -> aS | c" },
  { title: "If-Then-Else",            desc: "Classic conditional statement grammar.",                       text: "S -> iSeS | iS | a\nS -> b" },
  { title: "Nested AB Pairs",         desc: "Generates strings of the form a^n b^n c^m d^m.",              text: "S -> XY\nX -> aXb | ab\nY -> cYd | cd" },
  { title: "CNF-Ready Grammar",       desc: "A grammar close to Chomsky Normal Form.",                      text: "S -> AB | BC\nA -> BA | a\nB -> CC | b\nC -> AB | a" },
  { title: "Simple Epsilon Example",  desc: "Grammar with an epsilon (nullable) production.",               text: "S -> AB\nA -> aA | ε\nB -> bB | b" },
  { title: "Nested Epsilons",         desc: "Multiple nullable variables causing a cascade.",               text: "S -> ABC\nA -> a | ε\nB -> bA | ε\nC -> c | ε" },
  { title: "Two Non-terminals",       desc: "Minimal two-variable grammar over {a, b}.",                   text: "S -> AB | a\nA -> aA | a\nB -> bB | b" },
  { title: "GNF Practice",            desc: "Good candidate for Greibach Normal Form conversion.",          text: "S -> AB | b\nA -> aA | a\nB -> bB | b" },
  { title: "Mixed Terminals",         desc: "Productions mixing several terminals evenly.",                 text: "S -> aS | bS | c\nA -> aA | bB\nB -> b | bB" },
  { title: "Long Derivation Chain",   desc: "Four-variable chain: S expands through A, B, and C down to terminals.", text: "S -> aAB | bC\nA -> bAc | bc\nB -> dBe | de\nC -> cCd | cd" }
];

const TOOLTIPS = {
  'ε':   'Epsilon: represents the empty string (λ). A variable is "nullable" if it can derive ε.',
  'CNF': 'Chomsky Normal Form: every rule is A → BC (two NTs) or A → a (one terminal).',
  'GNF': 'Greibach Normal Form: every rule starts with a terminal: A → a α',
  'nullable': 'A nullable variable can produce ε (empty string) directly or indirectly.',
  'unit':     'A unit production is a rule A → B where B is a single non-terminal.',
  'binarize': 'Breaking a long production A → BCD into A → B Y, Y → CD (binary rules).',
};

// ── Initialise ───────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  bindButtons();
  bindTabs();
  bindQuickInsert();
  bindSettings();
  updateLineCounter();
  grammarInput.addEventListener('input', updateLineCounter);
  grammarInput.addEventListener('keydown', handleTabKey);
  document.addEventListener('mouseover', handleTooltipOver);
  document.addEventListener('mouseout',  handleTooltipOut);
  document.addEventListener('mousemove', handleTooltipMove);
  // Restore saved theme
  const savedTheme = localStorage.getItem('theme') || 'dark';
  applyTheme(savedTheme);
});

// ── Settings & Theme ─────────────────────────────────
function bindSettings() {
  const panel      = $('settings-panel');
  const btnOpen    = $('btn-settings');
  const btnClose   = $('btn-close-settings');
  const btnTheme   = $('btn-theme-toggle');

  if (!panel || !btnOpen) return;

  // Open / close panel
  btnOpen.addEventListener('click', (e) => {
    e.stopPropagation();
    panel.classList.toggle('hidden');
  });
  btnClose.addEventListener('click', () => panel.classList.add('hidden'));

  // Close when clicking outside
  document.addEventListener('click', (e) => {
    if (!panel.contains(e.target) && e.target !== btnOpen) {
      panel.classList.add('hidden');
    }
  });

  // Theme toggle
  btnTheme.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme') || 'dark';
    const next = current === 'dark' ? 'light' : 'dark';
    applyTheme(next);
    localStorage.setItem('theme', next);
  });
}

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  const btn = $('btn-theme-toggle');
  if (!btn) return;
  if (theme === 'light') {
    btn.querySelector('.theme-toggle-icon').textContent = '☽';
    btn.querySelector('.theme-toggle-text').textContent = 'Dark Mode';
  } else {
    btn.querySelector('.theme-toggle-icon').textContent = '☀';
    btn.querySelector('.theme-toggle-text').textContent = 'Light Mode';
  }
}

// ── Button Bindings ──────────────────────────────────
function bindButtons() {
  $('btn-cnf').addEventListener('click', () => runConversion('cnf'));
  $('btn-gnf').addEventListener('click', () => runConversion('gnf'));
  $('btn-validate').addEventListener('click', runValidation);
  $('btn-example').addEventListener('click', loadExample);
  $('btn-reset').addEventListener('click', resetAll);

  $('cnf-prev').addEventListener('click', () => navigate('cnf', -1));
  $('cnf-next').addEventListener('click', () => navigate('cnf', +1));
  $('cnf-autoplay').addEventListener('click', () => toggleAutoPlay('cnf'));

  $('gnf-prev').addEventListener('click', () => navigate('gnf', -1));
  $('gnf-next').addEventListener('click', () => navigate('gnf', +1));
  $('gnf-autoplay').addEventListener('click', () => toggleAutoPlay('gnf'));
}

// ── Tab Bindings ─────────────────────────────────────
function bindTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tab = btn.dataset.tab;
      switchTab(tab);
    });
  });
  document.querySelectorAll('.nav-item[data-view]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const tab = btn.dataset.view;
      if (tab === 'cnf' || tab === 'gnf') {
        switchTab(tab);
      }
    });
  });
}

function switchTab(tab) {
  state.activeTab = tab;
  document.querySelectorAll('.nav-item').forEach(b => {
    b.classList.toggle('active', b.dataset.view === tab);
  });
  document.querySelectorAll('.tab-panel').forEach(p => {
    p.classList.toggle('hidden', p.id !== `panel-${tab}`);
  });
  const gnfControls = document.getElementById('gnf-controls');
  const cnfControls = document.getElementById('cnf-controls');
  if (tab === 'cnf') {
    if (cnfControls) cnfControls.classList.remove('hidden');
    if (gnfControls) gnfControls.classList.add('hidden');
  } else {
    if (cnfControls) cnfControls.classList.add('hidden');
    if (gnfControls) gnfControls.classList.remove('hidden');
  }
}

// ── Quick Insert ─────────────────────────────────────
function bindQuickInsert() {
  document.querySelectorAll('.qi-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const sym = btn.dataset.insert;
      insertAtCursor(grammarInput, sym);
    });
  });
}

function insertAtCursor(textarea, text) {
  const start = textarea.selectionStart;
  const end   = textarea.selectionEnd;
  const before = textarea.value.slice(0, start);
  const after  = textarea.value.slice(end);
  textarea.value = before + text + after;
  textarea.selectionStart = textarea.selectionEnd = start + text.length;
  textarea.focus();
  updateLineCounter();
}

// ── Tab key in textarea ──────────────────────────────
function handleTabKey(e) {
  if (e.key === 'Tab') {
    e.preventDefault();
    insertAtCursor(grammarInput, '  ');
  }
}

// ── Line Counter ─────────────────────────────────────
function updateLineCounter() {
  const lines = grammarInput.value.split('\n').length;
  lineCounter.innerHTML = Array.from({ length: lines }, (_, i) => i + 1).join('<br>');
}

// ── Modals / Load Examples ─────────────────────────────
function loadExample() {
  const modal = $('examples-modal');
  const grid = $('example-grid');
  
  if (grid.children.length === 0) {
    // Populate grid
    GRAMMAR_LIBRARY.forEach(ex => {
      const card = document.createElement('div');
      card.className = 'example-card';
      card.innerHTML = `
        <div class="ex-title">${escapeHtml(ex.title)}</div>
        <div style="font-size:0.8rem;color:var(--text-muted);margin-bottom:10px;">${escapeHtml(ex.desc)}</div>
        <div class="ex-grammar">${escapeHtml(ex.text)}</div>
      `;
      card.addEventListener('click', () => {
        grammarInput.value = ex.text;
        updateLineCounter();
        clearAlerts();
        outputSection.classList.add('hidden');
        closeModal();
        showAlert('success', 'Example Loaded', [`Loaded "${ex.title}". Click "Convert to CNF" or "Convert to GNF" to begin!`], []);
        grammarInput.focus();
      });
      grid.appendChild(card);
    });
  }

  modal.classList.remove('hidden');
  modal.setAttribute('aria-hidden', 'false');
}

function closeModal() {
  const modal = $('examples-modal');
  modal.classList.add('hidden');
  modal.setAttribute('aria-hidden', 'true');
}

document.addEventListener('DOMContentLoaded', () => {
  const btnClose = $('btn-close-modal');
  if (btnClose) btnClose.addEventListener('click', closeModal);

  // Close modal on overlay click
  const modalOverlay = $('examples-modal');
  if (modalOverlay) {
    modalOverlay.addEventListener('click', (e) => {
      if (e.target === modalOverlay) closeModal();
    });
  }
});

// ── Reset ─────────────────────────────────────────────
function resetAll() {
  grammarInput.value = '';
  updateLineCounter();
  clearAlerts();
  outputSection.classList.add('hidden');
  state.cnf = { steps: [], current: 0, playing: false, timer: null };
  state.gnf = { steps: [], current: 0, playing: false, timer: null };
  $('cnf-steps-container').innerHTML = '';
  $('gnf-steps-container').innerHTML = '';
  grammarInput.focus();
}

// ── Alerts ────────────────────────────────────────────
function clearAlerts() { 
  const errorBox = document.getElementById('validation-error-box');
  const errorText = document.getElementById('error-message-text');
  if (errorBox) errorBox.classList.add('hidden');
  if (errorText) errorText.innerHTML = '';
}

function showAlert(type, title, messages = [], warnings = []) {
  clearAlerts();

  if (type === 'error' || type === 'warning') {
    const errorBox = document.getElementById('validation-error-box');
    const errorText = document.getElementById('error-message-text');
    if (errorBox && errorText) {
      errorBox.classList.remove('hidden');
      
      const head = errorBox.querySelector('.error-header');
      if (head) {
        head.innerHTML = `<span class="error-icon">!</span> ${escapeHtml(title).toUpperCase()}`;
      }
      
      let html = messages.map(m => `<div>${escapeHtml(m)}</div>`).join('');
      if (warnings.length > 0) {
         html += '<div style="margin-top:8px; opacity:0.7;">WARNINGS:</div>';
         html += warnings.map(w => `<div>${escapeHtml(w)}</div>`).join('');
      }
      errorText.innerHTML = html;
    }
  } else if (type === 'success') {
    // Flash text area border purple to indicate success without taking up space
    if (grammarInput) {
      grammarInput.style.borderColor = 'var(--accent-purple)';
      setTimeout(() => grammarInput.style.borderColor = '', 1000);
    }
  }
}

// ── Validate ──────────────────────────────────────────
async function runValidation() {
  const grammar = grammarInput.value.trim();
  if (!grammar) {
    showAlert('error', 'Empty Input', ['Please enter a grammar before validating.']);
    return;
  }

  setLoading(true);
  try {
    const res = await fetch('/validate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ grammar })
    });
    const data = await res.json();

    if (data.valid) {
      showAlert('success', 'Grammar is Valid', [`Parsed ${data.preview.length} production rule(s): ${data.preview.join(' ; ')}`], data.warnings);
    } else {
      showAlert('error', 'Validation Failed', data.errors, data.warnings);
    }
  } catch (err) {
    showAlert('error', 'Network Error', [err.message]);
  } finally {
    setLoading(false);
  }
}

// ── Main Conversion ───────────────────────────────────
async function runConversion(type) {
  const grammar = grammarInput.value.trim();
  if (!grammar) {
    showAlert('error', 'Empty Input', ['Please enter a grammar first.']);
    return;
  }

  clearAlerts();
  setLoading(true);
  stopAutoPlay(type === 'cnf' ? 'cnf' : 'gnf');
  stopAutoPlay(type === 'cnf' ? 'gnf' : 'cnf');

  try {
    const res = await fetch(`/convert/${type}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ grammar })
    });
    const data = await res.json();

    if (!data.success) {
      showAlert('error', `${type.toUpperCase()} Conversion Failed`, data.errors, data.warnings || []);
      return;
    }

    if (data.warnings && data.warnings.length > 0) {
      showAlert('warning', 'Warnings', data.warnings);
    }

    // Store steps
    state[type].steps   = data.steps;
    state[type].current = 0;

    // Render
    renderSteps(type, data.steps);
    outputSection.classList.remove('hidden');
    switchTab(type);

    // Scroll to output
    setTimeout(() => {
      outputSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);

  } catch (err) {
    showAlert('error', 'Network Error', [err.message]);
  } finally {
    setLoading(false);
  }
}

// ── Render All Steps ──────────────────────────────────
function renderSteps(type, steps) {
  const container = $(`${type}-steps-container`);
  container.innerHTML = '';

  steps.forEach((step, idx) => {
    const card = buildStepCard(type, step, idx);
    container.appendChild(card);
    // Stagger animation delay
    card.style.animationDelay = `${idx * 80}ms`;
  });

  buildStepDots(type, steps.length);
  updateProgress(type, 0, steps.length);
  showOnlyStep(type, 0);
}

// ── Build Step Card ───────────────────────────────────
function buildStepCard(type, step, idx) {
  const isGnf = type === 'gnf';
  const card = document.createElement('div');
  card.className = `step-card${isGnf ? ' gnf-card' : ''}`;
  card.id = `${type}-card-${idx}`;

  const changedPill = step.changed
    ? `<span class="step-changed-pill pill-changed">Modified</span>`
    : `<span class="step-changed-pill pill-unchanged">— Unchanged</span>`;

  const beforeLines = (step.grammar_before || []).map(l => highlightLine(l, step.highlight || [], 'before')).join('\n');
  const afterLines  = (step.grammar_after  || []).map(l => highlightLine(l, step.highlight || [], 'after')).join('\n');

  const highlightsHtml = step.highlight && step.highlight.length
    ? `<div class="highlights-row">
        <span style="font-size:0.75rem;color:var(--text-muted)">Changed:</span>
        ${step.highlight.slice(0, 8).map(h => `<span class="hl-chip">${escapeHtml(h)}</span>`).join('')}
       </div>`
    : '';

  card.innerHTML = `
    <div class="step-card-header" role="button" aria-expanded="true" tabindex="0">
      <span class="step-card-title"><span class="step-number">Step ${idx + 1}</span> &mdash; ${escapeHtml(step.title)}</span>
      ${changedPill}
      <span class="step-chevron">▾</span>
    </div>
    <div class="step-card-body">
      <div class="grammar-compare">
        <div class="grammar-box before">
          <div class="grammar-box-label">Before</div>
          <div class="grammar-code">${beforeLines || '(empty)'}</div>
        </div>
        <div class="grammar-box after">
          <div class="grammar-box-label">After</div>
          <div class="grammar-code">${afterLines || '(empty)'}</div>
        </div>
      </div>
      ${highlightsHtml}
    </div>`;

  // Toggle collapse on header click
  const header = card.querySelector('.step-card-header');
  header.addEventListener('click', () => {
    card.classList.toggle('collapsed');
    header.setAttribute('aria-expanded', !card.classList.contains('collapsed'));
  });
  header.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); header.click(); }
  });

  return card;
}

// ── Highlight Grammar Lines ───────────────────────────
function highlightLine(line, highlights, side) {
  if (!highlights || highlights.length === 0) {
    return escapeHtml(line);
  }

  let result = escapeHtml(line);

  if (side === 'after') {
    const sorted = [...highlights].filter(Boolean).sort((a, b) => b.toString().length - a.toString().length);
    sorted.forEach(h => {
      const escaped = escapeHtml(h.toString());
      if (result.includes(escaped)) {
        // Regex ensures we only replace text outside existing HTML tags
        const regex = new RegExp(escaped.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![^<]*>)', 'g');
        result = result.replace(regex, `<span class="hl-new" title="${escaped} changed">${escaped}</span>`);
      }
    });
  }

  return result;
}

// ── Step Dots ─────────────────────────────────────────
function buildStepDots(type, count) {
  const container = $(`${type}-step-dots`);
  container.innerHTML = '';
  for (let i = 0; i < count; i++) {
    const dot = document.createElement('span');
    dot.className = `step-dot${type === 'gnf' ? ' gnf-dot' : ''}`;
    dot.title = `Step ${i + 1}`;
    dot.addEventListener('click', () => {
      state[type].current = i;
      showOnlyStep(type, i);
      updateProgress(type, i, state[type].steps.length);
    });
    container.appendChild(dot);
  }
}

// ── Show Only One Step (others hidden / collapsed) ────
function showOnlyStep(type, idx) {
  const cards = document.querySelectorAll(`#${type}-steps-container .step-card`);
  cards.forEach((card, i) => {
    if (i === idx) {
      card.classList.remove('collapsed');
      card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } else {
      card.classList.add('collapsed');
    }
  });

  updateProgress(type, idx, state[type].steps.length);
  updateNavButtons(type);
  updateDots(type, idx);
  updateDocumentation(type, idx);
}

// ── Update Documentation Panel ────────────────────────
function updateDocumentation(type, idx) {
  const docContainer = $('dynamic-documentation');
  const title = $('doc-title');
  const body = $('doc-body');
  
  if (!state[type].steps || state[type].steps.length === 0) return;
  const step = state[type].steps[idx];

  // Animate
  docContainer.classList.remove('animate-in');
  void docContainer.offsetWidth; // trigger reflow
  docContainer.classList.add('animate-in');

  title.textContent = `STEP ${idx + 1}: ${step.title.toUpperCase()}`;
  body.innerHTML = escapeHtml(step.explanation);
}

// ── Update Progress Bar ───────────────────────────────
function updateProgress(type, idx, total) {
  const pct = total > 0 ? Math.round(((idx + 1) / total) * 100) : 0;
  $(`${type}-progress-fill`).style.width = `${pct}%`;
  $(`${type}-step-label`).textContent = `Step ${idx + 1} of ${total}`;
  $(`${type}-step-pct`).textContent = `${pct}%`;
}

// ── Update Dots ───────────────────────────────────────
function updateDots(type, current) {
  const dots = document.querySelectorAll(`#${type}-step-dots .step-dot`);
  dots.forEach((dot, i) => {
    dot.classList.toggle('active', i === current);
    dot.classList.toggle('done', i < current);
  });
}

// ── Navigation ────────────────────────────────────────
function navigate(type, direction) {
  const s = state[type];
  const newIdx = s.current + direction;
  if (newIdx < 0 || newIdx >= s.steps.length) return;
  s.current = newIdx;
  showOnlyStep(type, newIdx);
}

function updateNavButtons(type) {
  const s = state[type];
  $(`${type}-prev`).disabled = s.current === 0;
  $(`${type}-next`).disabled = s.current >= s.steps.length - 1;
}

// ── Auto Play ─────────────────────────────────────────
function toggleAutoPlay(type) {
  const s = state[type];
  if (s.playing) {
    stopAutoPlay(type);
  } else {
    startAutoPlay(type);
  }
}

function startAutoPlay(type) {
  const s = state[type];
  if (s.steps.length === 0) return;
  s.playing = true;
  $(`${type}-autoplay`).textContent = 'Pause';
  $(`${type}-autoplay`).classList.add('playing');

  function tick() {
    if (s.current < s.steps.length - 1) {
      s.current++;
      showOnlyStep(type, s.current);
      s.timer = setTimeout(tick, 2200);
    } else {
      stopAutoPlay(type);
    }
  }

  s.timer = setTimeout(tick, 800);
}

function stopAutoPlay(type) {
  const s = state[type];
  s.playing = false;
  clearTimeout(s.timer);
  const btn = $(`${type}-autoplay`);
  if (btn) {
    btn.textContent = 'Auto Play';
    btn.classList.remove('playing');
  }
}

// ── Loading Overlay ───────────────────────────────────
function setLoading(on) {
  loadingOverlay.classList.toggle('hidden', !on);
}

// ── Tooltip ───────────────────────────────────────────
function handleTooltipOver(e) {
  const target = e.target;
  if (target.classList.contains('hl-new')) {
    tooltip.textContent = target.title || 'Changed in this step';
    tooltip.classList.add('visible');
    tooltip.removeAttribute('aria-hidden');
  } else if (target.dataset.tip) {
    tooltip.textContent = target.dataset.tip;
    tooltip.classList.add('visible');
    tooltip.removeAttribute('aria-hidden');
  }
}

function handleTooltipOut() {
  tooltip.classList.remove('visible');
  tooltip.setAttribute('aria-hidden', 'true');
}

function handleTooltipMove(e) {
  tooltip.style.left = `${e.clientX + 14}px`;
  tooltip.style.top  = `${e.clientY - 10}px`;
}

// ── Utilities ──────────────────────────────────────────
function escapeHtml(str) {
  if (typeof str !== 'string') str = String(str);
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
