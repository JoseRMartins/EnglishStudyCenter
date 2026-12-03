/* Guided Audio — player de eventos (docs/modules/GUIDED_AUDIO.md, docs/DESIGN.md 3.7, 3.9 e 4.1).
 *
 * Máquina de estados: idle → playing → (gap | waiting) → … → done, com paused e error.
 *   playing  clipe tocando (🎧 Ouça ou ✅ Confira, conforme o evento)
 *   waiting  pausa de resposta (🗣️ Sua vez), com contagem regressiva
 *   gap      intervalo mínimo entre clipes ou entre faixas (silêncio)
 * Um único HTMLAudioElement e um único timer ativos. Cada navegação incrementa
 * `gen`; callbacks de uma geração antiga são ignorados, então não há
 * sobreposição de som nem avanço fantasma. Auto avanço só no término real do
 * áudio, da pausa ou do intervalo.
 *
 * Dois modos na mesma tela 11A-4: "lesson" (faixas da aula) e "immersion"
 * (as frases em inglês da aula, sem português nem pausas, 3 s entre frases).
 * Tempos, estados, palavras e significados já chegam resolvidos pelo servidor.
 *
 * Progresso (3.7): mapa de blocos (concluído em menta, atual com halo),
 * pontinhos das faixas do bloco e contadores em pílula. Números contam até o
 * valor novo com um pulo de escala; barras crescem por transição de largura;
 * com prefers-reduced-motion, tudo vai direto ao valor, só troca de cor.
 */
