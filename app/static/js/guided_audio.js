/* Guided Audio — player de eventos (docs/modules/GUIDED_AUDIO.md).
 *
 * Máquina de estados: idle → playing ⇄ waiting → done, com paused e error.
 * Um único HTMLAudioElement e um único timer ativos. Cada ação de navegação
 * incrementa `gen`; callbacks de áudio ou timer de uma geração antiga são
 * ignorados, então não há sobreposição de som nem avanço fantasma.
 * Auto avanço só no término real do áudio ou da pausa.
 */
(() => {
  'use strict';

  const root = document.getElementById('ga-player');
  const dataEl = document.getElementById('ga-data');
  if (!root || !dataEl) return;
  const cfg = JSON.parse(dataEl.textContent);
  const tracks = cfg.tracks;

  const $ = (id) => document.getElementById(id);
  const el = {
    block: $('ga-now-block'), title: $('ga-now-title'), count: $('ga-now-count'),
    status: $('ga-status'), wait: $('ga-wait'), waitFill: $('ga-wait-fill'), waitSec: $('ga-wait-seconds'),
    start: $('ga-start'), begin: $('ga-begin'), beginFirst: $('ga-begin-first'),
    controls: $('ga-controls'), prev: $('ga-prev'), toggle: $('ga-toggle'), next: $('ga-next'),
    repeat: $('ga-repeat'), skip: $('ga-skip'),
    error: $('ga-error'), errorText: $('ga-error-text'), retry: $('ga-retry'),
    transcriptToggle: $('ga-transcript-toggle'), transcript: $('ga-transcript'), transcriptText: $('ga-transcript-text'),
    lessonFill: $('ga-lesson-fill'), lessonLabel: $('ga-lesson-label'),
  };
  const trackButtons = Array.from(document.querySelectorAll('.ga-track-btn'));

  const GAP_MS = 1000; // respiro entre faixas (não é pausa de resposta)
  const PREFS_KEY = 'esc.guided_audio.prefs';
  const ROLE_STATUS = {
    instruction: 'Ouça a instrução.',
    model: 'Ouça o modelo.',
    cue: 'Ouça a pista.',
    answer: 'Confira a resposta.',
  };

  const S = {
    state: 'idle',       // idle | playing | waiting | paused | done | error
    pausedFrom: null,    // playing | waiting
    index: cfg.start_index || 0,
    events: null,
    eventIndex: 0,
    gen: 0,
    timer: null,         // {id, endsAt, total, remaining, kind, gen}
    raf: null,
    heard: new Set(),
    prefs: loadPrefs(),
    cache: new Map(),
  };

  const audio = new Audio();
  audio.preload = 'auto';
  if ('preservesPitch' in audio) audio.preservesPitch = true;
  let playing = null; // {gen, eventIndex} do clipe em curso

  // ---------------------------------------------------------------- prefs

  function loadPrefs() {
    const d = { rate: 1, mult: 1, transcript: false };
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
    el.transcript.hidden = !S.prefs.transcript;
  }

  // ---------------------------------------------------------------- rede

  async function fetchTrack(i) {
    const id = tracks[i].id;
    if (S.cache.has(id)) return S.cache.get(id);
    const resp = await fetch(cfg.item_url.replace('__ID__', encodeURIComponent(id)), { headers: { Accept: 'application/json' } });
    if (!resp.ok) throw new Error(`faixa ${id}: HTTP ${resp.status}`);
    const data = await resp.json();
    if (data.revision !== cfg.revision) throw new Error('revision');
    S.cache.set(id, data);
    return data;
  }

  function saveProgress(completed) {
    // Aula concluída: a próxima visita começa do início.
    const track = completed ? tracks[0].id : tracks[S.index].id;
    const body = { revision: cfg.revision, position: { track }, completed: !!completed };
    fetch(cfg.progress_url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then((resp) => {
      if (resp.status === 409) showError('Esta aula foi atualizada. Recarregue a página para continuar.', false);
    }).catch(() => { /* progresso é conveniência; a aula segue */ });
  }

  // ---------------------------------------------------------------- UI

  function setStatus(text) {
    el.status.textContent = text;
  }

  function renderTrack() {
    const t = tracks[S.index];
    el.block.textContent = t.block_title;
    el.title.textContent = t.title;
    el.count.textContent = `Faixa ${S.index + 1} de ${tracks.length}`;
    trackButtons.forEach((b, i) => {
      if (i === S.index) b.setAttribute('aria-current', 'step');
      else b.removeAttribute('aria-current');
      b.querySelector('.ga-done-mark').hidden = !S.heard.has(i);
    });
    const pct = Math.round((S.heard.size / tracks.length) * 100);
    el.lessonFill.style.width = `${pct}%`;
    el.lessonLabel.textContent = `${S.heard.size} de ${tracks.length} faixas ouvidas nesta sessão`;
  }

  function renderControls() {
    const st = S.state;
    const waitingLike = st === 'waiting' || (st === 'paused' && S.pausedFrom === 'waiting');
    el.skip.disabled = !(waitingLike && S.timer && S.timer.kind === 'pause');
    el.prev.disabled = S.index === 0;
    el.next.disabled = S.index >= tracks.length - 1;
    if (st === 'paused') el.toggle.textContent = '▶ Continuar';
    else if (st === 'done') el.toggle.textContent = '▶ Ouvir de novo';
    else el.toggle.textContent = '❚❚ Pausar';
    el.toggle.disabled = st === 'error';
    root.dataset.state = st;
  }

  function setTranscript(ev) {
    if (!ev) { el.transcriptText.textContent = '—'; el.transcriptText.removeAttribute('lang'); return; }
    el.transcriptText.textContent = ev.text;
    el.transcriptText.lang = ev.lang;
  }

  function showError(text, retry = true) {
    el.errorText.textContent = text;
    el.retry.hidden = !retry;
    el.error.hidden = false;
  }

  function hideError() {
    el.error.hidden = true;
  }

  // ---------------------------------------------------------------- timer

  function clearTimer() {
    if (S.timer) clearTimeout(S.timer.id);
    S.timer = null;
    if (S.raf) cancelAnimationFrame(S.raf);
    S.raf = null;
    el.wait.hidden = true;
  }

  function armTimer(ms, kind, onDone) {
    const gen = S.gen;
    const t = S.timer && S.timer.kind === kind && S.timer.gen === gen ? S.timer : { total: ms, kind, gen, onDone };
    t.remaining = ms;
    t.endsAt = performance.now() + ms;
    t.id = setTimeout(() => {
      if (gen !== S.gen || S.timer !== t) return;
      S.timer = null;
      el.wait.hidden = true;
      t.onDone();
    }, ms);
    S.timer = t;
    if (kind === 'pause') {
      el.wait.hidden = false;
      tick();
    }
  }

  function tick() {
    const t = S.timer;
    if (!t || t.kind !== 'pause') return;
    const left = S.state === 'paused' ? t.remaining : Math.max(0, t.endsAt - performance.now());
    el.waitFill.style.width = `${Math.min(100, 100 * (1 - left / t.total))}%`;
    el.waitSec.textContent = `${Math.ceil(left / 1000)} s`;
    if (S.state === 'waiting') S.raf = requestAnimationFrame(tick);
  }

  // ---------------------------------------------------------------- fluxo

  function cancel() {
    S.gen += 1;
    S.pausedFrom = null;
    playing = null;
    audio.pause();
    clearTimer();
  }

  async function startTrack(i) {
    cancel();
    hideError();
    S.index = i;
    S.events = null;
    S.eventIndex = 0;
    const gen = S.gen;
    S.state = 'playing';
    renderTrack();
    renderControls();
    setTranscript(null);
    setStatus('Carregando a faixa…');
    saveProgress(false);
    let data;
    try {
      data = await fetchTrack(i);
    } catch (err) {
      if (gen !== S.gen) return;
      S.state = 'error';
      renderControls();
      if (err.message === 'revision') showError('Esta aula foi atualizada. Recarregue a página para continuar.', false);
      else showError('Não foi possível carregar esta faixa.');
      return;
    }
    if (gen !== S.gen) return;
    S.events = data.events;
    runEvent();
  }

  function runEvent() {
    const gen = S.gen;
    if (S.eventIndex >= S.events.length) { trackEnded(); return; }
    const ev = S.events[S.eventIndex];
    if (ev.type === 'play') {
      S.state = 'playing';
      setStatus(ROLE_STATUS[ev.role] || 'Ouça.');
      setTranscript(ev);
      playing = { gen, eventIndex: S.eventIndex };
      audio.defaultPlaybackRate = S.prefs.rate; // trocar src volta ao padrão
      audio.src = ev.url;
      audio.playbackRate = S.prefs.rate;
      const p = audio.play();
      if (p && p.catch) p.catch((err) => { if (err && err.name !== 'AbortError') mediaFailed(gen); });
    } else {
      S.state = 'waiting';
      setStatus('Sua vez: fale agora.');
      setTranscript(null);
      armTimer(ev.seconds * 1000 * S.prefs.mult, 'pause', advance);
    }
    renderControls();
  }

  function advance() {
    S.eventIndex += 1;
    runEvent();
  }

  function trackEnded() {
    S.heard.add(S.index);
    renderTrack();
    if (S.index >= tracks.length - 1) {
      S.state = 'done';
      setTranscript(null);
      setStatus('🎉 Aula concluída. Ótimo trabalho!');
      saveProgress(true);
      renderControls();
      return;
    }
    S.state = 'waiting';
    setStatus('Próxima faixa…');
    armTimer(GAP_MS, 'gap', () => startTrack(S.index + 1));
    renderControls();
  }

  function mediaFailed(gen) {
    if (gen !== S.gen) return;
    playing = null;
    audio.pause();
    S.state = 'error';
    setStatus('O áudio parou.');
    showError('Não foi possível tocar este áudio. Confira se o servidor local está aberto e tente de novo.');
    renderControls();
  }

  audio.addEventListener('ended', () => {
    if (!playing || playing.gen !== S.gen || playing.eventIndex !== S.eventIndex || S.state !== 'playing') return;
    playing = null;
    advance();
  });
  audio.addEventListener('error', () => {
    if (!playing || playing.gen !== S.gen) return;
    mediaFailed(S.gen);
  });

  // ---------------------------------------------------------------- comandos

  function pause() {
    if (S.state === 'playing' && playing) {
      audio.pause();
      S.pausedFrom = 'playing';
    } else if (S.state === 'waiting' && S.timer) {
      clearTimeout(S.timer.id);
      S.timer.remaining = Math.max(0, S.timer.endsAt - performance.now());
      if (S.raf) cancelAnimationFrame(S.raf);
      S.pausedFrom = 'waiting';
    } else {
      return;
    }
    S.state = 'paused';
    setStatus('Aula pausada.');
    renderControls();
    tick();
  }

  function resume() {
    if (S.state !== 'paused') return;
    const from = S.pausedFrom;
    S.pausedFrom = null;
    if (from === 'playing') {
      S.state = 'playing';
      const gen = S.gen;
      const ev = S.events[S.eventIndex];
      setStatus(ROLE_STATUS[ev.role] || 'Ouça.');
      audio.playbackRate = S.prefs.rate;
      const p = audio.play();
      if (p && p.catch) p.catch((err) => { if (err && err.name !== 'AbortError') mediaFailed(gen); });
    } else if (from === 'waiting' && S.timer) {
      S.state = 'waiting';
      setStatus(S.timer.kind === 'gap' ? 'Próxima faixa…' : 'Sua vez: fale agora.');
      armTimer(S.timer.remaining, S.timer.kind, S.timer.onDone);
    }
    renderControls();
  }

  function toggle() {
    if (S.state === 'paused') resume();
    else if (S.state === 'playing' || S.state === 'waiting') pause();
    else if (S.state === 'done') startTrack(0);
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
    else startTrack(S.index);
  }

  function begin(i) {
    el.start.hidden = true;
    el.controls.hidden = false;
    startTrack(i);
  }

  // ---------------------------------------------------------------- ligações

  el.begin.addEventListener('click', () => begin(S.index));
  if (el.beginFirst) el.beginFirst.addEventListener('click', () => begin(0));
  el.toggle.addEventListener('click', toggle);
  el.prev.addEventListener('click', () => { if (S.index > 0) startTrack(S.index - 1); });
  el.next.addEventListener('click', () => { if (S.index < tracks.length - 1) startTrack(S.index + 1); });
  el.repeat.addEventListener('click', () => startTrack(S.index));
  el.skip.addEventListener('click', skipPause);
  el.retry.addEventListener('click', retry);
  trackButtons.forEach((b) => b.addEventListener('click', () => {
    const i = Number(b.dataset.index);
    if (el.controls.hidden) begin(i);
    else startTrack(i);
    el.toggle.focus();
  }));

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
    el.transcript.hidden = !S.prefs.transcript;
    savePrefs();
  });

  document.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = (e.target && e.target.tagName) || '';
    const onControl = ['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA', 'A'].includes(tag);
    const k = e.key.toLowerCase();
    if (k === 't') { el.transcriptToggle.click(); return; }
    if (el.controls.hidden) return;
    if (k === 'k' || (k === ' ' && !onControl)) { e.preventDefault(); toggle(); }
    else if (k === 'n') el.next.click();
    else if (k === 'p') el.prev.click();
    else if (k === 'r') el.repeat.click();
    else if (k === 's') skipPause();
  });

  // Sair da página com áudio tocando: parar tudo.
  window.addEventListener('pagehide', cancel);

  applyPrefsToUI();
  renderTrack();
  renderControls();
})();