(() => {
  'use strict';

  const root = document.getElementById('ga-player');
  const dataEl = document.getElementById('ga-data');
  if (!root || !dataEl) return;
  const cfg = JSON.parse(dataEl.textContent);
  const timing = cfg.timing;

  const $ = (id) => document.getElementById(id);
  const el = {
    body: $('ga-body'),
    modeLesson: $('ga-mode-lesson'), modeImm: $('ga-mode-immersion'),
    countDone: $('ga-count-done'), countDoneWord: $('ga-count-done-word'), countLeft: $('ga-count-left'), countTotal: $('ga-count-total'), countUnit: $('ga-count-unit'),
    mapWrap: $('ga-map-wrap'), map: $('ga-map'), mapFill: $('ga-map-fill'),
    dotsRow: $('ga-dots-row'), dots: $('ga-dots'), dotsUnit: $('ga-dots-unit'), dotPos: $('ga-dot-pos'), dotTotal: $('ga-dot-total'),
    state: $('ga-state'), stateIcon: $('ga-state-icon'), stateText: $('ga-state-text'), stateSec: $('ga-state-seconds'),
    countdown: $('ga-countdown'), countdownFill: $('ga-countdown-fill'),
    transcript: $('ga-transcript'), lang: $('ga-lang'), text: $('ga-text'), gloss: $('ga-gloss'), transcriptOff: $('ga-transcript-off'),
    start: $('ga-start'), begin: $('ga-begin'), restart: $('ga-restart'),
    prev: $('ga-prev'), toggle: $('ga-toggle'), toggleIcon: $('ga-toggle-icon'), next: $('ga-next'),
    repeat: $('ga-repeat'), skip: $('ga-skip'),
    error: $('ga-error'), errorText: $('ga-error-text'), retry: $('ga-retry'),
    multGroup: $('ga-mult-group'), transcriptToggle: $('ga-transcript-toggle'),
    barSticker: $('ga-bar-sticker'), barGlyph: $('ga-bar-glyph'), action: $('ga-action'), meaning: $('ga-meaning'),
    whereUnit: $('ga-where-unit'), pos: $('ga-pos'), total: $('ga-total'), bpos: $('ga-bpos'), btotal: $('ga-btotal'),
    blockDone: $('ga-block-done'),
    victory: $('ga-victory'), victoryTitle: $('ga-victory-title'), victoryStats: $('ga-victory-stats'),
    confetti: $('ga-confetti'), again: $('ga-again'),
  };

  const PREFS_KEY = 'esc.guided_audio.prefs.v2';
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const LISTEN_TEXT = {
    instruction: 'Ouça a instrução',
    model: 'Ouça o modelo',
    cue: 'Ouça a pista',
    answer: 'Ouça',
  };
  const TONES = {
    idle: '▶', listen: '🎧', turn: '🗣️', check: '✅', error: '✗', paused: '⏸', next: '⏭',
  };
  // Adesivo do player na cor do estado; em Ouça e no início, o ícone de fones.
  const STICKER_GLYPH = { turn: '🗣', check: '✓', error: '✗', paused: '❚❚', next: '»' };
  const SVG_NS = 'http://www.w3.org/2000/svg';

  const blockIndexOf = (items) => {
    const order = [];
    return items.map((it) => {
      let k = order.indexOf(it.block_id);
      if (k < 0) { order.push(it.block_id); k = order.length - 1; }
      return k;
    });
  };

  // Blocos da sessão, na ordem: título, primeiro item e quantos itens.
  const blockList = (items, blocks) => {
    const out = [];
    items.forEach((it, i) => {
      const b = blocks[i];
      if (!out[b]) out[b] = { id: it.block_id, title: it.block_title, first: i, count: 0 };
      out[b].count += 1;
    });
    return out;
  };

  const sessions = {
    lesson: {
      items: cfg.tracks,
      index: cfg.start_index || 0,
      done: new Set(cfg.tracks.map((t, i) => (cfg.done.includes(t.id) ? i : -1)).filter((i) => i >= 0)),
      studyMs: cfg.study_ms || 0,
      unit: ['faixa', 'faixas'],
      gapMs: () => timing.between_tracks_s * 1000 * S.prefs.mult,
    },
    immersion: {
      items: null,
      index: cfg.immersion.index || 0,
      done: new Set(),
      studyMs: cfg.immersion.study_ms || 0,
      unit: ['frase', 'frases'],
      gapMs: () => (sessions.immersion.gapS || 3) * 1000,
      gapS: null,
    },
  };
  sessions.lesson.blocks = blockIndexOf(cfg.tracks);
  sessions.lesson.blockList = blockList(cfg.tracks, sessions.lesson.blocks);
  for (let i = 0; i < sessions.immersion.index; i += 1) sessions.immersion.done.add(i);

  const S = {
    mode: 'lesson',
    state: 'idle',       // idle | playing | waiting | gap | paused | done | error
    pausedFrom: null,    // playing | waiting | gap
    events: null,
    eventIndex: 0,
    gen: 0,
    timer: null,         // {id, endsAt, total, remaining, kind, gen, onDone}
    raf: null,
    activeSince: null,   // performance.now() do início do trecho contado como estudo
    started: false,
    prefs: loadPrefs(),
    cache: new Map(),
    tone: 'idle',
    mapDone: null,       // blocos já concluídos no último desenho do mapa (para o "pop")
  };
  const cur = () => sessions[S.mode];

  const audio = new Audio();
  audio.preload = 'auto';
  if ('preservesPitch' in audio) audio.preservesPitch = true;
  let playing = null; // {gen, eventIndex} do clipe em curso
  let words = [];     // spans da transcrição do clipe atual
  let currentEvent = null;

  // ---------------------------------------------------------------- prefs

  function loadPrefs() {
    const d = { rate: 1, mult: 1, transcript: true };
    try {
      const p = JSON.parse(localStorage.getItem(PREFS_KEY) || '{}');
      if ([0.75, 1, 1.25].includes(p.rate)) d.rate = p.rate;
      if ([1, 2, 3].includes(p.mult)) d.mult = p.mult;
      if (typeof p.transcript === 'boolean') d.transcript = p.transcript;
    } catch (_) { /* preferências corrompidas: padrão */ }
    return d;
  }

  function savePrefs() {
    try { localStorage.setItem(PREFS_KEY, JSON.stringify(S.prefs)); } catch (_) { /* sem storage */ }
  }

  function applyPrefsToUI() {
    for (const r of document.querySelectorAll('input[name="ga-rate"]')) r.checked = Number(r.value) === S.prefs.rate;
    for (const r of document.querySelectorAll('input[name="ga-mult"]')) r.checked = Number(r.value) === S.prefs.mult;
    el.transcriptToggle.checked = S.prefs.transcript;
  }

  // ---------------------------------------------------------------- tempo estudado

  const ACTIVE = new Set(['playing', 'waiting', 'gap']);

  function accrue() {
    const now = performance.now();
    if (S.activeSince !== null) cur().studyMs += Math.max(0, Math.round(now - S.activeSince));
    S.activeSince = ACTIVE.has(S.state) ? now : null;
  }

  function setState(st) {
    accrue();
    S.state = st;
    S.activeSince = ACTIVE.has(st) ? performance.now() : null;
    root.dataset.state = st;
  }

  // ---------------------------------------------------------------- rede

  async function loadEvents(i) {
    const item = cur().items[i];
    if (S.mode === 'immersion') return item.events;
    if (S.cache.has(item.id)) return S.cache.get(item.id);
    const resp = await fetch(cfg.item_url.replace('__ID__', encodeURIComponent(item.id)), { headers: { Accept: 'application/json' } });
    if (!resp.ok) throw new Error(`faixa ${item.id}: HTTP ${resp.status}`);
    const data = await resp.json();
    if (data.revision !== cfg.revision) throw new Error('revision');
    S.cache.set(item.id, data.events);
    return data.events;
  }

  async function loadImmersion() {
    const imm = sessions.immersion;
    if (imm.items) return;
    const resp = await fetch(cfg.immersion_url, { headers: { Accept: 'application/json' } });
    if (!resp.ok) throw new Error(`imersão: HTTP ${resp.status}`);
    const data = await resp.json();
    if (data.revision !== cfg.revision) throw new Error('revision');
    imm.items = data.items;
    imm.gapS = data.gap_s;
    imm.blocks = blockIndexOf(data.items);
    imm.blockList = blockList(data.items, imm.blocks);
    if (imm.index >= imm.items.length) { imm.index = 0; imm.done.clear(); }
  }

  function position() {
    const les = sessions.lesson;
    const imm = sessions.immersion;
    return {
      track: les.items[les.index].id,
      done: les.items.filter((_t, i) => les.done.has(i)).map((t) => t.id),
      study_ms: les.studyMs,
      imm: { index: imm.index, study_ms: imm.studyMs },
    };
  }

  function saveProgress(completed = false, keepalive = false) {
    accrue();
    const body = { revision: cfg.revision, position: position(), completed: !!completed };
    fetch(cfg.progress_url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      keepalive,
    }).then((resp) => {
      if (resp.status === 409) showError('Esta aula foi atualizada. Recarregue a página para continuar.', false);
    }).catch(() => { /* progresso é conveniência; a aula segue */ });
  }

  // ---------------------------------------------------------------- UI: estado (DESIGN 3.9)

  function setBadge(tone, text) {
    S.tone = tone;
    el.state.dataset.tone = tone;
    el.stateIcon.textContent = TONES[tone] || '';
    el.stateText.textContent = text;
    el.stateSec.hidden = tone !== 'turn';
    el.countdown.hidden = tone !== 'turn';
    el.transcript.dataset.tone = tone;
    el.lang.dataset.tone = tone;
    el.barSticker.dataset.tone = tone;
    el.barGlyph.textContent = STICKER_GLYPH[tone] || '';
  }

  // ---------------------------------------------------------------- números e barras animados (DESIGN 3.7)

  const numAnims = new WeakMap();
  const COUNT_MS = 500;
  const COUNT_STEP_MS = 25;

  // Conta do valor mostrado até `to` em ~500 ms, com um pulo de escala; sem movimento, vai direto.
  // Passos por setTimeout (e não requestAnimationFrame), para o número chegar ao valor final
  // mesmo com a aba em segundo plano.
  function setNumber(node, to) {
    const from = Number(node.dataset.value);
    if (from === to && numAnims.has(node)) return; // já está contando até este valor
    node.dataset.value = String(to);
    const old = numAnims.get(node);
    if (old) { clearTimeout(old); numAnims.delete(node); }
    if (!Number.isFinite(from) || from === to || reduceMotion.matches) {
      node.textContent = String(to);
      return;
    }
    node.classList.remove('bump');
    void node.offsetWidth; // reinicia o pulo
    node.classList.add('bump');
    const t0 = performance.now();
    const step = () => {
      const k = Math.min(1, (performance.now() - t0) / COUNT_MS);
      const eased = 1 - (1 - k) ** 3;
      node.textContent = String(Math.round(from + (to - from) * eased));
      if (k < 1) numAnims.set(node, setTimeout(step, COUNT_STEP_MS));
      else numAnims.delete(node);
    };
    step();
  }

  // ---------------------------------------------------------------- UI: rótulo da faixa e posição

  function renderLabel(ev) {
    const item = cur().items[cur().index];
    const meaning = ev && ev.gloss ? `“${ev.gloss}”` : item.subject;
    el.action.textContent = meaning ? `${item.action}:` : item.action;
    el.meaning.textContent = meaning || '';
  }

  function renderWhere() {
    const s = cur();
    const imm = S.mode === 'immersion';
    el.whereUnit.textContent = imm ? 'Frase' : 'Faixa';
    setNumber(el.pos, s.index + 1);
    setNumber(el.total, s.items.length);
    setNumber(el.bpos, s.blocks[s.index] + 1);
    setNumber(el.btotal, s.blockList.length);
  }

  function renderControls() {
    const s = cur();
    const st = S.state;
    const pauseLike = st === 'waiting' || (st === 'paused' && S.pausedFrom === 'waiting');
    const imm = S.mode === 'immersion';
    el.skip.hidden = imm || !(pauseLike && S.timer && S.timer.kind === 'pause');
    el.prev.disabled = s.index === 0;
    el.next.disabled = s.index >= s.items.length - 1;
    const showPlay = !S.started || st === 'paused' || st === 'done' || st === 'error';
    el.toggleIcon.className = `tp ${showPlay ? 'tp-play' : 'tp-pause'}`;
    let label = 'Pausar';
    if (!S.started) label = imm ? 'Começar a imersão' : 'Começar a aula';
    else if (st === 'paused') label = 'Continuar';
    el.toggle.setAttribute('aria-label', label);
    el.toggle.disabled = S.started && (st === 'error' || st === 'done');
    el.repeat.setAttribute('aria-label', imm ? 'Repetir frase' : 'Repetir faixa');
    el.prev.setAttribute('aria-label', imm ? 'Frase anterior' : 'Faixa anterior');
    el.next.setAttribute('aria-label', imm ? 'Próxima frase' : 'Próxima faixa');
    el.multGroup.hidden = imm;
    el.modeLesson.setAttribute('aria-pressed', String(!imm));
    el.modeImm.setAttribute('aria-pressed', String(imm));
    root.dataset.mode = S.mode;
  }

  // ---------------------------------------------------------------- UI: mapa de blocos, pontinhos e contadores (DESIGN 3.7)

  function blockIsDone(s, b) {
    const blk = s.blockList[b];
    for (let k = blk.first; k < blk.first + blk.count; k += 1) if (!s.done.has(k)) return false;
    return true;
  }

  function checkMark() {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('class', 'node-check');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    const path = document.createElementNS(SVG_NS, 'path');
    path.setAttribute('d', 'M5 12.5l4.5 4.5L19 7.5');
    svg.appendChild(path);
    return svg;
  }

  function buildMap() {
    const s = cur();
    el.map.replaceChildren();
    el.mapWrap.style.setProperty('--n', String(s.blockList.length));
    s.blockList.forEach((blk, b) => {
      const li = document.createElement('li');
      li.className = 'map-item';
      li.dataset.block = String(b);
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'map-node';
      btn.title = blk.title;
      const dot = document.createElement('span');
      dot.className = 'node-dot';
      const num = document.createElement('span');
      num.className = 'node-num';
      num.textContent = String(b + 1);
      dot.append(num, checkMark());
      btn.appendChild(dot);
      btn.addEventListener('click', () => {
        const ss = cur();
        const bk = ss.blockList[b];
        let i = bk.first;
        while (i < bk.first + bk.count - 1 && ss.done.has(i)) i += 1;
        go(i);
      });
      const name = document.createElement('span');
      name.className = 'map-name';
      name.textContent = blk.title;
      name.setAttribute('aria-hidden', 'true');
      li.append(btn, name);
      el.map.appendChild(li);
    });
    S.mapDone = null;
    el.mapFill.style.width = '0%';
  }

  function renderMap() {
    const s = cur();
    const n = s.blockList.length;
    const current = s.blocks[s.index];
    const doneNow = new Set();
    let lead = 0;
    s.blockList.forEach((_b, b) => { if (blockIsDone(s, b)) doneNow.add(b); });
    while (lead < n && doneNow.has(lead)) lead += 1;
    el.map.querySelectorAll('.map-item').forEach((li, b) => {
      const isDone = doneNow.has(b);
      const isCur = b === current;
      li.classList.toggle('is-done', isDone);
      li.classList.toggle('is-current', isCur);
      const btn = li.firstChild;
      const state = isDone ? 'concluído' : (isCur ? 'atual' : 'a fazer');
      btn.setAttribute('aria-label', `Bloco ${b + 1} de ${n}: ${s.blockList[b].title} (${state})`);
      if (isCur) btn.setAttribute('aria-current', 'step');
      else btn.removeAttribute('aria-current');
      if (S.mapDone && isDone && !S.mapDone.has(b)) {
        li.classList.remove('pop');
        void li.offsetWidth;
        li.classList.add('pop');
      }
    });
    S.mapDone = doneNow;
    // A linha menta vai do primeiro nó até o último bloco concluído em sequência e entra no nó atual.
    let fillTo = lead - 1 + (lead < n && current === lead ? 1 : 0);
    fillTo = Math.max(0, Math.min(n - 1, fillTo));
    el.mapFill.style.width = n > 1 ? `${(100 * fillTo) / (n - 1)}%` : '0%';
  }

  function renderDots() {
    const s = cur();
    const b = s.blocks[s.index];
    const blk = s.blockList[b];
    const imm = S.mode === 'immersion';
    if (el.dots.dataset.key !== `${S.mode}:${b}`) {
      el.dots.dataset.key = `${S.mode}:${b}`;
      el.dots.replaceChildren();
      for (let k = 0; k < blk.count; k += 1) {
        const i = blk.first + k;
        const d = document.createElement('button');
        d.type = 'button';
        d.className = 'track-dot';
        d.dataset.index = String(i);
        const title = imm ? s.items[i].title : `Faixa ${i + 1}: ${s.items[i].title}`;
        d.title = title;
        d.setAttribute('aria-label', title);
        d.addEventListener('click', () => go(i));
        el.dots.appendChild(d);
      }
      el.dots.setAttribute('aria-label', imm ? 'Frases do bloco' : 'Faixas do bloco');
    }
    el.dots.querySelectorAll('.track-dot').forEach((d) => {
      const i = Number(d.dataset.index);
      d.classList.toggle('is-done', s.done.has(i));
      const isCur = i === s.index;
      d.classList.toggle('is-current', isCur);
      if (isCur) d.setAttribute('aria-current', 'step');
      else d.removeAttribute('aria-current');
    });
    el.dotsUnit.textContent = imm ? 'frase' : 'faixa';
    setNumber(el.dotPos, s.index - blk.first + 1);
    setNumber(el.dotTotal, blk.count);
  }

  function renderCounters() {
    const s = cur();
    const n = s.items.length;
    const k = s.done.size;
    setNumber(el.countDone, k);
    el.countDoneWord.textContent = k === 1 ? 'feita' : 'feitas';
    setNumber(el.countLeft, n - k);
    setNumber(el.countTotal, n);
    el.countUnit.textContent = n === 1 ? s.unit[0] : s.unit[1];
  }

  function renderProgress() {
    renderMap();
    renderDots();
    renderCounters();
    renderWhere();
  }

  function dotAt(i) {
    return el.dots.querySelector(`.track-dot[data-index="${i}"]`);
  }

  // ---------------------------------------------------------------- celebrações (DESIGN 3.7)

  function celebrateItem(i) {
    const seg = dotAt(i);
    if (!seg) return;
    seg.classList.remove('pop');
    void seg.offsetWidth; // reinicia a animação
    seg.classList.add('pop');
    if (reduceMotion.matches) return;
    const host = el.dotsRow;
    const hostBox = host.getBoundingClientRect();
    const box = seg.getBoundingClientRect();
    const fx = document.createElement('div');
    fx.className = 'burst';
    fx.setAttribute('aria-hidden', 'true');
    fx.style.left = `${box.left - hostBox.left + box.width / 2}px`;
    fx.style.top = `${box.top - hostBox.top + box.height / 2}px`;
    const tick = document.createElement('span');
    tick.className = 'burst-check';
    tick.textContent = '✓';
    fx.appendChild(tick);
    for (let k = 0; k < 8; k += 1) {
      const star = document.createElement('span');
      star.className = 'burst-star';
      star.textContent = '★';
      const ang = (Math.PI * 2 * k) / 8 + Math.random() * 0.5;
      const dist = 26 + Math.random() * 16;
      star.style.setProperty('--dx', `${Math.cos(ang) * dist}px`);
      star.style.setProperty('--dy', `${Math.sin(ang) * dist}px`);
      fx.appendChild(star);
    }
    host.appendChild(fx);
    setTimeout(() => fx.remove(), 950);
  }

  let blockDoneTimer = null;
  function maybeCelebrateBlock(i) {
    const s = cur();
    const b = s.blocks[i];
    const all = s.blocks.every((bb, k) => bb !== b || s.done.has(k));
    if (!all) return;
    el.blockDone.hidden = false;
    el.blockDone.classList.remove('pop-in');
    void el.blockDone.offsetWidth;
    el.blockDone.classList.add('pop-in');
    clearTimeout(blockDoneTimer);
    blockDoneTimer = setTimeout(() => { el.blockDone.hidden = true; }, 2600);
  }

  function formatStudy(ms) {
    const sec = Math.round(ms / 1000);
    if (sec < 60) return `${sec} s`;
    const min = Math.round(sec / 60);
    if (min < 60) return `${min} min`;
    return `${Math.floor(min / 60)} h ${String(min % 60).padStart(2, '0')} min`;
  }

  function showVictory(doneCount, total, studyMs) {
    const [, many] = cur().unit;
    el.victoryTitle.textContent = S.mode === 'immersion' ? 'Imersão concluída!' : 'Aula concluída!';
    const items = doneCount >= total ? `${total} ${many}` : `${doneCount} de ${total} ${many} ouvidas até o fim`;
    el.victoryStats.textContent = `${items} · ${formatStudy(studyMs)} de estudo`;
    el.body.hidden = true;
    el.victory.hidden = false;
    el.confetti.replaceChildren();
    if (!reduceMotion.matches) {
      for (let k = 0; k < 36; k += 1) {
        const c = document.createElement('span');
        c.className = `confetto c${k % 3}`;
        c.style.setProperty('--x', `${Math.random() * 100}%`);
        c.style.setProperty('--d', `${Math.round(Math.random() * 250)}ms`);
        c.style.setProperty('--r', `${Math.round(Math.random() * 540 - 270)}deg`);
        el.confetti.appendChild(c);
      }
      setTimeout(() => el.confetti.replaceChildren(), 1400);
    }
    el.victoryTitle.focus();
  }

  function hideVictory() {
    el.victory.hidden = true;
    el.body.hidden = false;
  }

  // ---------------------------------------------------------------- transcrição sincronizada

  function clearTranscript() {
    currentEvent = null;
    words = [];
    el.text.replaceChildren();
    el.gloss.textContent = '';
    el.gloss.hidden = true;
    el.transcript.hidden = true;
    el.lang.hidden = true;
    el.transcriptOff.hidden = S.prefs.transcript || !S.started;
  }

  function showTranscript(ev) {
    currentEvent = ev;
    words = [];
    el.text.replaceChildren();
    el.transcriptOff.hidden = S.prefs.transcript;
    if (!S.prefs.transcript) { el.transcript.hidden = true; el.lang.hidden = true; return; }
    const en = ev.lang === 'en-US';
    el.lang.hidden = false;
    el.lang.textContent = en ? 'EN' : 'PT';
    el.lang.dataset.lang = en ? 'en' : 'pt';
    el.text.lang = ev.lang;
    el.text.dataset.lang = en ? 'en' : 'pt';
    ev.words.forEach((w, k) => {
      if (k) el.text.appendChild(document.createTextNode(' '));
      const span = document.createElement('span');
      span.className = 'w';
      span.textContent = w.w;
      el.text.appendChild(span);
      words.push({ el: span, s: w.s });
    });
    // Significado em PT abaixo da frase em inglês (campo gloss), quando houver.
    el.gloss.textContent = en && ev.gloss ? ev.gloss : '';
    el.gloss.hidden = !(en && ev.gloss);
    el.transcript.hidden = false;
  }

  function revealWords(p, final) {
    let last = -1;
    words.forEach((w, k) => {
      const on = final || w.s <= p;
      w.el.classList.toggle('is-on', on);
      if (on) last = k;
    });
    words.forEach((w, k) => w.el.classList.toggle('is-now', !final && k === last));
  }

  function syncWords() {
    if (S.state !== 'playing' || !currentEvent) return;
    const durMs = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration * 1000 : (currentEvent.duration_ms || 1);
    const speech = Math.max(1, durMs - timing.lead_in_ms - timing.tail_ms);
    const p = Math.min(1, Math.max(0, (audio.currentTime * 1000 - timing.lead_in_ms) / speech));
    revealWords(p, false);
    S.raf = requestAnimationFrame(syncWords);
  }

  // ---------------------------------------------------------------- timer

  function stopRaf() {
    if (S.raf) cancelAnimationFrame(S.raf);
    S.raf = null;
  }

  function clearTimer() {
    if (S.timer) clearTimeout(S.timer.id);
    S.timer = null;
    stopRaf();
  }

  function armTimer(ms, kind, onDone) {
    const gen = S.gen;
    const t = S.timer && S.timer.kind === kind && S.timer.gen === gen && S.timer.onDone === onDone
      ? S.timer : { total: ms, kind, gen, onDone };
    t.remaining = ms;
    t.endsAt = performance.now() + ms;
    t.id = setTimeout(() => {
      if (gen !== S.gen || S.timer !== t) return;
      S.timer = null;
      stopRaf();
      t.onDone();
    }, ms);
    S.timer = t;
    if (kind === 'pause') countdown();
  }

  function countdown() {
    const t = S.timer;
    if (!t || t.kind !== 'pause') return;
    const left = S.state === 'paused' ? t.remaining : Math.max(0, t.endsAt - performance.now());
    el.countdownFill.style.width = `${Math.max(0, Math.min(100, (100 * left) / t.total))}%`;
    el.stateSec.textContent = `${Math.ceil(left / 1000)} s`;
    if (S.state === 'waiting') S.raf = requestAnimationFrame(countdown);
  }

  // ---------------------------------------------------------------- fluxo

  function cancel() {
    S.gen += 1;
    S.pausedFrom = null;
    playing = null;
    audio.pause();
    clearTimer();
  }

  async function startItem(i) {
    cancel();
    hideError();
    hideVictory();
    const s = cur();
    s.index = i;
    S.events = null;
    S.eventIndex = 0;
    const gen = S.gen;
    setState('playing');
    renderProgress();
    renderLabel(null);
    renderControls();
    clearTranscript();
    setBadge('idle', 'Carregando…');
    saveProgress(false);
    let events;
    try {
      events = await loadEvents(i);
    } catch (err) {
      if (gen !== S.gen) return;
      failed(err.message === 'revision'
        ? 'Esta aula foi atualizada. Recarregue a página para continuar.'
        : 'Não foi possível carregar esta faixa.', err.message !== 'revision');
      return;
    }
    if (gen !== S.gen) return;
    S.events = events;
    runEvent();
  }

  function playClip(ev) {
    const gen = S.gen;
    playing = { gen, eventIndex: S.eventIndex };
    audio.defaultPlaybackRate = S.prefs.rate; // trocar src volta ao padrão
    audio.src = ev.url;
    audio.playbackRate = S.prefs.rate;
    const p = audio.play();
    if (p && p.catch) p.catch((err) => { if (err && err.name !== 'AbortError') mediaFailed(gen); });
    stopRaf();
    S.raf = requestAnimationFrame(syncWords);
  }

  function listenBadge(ev) {
    if (ev.state === 'check') return ['check', 'Confira'];
    if (S.mode === 'immersion') return ['listen', 'Ouça'];
    return ['listen', LISTEN_TEXT[ev.role] || 'Ouça'];
  }

  function runEvent() {
    if (S.eventIndex >= S.events.length) { itemEnded(); return; }
    const ev = S.events[S.eventIndex];
    if (ev.type === 'play') {
      setState('playing');
      setBadge(...listenBadge(ev));
      renderLabel(ev);
      showTranscript(ev);
      playClip(ev);
    } else {
      setState('waiting');
      setBadge('turn', 'Sua vez: fale agora');
      // O texto do cue continua visível; a resposta só aparece quando o áudio dela tocar.
      armTimer(ev.seconds * 1000 * S.prefs.mult, 'pause', advance);
    }
    renderControls();
  }

  function advance() {
    S.eventIndex += 1;
    runEvent();
  }

  function clipEnded() {
    stopRaf();
    revealWords(1, true);
    const ev = S.events[S.eventIndex];
    const hasNext = S.eventIndex + 1 < S.events.length;
    if (hasNext && ev.gap_after_s > 0) {
      setState('gap');
      armTimer(ev.gap_after_s * 1000 * S.prefs.mult, 'gap', advance);
      renderControls();
    } else {
      advance();
    }
  }

  function itemEnded() {
    const s = cur();
    const i = s.index;
    s.done.add(i);
    renderProgress();
    celebrateItem(i);
    maybeCelebrateBlock(i);
    if (s.done.size >= s.items.length || i >= s.items.length - 1) {
      finish();
      return;
    }
    setState('gap');
    setBadge('next', S.mode === 'immersion' ? 'Próxima frase…' : 'Próxima faixa…');
    armTimer(s.gapMs(), 'gap', () => startItem(i + 1));
    renderControls();
    saveProgress(false);
  }

  function finish() {
    const s = cur();
    setState('done');
    renderProgress();
    renderControls();
    showVictory(s.done.size, s.items.length, s.studyMs);
    // A próxima visita começa do início; a vitória já mostrou o que foi feito agora.
    s.index = 0;
    s.studyMs = 0;
    s.done = new Set();
    saveProgress(S.mode === 'lesson');
  }

  function failed(text, retry) {
    playing = null;
    audio.pause();
    clearTimer();
    setState('error');
    setBadge('error', 'O áudio parou');
    showError(text, retry);
    renderControls();
  }

  function mediaFailed(gen) {
    if (gen !== S.gen) return;
    failed('Não foi possível tocar este áudio. Confira se o servidor local está aberto e tente de novo.', true);
  }

  function showError(text, retry = true) {
    el.errorText.textContent = text;
    el.retry.hidden = !retry;
    el.error.hidden = false;
  }

  function hideError() {
    el.error.hidden = true;
  }

  audio.addEventListener('ended', () => {
    if (!playing || playing.gen !== S.gen || playing.eventIndex !== S.eventIndex || S.state !== 'playing') return;
    playing = null;
    clipEnded();
  });
  audio.addEventListener('error', () => {
    if (!playing || playing.gen !== S.gen) return;
    mediaFailed(S.gen);
  });

  // ---------------------------------------------------------------- comandos

  function pause() {
    if (S.state === 'playing' && playing) {
      audio.pause();
      stopRaf();
    } else if ((S.state === 'waiting' || S.state === 'gap') && S.timer) {
      clearTimeout(S.timer.id);
      S.timer.remaining = Math.max(0, S.timer.endsAt - performance.now());
      stopRaf();
    } else {
      return;
    }
    S.pausedFrom = S.state;
    S.pausedTone = [S.tone, el.stateText.textContent];
    setState('paused');
    setBadge('paused', 'Pausado');
    if (S.pausedFrom === 'waiting') { el.countdown.hidden = false; countdown(); }
    renderControls();
  }

  function resume() {
    if (S.state !== 'paused') return;
    const from = S.pausedFrom;
    S.pausedFrom = null;
    const [tone, text] = S.pausedTone || ['listen', 'Ouça'];
    if (from === 'playing') {
      setState('playing');
      setBadge(tone, text);
      const gen = S.gen;
      audio.playbackRate = S.prefs.rate;
      const p = audio.play();
      if (p && p.catch) p.catch((err) => { if (err && err.name !== 'AbortError') mediaFailed(gen); });
      S.raf = requestAnimationFrame(syncWords);
    } else if (S.timer) {
      setState(from);
      setBadge(tone, text);
      armTimer(S.timer.remaining, S.timer.kind, S.timer.onDone);
    }
    renderControls();
  }

  function toggle() {
    if (S.state === 'paused') resume();
    else if (ACTIVE.has(S.state)) pause();
  }

  function skipPause() {
    const t = S.timer;
    if (!t || t.kind !== 'pause') return;
    if (!(S.state === 'waiting' || (S.state === 'paused' && S.pausedFrom === 'waiting'))) return;
    clearTimer();
    S.pausedFrom = null;
    advance();
  }

  function retry() {
    hideError();
    if (S.events) runEvent();
    else startItem(cur().index);
  }

  function begin(i) {
    S.started = true;
    el.start.hidden = true;
    startItem(i);
  }

  function go(i) {
    if (!S.started) begin(i);
    else startItem(i);
  }

  function restart() {
    const s = cur();
    s.done.clear();
    s.studyMs = 0;
    s.index = 0;
    begin(0);
  }

  async function setMode(mode) {
    if (mode === S.mode && S.started) return;
    cancel();
    accrue();
    if (S.started) saveProgress(false);
    const prev = S.mode;
    S.mode = mode;
    if (mode === 'immersion') {
      try {
        await loadImmersion();
      } catch (err) {
        S.mode = prev;
        failed(err.message === 'revision'
          ? 'Esta aula foi atualizada. Recarregue a página para continuar.'
          : 'Não foi possível carregar o modo imersão.', false);
        return;
      }
    }
    el.blockDone.hidden = true;
    buildMap();
    renderProgress();
    begin(cur().index);
  }

  // ---------------------------------------------------------------- ligações

  el.begin.addEventListener('click', () => begin(cur().index));
  el.restart.addEventListener('click', restart);
  el.toggle.addEventListener('click', () => { if (!S.started) begin(cur().index); else toggle(); });
  el.prev.addEventListener('click', () => { if (cur().index > 0) startItem(cur().index - 1); });
  el.next.addEventListener('click', () => { if (cur().index < cur().items.length - 1) startItem(cur().index + 1); });
  el.repeat.addEventListener('click', () => startItem(cur().index));
  el.skip.addEventListener('click', skipPause);
  el.retry.addEventListener('click', retry);
  el.again.addEventListener('click', () => { cur().done.clear(); cur().studyMs = 0; begin(0); });
  el.modeLesson.addEventListener('click', () => setMode('lesson'));
  el.modeImm.addEventListener('click', () => setMode('immersion'));

  for (const r of document.querySelectorAll('input[name="ga-rate"]')) {
    r.addEventListener('change', () => {
      S.prefs.rate = Number(r.value);
      audio.defaultPlaybackRate = S.prefs.rate;
      audio.playbackRate = S.prefs.rate;
      savePrefs();
    });
  }
  for (const r of document.querySelectorAll('input[name="ga-mult"]')) {
    r.addEventListener('change', () => { S.prefs.mult = Number(r.value); savePrefs(); });
  }
  el.transcriptToggle.addEventListener('change', () => {
    S.prefs.transcript = el.transcriptToggle.checked;
    savePrefs();
    if (currentEvent) {
      const ev = currentEvent;
      showTranscript(ev);
      if (S.state !== 'playing') revealWords(1, true);
    } else {
      clearTranscript();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = (e.target && e.target.tagName) || '';
    const onControl = ['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA', 'A'].includes(tag);
    const k = e.key.toLowerCase();
    if (k === 't') { el.transcriptToggle.click(); return; }
    if (k === 'i' && !el.modeImm.disabled) { setMode(S.mode === 'immersion' ? 'lesson' : 'immersion'); return; }
    if (!S.started || !el.victory.hidden) return;
    if (k === 'k' || (k === ' ' && !onControl)) { e.preventDefault(); toggle(); }
    else if (k === 'n') el.next.click();
    else if (k === 'p') el.prev.click();
    else if (k === 'r') el.repeat.click();
    else if (k === 's') skipPause();
  });

  // Sair da página: parar o som e guardar onde parou.
  window.addEventListener('pagehide', () => {
    if (S.started && S.state !== 'done') saveProgress(false, true);
    cancel();
  });

  // Exposto só para os testes no navegador (estado atual, sem controlar nada).
  root.gaDebug = () => ({
    mode: S.mode, state: S.state, index: cur().index, eventIndex: S.eventIndex,
    done: [...cur().done], studyMs: cur().studyMs, timer: S.timer && { kind: S.timer.kind, total: S.timer.total },
  });

  applyPrefsToUI();
  buildMap();
  // Ao abrir a página, contadores e linha do mapa partem de zero até o valor salvo (uma vez só).
  // setTimeout, e não requestAnimationFrame, para valer também com a aba em segundo plano.
  setTimeout(renderProgress, 60);
  renderDots();
  renderLabel(null);
  renderControls();
  setBadge('idle', el.stateText.textContent);
})();
