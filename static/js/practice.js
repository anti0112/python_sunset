/* Python Quest — тренажёр ЕГЭ: реальные задания КЕГЭ + генератор */
(function () {
  const { $, esc, toast } = window.UI;
  const PQ = window.PQ;
  const STATS_KEY = 'pq_exam_stats';

  const DIFF = { easy: 'Легко', medium: 'Средне', hard: 'Сложно' };
  const MODE_LABEL = {
    single: 'Одно задание', drill: 'Серия', variant: 'Вариант',
    adaptive: 'Адаптив', review: 'Повторение',
  };
  const MODE_HINT = {
    single: 'Нажми на номер задания — получишь одну задачу с автопроверкой.',
    drill: 'Выбери номер — получишь несколько задач этого типа подряд.',
    variant: 'Собери вариант из разных номеров: реальные задания КЕГЭ и/или задачи генератора.',
    adaptive: 'Тренажёр сам подберёт номера: больше шансов у слабых тем и просроченных повторений.',
    review: 'Задания из тетради ошибок, которые пора повторить. Верный ответ увеличивает интервал.',
  };

  let numbers = [];
  let bank = null;
  let types = [];
  let mode = 'single';
  let source = 'real';
  let selected = null;
  let session = null;
  let view = 'task';
  let busy = false;
  let lastAction = null;
  let baseSolved = 0;
  let stats = loadStats();

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('practice', {});
    paintNav();
    wireStatic();
    await loadCatalog();
    setMode('single');
    renderProgress();
    renderStudySide();
    await startInitial();
  }

  /* ------------------------------------------------------------- storage */
  function loadStats() {
    try {
      const d = JSON.parse(localStorage.getItem(STATS_KEY) || '{}');
      let nums = Array.isArray(d.numbers) ? d.numbers : [];
      if (!nums.length && Array.isArray(d.types)) {
        nums = d.types.map(t => Number(String(t).replace(/\D+/g, ''))).filter(Boolean);
      }
      return {
        solved: Number(d.solved) || 0,
        numbers: Array.from(new Set(nums.map(Number).filter(n => n > 0))),
      };
    } catch (e) {
      return { solved: 0, numbers: [] };
    }
  }
  function saveStats() {
    localStorage.setItem(STATS_KEY, JSON.stringify(stats));
  }

  /* ---------------------------------------------------------------- nav */
  function paintNav() {
    const box = $('#nav-user');
    if (!box) return;
    if (PQ.user) {
      box.innerHTML = `
        <a class="hero-mini" href="profile.html" title="Профиль героя">
          <span class="hero-mini-avatar">${esc(PQ.user.avatar || '🧙')}</span>
          <span class="hero-mini-name">${esc(PQ.user.nick)}</span>
          <span class="tag yellow" style="padding:1px 9px;font-size:11px">Ур. ${PQ.user.level}</span>
        </a>
        <a class="btn btn-sm" href="dashboard.html">Кабинет</a>`;
    } else {
      box.innerHTML = `
        <a href="login.html" class="btn btn-sm">Войти</a>
        <a href="login.html?mode=register" class="btn btn-coral btn-sm">Начать 🚀</a>`;
    }
  }

  /* -------------------------------------------------------------- catalog */
  async function loadCatalog() {
    try {
      const d = await PQ.get('/api/exam/types');
      types = d.types || [];
      numbers = d.numbers || [];
      bank = d.bank || null;
      baseSolved = Number(d.solved) || 0;
      renderNumbers();
      renderBankBadge();
    } catch (e) {
      const grid = $('#type-grid');
      if (grid) grid.innerHTML = `<span class="muted small">Не удалось загрузить задания: ${esc(e.message)}</span>`;
      toast(e.message, 'error');
    }
  }

  function renderBankBadge() {
    const badge = $('#bank-badge');
    if (!badge) return;
    const total = bank && bank.total ? bank.total : 0;
    badge.textContent = total ? `Банк КЕГЭ: ${total} заданий` : 'Банк КЕГЭ: генератор';
  }

  async function renderStudySide() {
    const reviewBox = $('#review-box');
    const weakBox = $('#weak-box');
    if (!PQ.user) {
      if (reviewBox) reviewBox.style.display = 'none';
      if (weakBox) weakBox.style.display = 'none';
      return;
    }
    try {
      const ov = await PQ.get('/api/analytics/overview');
      const rev = ov.review || {};
      if (reviewBox) {
        reviewBox.style.display = '';
        $('#review-due').textContent = `${rev.due || 0} сегодня`;
        const total = rev.total || 0;
        const learned = rev.learned || 0;
        $('#review-bar').style.width = (total ? Math.round(learned / total * 100) : 0) + '%';
        $('#review-note').textContent = total
          ? `В очереди ${total} · освоено ${learned} · на неделе ${rev.soon || 0}`
          : 'Пока пусто: ошибки появятся после решения заданий.';
      }
      const weak = ov.weakNumbers || [];
      if (weakBox) {
        weakBox.style.display = weak.length ? '' : 'none';
        $('#weak-list').innerHTML = weak.map(w =>
          `<button type="button" class="weak-chip" data-ege="${w.ege}">
             <b>№${w.ege}</b><span>${Math.round((w.accuracy || 0) * 100)}%</span>
           </button>`).join('');
      }
    } catch (e) {
      if (reviewBox) reviewBox.style.display = 'none';
      if (weakBox) weakBox.style.display = 'none';
    }
  }

  function availableRows() {
    return numbers.filter(r => {
      if (source === 'real') return r.real > 0;
      if (source === 'generated') return !!r.generated;
      return r.real > 0 || r.generated;
    });
  }

  function availableSet() {
    return new Set(availableRows().map(r => r.ege));
  }

  function renderNumbers() {
    const grid = $('#type-grid');
    if (!grid) return;
    if (!numbers.length) {
      grid.innerHTML = '<span class="muted small">Пока нет доступных заданий.</span>';
      return;
    }
    const avail = availableSet();
    grid.innerHTML = numbers.map(r => {
      const disabled = !avail.has(r.ege);
      const done = stats.numbers.includes(r.ege);
      const active = selected === r.ege;
      const tip = `${r.title} · реальных: ${r.real}${r.generated ? ' · есть генератор' : ''}`;
      return `<button type="button" class="${done ? 'done' : ''} ${active ? 'active' : ''}"
                data-ege="${r.ege}" title="${esc(tip)}" ${disabled ? 'disabled' : ''}>
        №${r.ege}
        <small>${esc(r.title)}</small>
      </button>`;
    }).join('');
  }

  function paintActiveNumber() {
    document.querySelectorAll('#type-grid [data-ege]').forEach(b => {
      b.classList.toggle('active', selected != null && Number(b.dataset.ege) === selected);
    });
  }

  /* --------------------------------------------------------------- modes */
  function setMode(next) {
    if (!['single', 'drill', 'variant', 'adaptive', 'review'].includes(next)) next = 'single';
    mode = next;
    document.querySelectorAll('#mode-tabs [data-mode]').forEach(b => {
      b.classList.toggle('active', b.dataset.mode === mode);
    });
    const hint = $('#mode-hint');
    if (hint) hint.textContent = MODE_HINT[mode];

    const auto = ['variant', 'adaptive', 'review'].includes(mode);
    const typeCard = $('#type-card');
    const variantControls = $('#variant-controls');
    if (typeCard) typeCard.style.display = auto ? 'none' : '';
    if (variantControls) variantControls.style.display = auto ? '' : 'none';
    const start = $('#start-variant');
    if (start) start.textContent = mode === 'adaptive' ? 'Собрать адаптив'
      : mode === 'review' ? 'Повторить ошибки' : 'Собрать вариант';
    const sourceField = $('#source-select');
    if (sourceField) sourceField.closest('.exam-field').style.opacity = mode === 'review' ? '.45' : '1';

    refreshCountOptions();
  }

  function refreshCountOptions() {
    const field = $('#count-field');
    const select = $('#count-select');
    const label = $('#count-label');
    if (!field || !select) return;

    if (mode === 'single') {
      field.style.display = 'none';
      return;
    }
    field.style.display = '';

    let max;
    if (mode === 'variant') {
      max = availableRows().length || 1;
      if (label) label.textContent = 'Заданий в варианте';
    } else if (mode === 'adaptive') {
      max = Math.min(27, availableRows().length || 10);
      if (label) label.textContent = 'Заданий в подборке';
    } else if (mode === 'review') {
      max = 20;
      if (label) label.textContent = 'Сколько повторить';
    } else {
      const row = numbers.find(r => r.ege === selected);
      if (source === 'real') max = row ? Math.max(1, row.real) : 1;
      else max = 30;
      if (label) label.textContent = 'Заданий в серии';
    }

    const wanted = [5, 10, 15, 20, 27].filter(v => v <= max);
    if (!wanted.length || wanted[wanted.length - 1] !== max) wanted.push(max);
    const previous = Number(select.value);
    select.innerHTML = wanted.map(v => `<option value="${v}">${v}</option>`).join('');
    const pick = wanted.includes(previous) ? previous : (wanted.includes(10) ? 10 : wanted[0]);
    select.value = String(pick);
  }

  function selectedCount() {
    const select = $('#count-select');
    return Number(select && select.value) || (mode === 'variant' ? 10 : 10);
  }

  /* ------------------------------------------------------------- actions */
  function wireStatic() {
    document.addEventListener('click', e => {
      const modeBtn = e.target.closest('#mode-tabs [data-mode]');
      if (modeBtn) { setMode(modeBtn.dataset.mode); return; }

      const numBtn = e.target.closest('#type-grid [data-ege]');
      if (numBtn && !numBtn.disabled) { pickNumber(Number(numBtn.dataset.ege)); return; }

      const weakBtn = e.target.closest('#weak-list [data-ege]');
      if (weakBtn) { setMode('single'); pickNumber(Number(weakBtn.dataset.ege)); return; }

      if (e.target.closest('#random-btn')) { startRandom(); return; }
      if (e.target.closest('#start-variant')) { startAuto(); return; }

      if (e.target.closest('#ai-explain')) { explainCurrent(); return; }

      const goto = e.target.closest('[data-goto]');
      if (goto && session) { goTo(Number(goto.dataset.goto)); return; }

      const nav = e.target.closest('[data-nav]');
      if (nav && session) {
        if (nav.dataset.nav === 'prev') goTo(session.index - 1);
        else goTo(session.index + 1);
        return;
      }

      if (e.target.closest('#summary-btn')) { view = 'summary'; renderSession(); return; }
      if (e.target.closest('#summary-back')) { view = 'task'; renderSession(); return; }
      if (e.target.closest('#summary-restart')) { repeatSession(); return; }

      if (e.target.closest('#reveal-btn')) { doReveal(); return; }
      if (e.target.closest('#retry-generate')) { retryLast(); return; }
    });

    const sourceSelect = $('#source-select');
    if (sourceSelect) {
      sourceSelect.onchange = () => {
        source = sourceSelect.value;
        if (selected != null && !availableSet().has(selected)) selected = null;
        renderNumbers();
        refreshCountOptions();
      };
    }
    const countSelect = $('#count-select');
    if (countSelect) countSelect.onchange = () => refreshCountOptions();
  }

  function pickNumber(n) {
    selected = n;
    paintActiveNumber();
    refreshCountOptions();
    if (mode === 'drill') startSession('drill', n, selectedCount());
    else startSession('single', n, 1);
  }

  function startRandom() {
    if (mode === 'variant') { startVariant(); return; }
    if (mode === 'adaptive') { startAdaptive(); return; }
    if (mode === 'review') { startReview(); return; }
    const pool = availableRows();
    if (!pool.length) { toast('Для этого источника нет заданий', 'error'); return; }
    const row = pool[Math.floor(Math.random() * pool.length)];
    pickNumber(row.ege);
  }

  function startAuto() {
    if (mode === 'adaptive') startAdaptive();
    else if (mode === 'review') startReview();
    else startVariant();
  }

  function startVariant() {
    if (!availableRows().length) { toast('Для этого источника нет заданий', 'error'); return; }
    startSession('variant', null, selectedCount());
  }

  function startAdaptive() {
    if (!availableRows().length) { toast('Для этого источника нет заданий', 'error'); return; }
    if (!PQ.user) { toast('Войди в аккаунт — адаптив опирается на твои ошибки', 'error'); return; }
    startSession('adaptive', null, selectedCount());
  }

  function startReview() {
    if (!PQ.user) {
      toast('Войди в аккаунт, чтобы повторять ошибки', 'error');
      return;
    }
    startSession('review', null, selectedCount());
  }

  function repeatSession() {
    if (!session) { startRandom(); return; }
    if (session.mode === 'variant') startVariant();
    else if (session.mode === 'adaptive') startAdaptive();
    else if (session.mode === 'review') startReview();
    else if (session.mode === 'drill') startSession('drill', selected, selectedCount());
    else if (selected != null) startSession('single', selected, 1);
    else startRandom();
  }

  function retryLast() {
    if (lastAction) startSession(lastAction.mode, lastAction.number, lastAction.count);
    else startRandom();
  }

  async function startInitial() {
    const params = PQ.params();
    const wantedMode = params.get('mode');
    if (wantedMode === 'review') { setMode('review'); startReview(); return; }
    if (wantedMode === 'adaptive') { setMode('adaptive'); startAdaptive(); return; }
    const wanted = Number(params.get('number') || params.get('ege'));
    if (wanted && numbers.some(r => r.ege === wanted)) {
      pickNumber(wanted);
      return;
    }
    const legacy = params.get('type');
    if (legacy) {
      const row = numbers.find(r => r.typeId === legacy);
      if (row) { pickNumber(row.ege); return; }
    }
    startRandom();
  }

  async function startSession(nextMode, number, count) {
    if (busy) return;
    busy = true;
    lastAction = { mode: nextMode, number, count };
    view = 'task';
    const card = $('#task-card');
    if (card) {
      card.innerHTML = `<div class="loading-box"><span class="ico">🎲</span> Собираем задания и проверяем условия...</div>`;
    }
    try {
      const sessionId = 's' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
      const d = await PQ.post('/api/exam/session', {
        mode: nextMode, number, count, source, sessionId,
      });
      session = {
        mode: d.mode || nextMode,
        source: d.source || source,
        sessionId: d.sessionId || sessionId,
        tasks: d.tasks || [],
        index: 0,
        answers: {},
        startedAt: {},
      };
      if (!session.tasks.length) throw new Error('Не удалось собрать задания');
      const firstSession = !document.body.dataset.examStarted;
      renderSession();
      paintActiveNumber();
      document.body.dataset.examStarted = '1';
      if (!firstSession && card) {
        card.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    } catch (e) {
      if (card) {
        card.innerHTML = `<div class="empty">
          <div class="ico">💀</div>
          <h3>Не удалось собрать задания</h3>
          <p>${esc(e.message)}</p>
          <button class="btn btn-coral" id="retry-generate">Попробовать снова</button>
        </div>`;
      }
    } finally {
      busy = false;
    }
  }

  /* ------------------------------------------------------------- session */
  function cur() {
    return session && session.tasks[session.index] ? session.tasks[session.index] : null;
  }

  function secondsFor(task) {
    if (!session) return 0;
    const started = session.startedAt[task.token] || Date.now();
    return Math.max(1, Math.min(3600, Math.round((Date.now() - started) / 1000)));
  }

  function goTo(index) {
    if (!session) return;
    if (index < 0 || index >= session.tasks.length) return;
    session.index = index;
    view = 'task';
    renderSession();
  }

  function statusOf(task) {
    const a = session.answers[task.token] || {};
    if (a.correct) return 'correct';
    if (a.revealed) return 'hinted';
    if (a.wrong) return 'wrong';
    return '';
  }

  function correctCount() {
    return session.tasks.filter(t => (session.answers[t.token] || {}).correct).length;
  }

  function answeredCount() {
    return session.tasks.filter(t => {
      const a = session.answers[t.token] || {};
      return a.correct || a.revealed;
    }).length;
  }

  function renderSession() {
    const card = $('#task-card');
    if (!card || !session) return;
    if (view === 'summary') { renderSummary(); return; }
    const t = cur();
    if (!t) { card.innerHTML = '<div class="empty"><p>Задание не найдено.</p></div>'; return; }

    const multi = session.tasks.length > 1 || session.mode === 'review';
    const a = session.answers[t.token] || {};
    const isText = t.answerKind === 'text';
    if (!session.startedAt[t.token]) session.startedAt[t.token] = Date.now();

    card.innerHTML = `
      ${multi ? renderSessionNav() : ''}
      <div class="task-head">
        <div class="row" style="gap:6px;flex-wrap:wrap">
          <span class="tag coral">Задание №${t.ege}</span>
          <span class="tag soft">${esc(t.topic)}</span>
          <span class="tag yellow">${esc(DIFF[t.difficulty] || t.difficulty)}</span>
          ${t.source === 'real'
            ? `<a class="tag mint" href="${esc(t.sourceUrl || 'https://kompege.ru')}" target="_blank" rel="noopener noreferrer">КЕГЭ ↗</a>`
            : '<span class="tag soft">Генератор</span>'}
        </div>
        <span class="tiny muted">${esc(t.title)}</span>
      </div>

      <div class="task-q">${t.prompt}</div>

      <form class="answer-input-row" id="answer-form" autocomplete="off">
        <div class="field" style="${isText ? 'flex:1 1 100%' : ''}">
          <label for="answer-input">Ответ</label>
          ${isText
            ? `<textarea class="input" id="answer-input" rows="3" placeholder="Введите ответ (можно несколько строк)" autocomplete="off"></textarea>`
            : `<input class="input" id="answer-input" placeholder="Введите ответ"
                 ${t.answerKind === 'int' ? 'inputmode="numeric"' : ''} autocomplete="off">`}
        </div>
        <button class="btn btn-coral" id="check-btn" type="submit">Проверить</button>
        <button class="btn" id="reveal-btn" type="button">Разбор</button>
      </form>

      <div id="feedback">${a.correct || a.revealed ? feedbackHtml(a) : ''}</div>

      <div class="check-strip">
        ${(t.checks || []).map(c => `<span>✓ ${esc(c)}</span>`).join('')}
        <span>✓ Проверка на сервере</span>
      </div>

      ${multi ? renderSessionFooter() : `
        <p class="tiny muted" style="margin-top:10px">
          ${t.source === 'real' ? 'Реальное задание КЕГЭ' : `Сгенерирована с попытки ${t.attempts}`}
          · награда: +6 XP и +2 💰 за первый верный ответ
        </p>`}
    `;

    const form = $('#answer-form');
    if (form) form.onsubmit = e => { e.preventDefault(); doCheck(); };

    if (a.correct || a.revealed) lockAnswer(a);
    else {
      const input = $('#answer-input');
      if (input) input.focus({ preventScroll: true });
    }

    renderMath($('.task-q'));
    renderMath($('#feedback'));
    updateChips();
    renderSessionSide();
  }

  function renderSessionNav() {
    const n = session.tasks.length;
    const correct = correctCount();
    return `<div class="session-nav">
      <div class="row between" style="flex-wrap:wrap;gap:8px">
        <span class="tag coral">${esc(MODE_LABEL[session.mode] || 'Сессия')} · задание ${session.index + 1} из ${n}</span>
        <span class="tiny muted">${correct} верно</span>
      </div>
      <div class="session-chips">
        ${session.tasks.map((task, i) => {
          const st = statusOf(task);
          return `<button type="button" class="chip ${st} ${i === session.index ? 'current' : ''}"
                    data-goto="${i}" title="Задание №${task.ege}">${i + 1}</button>`;
        }).join('')}
      </div>
    </div>`;
  }

  function renderSessionFooter() {
    const n = session.tasks.length;
    const last = session.index === n - 1;
    return `<div class="session-actions">
      <button class="btn" data-nav="prev" type="button" ${session.index === 0 ? 'disabled' : ''}>← Назад</button>
      <span class="mid">${session.index + 1} / ${n}</span>
      ${last
        ? '<button class="btn btn-coral" id="summary-btn" type="button">Итоги 🏁</button>'
        : '<button class="btn btn-coral" data-nav="next" type="button">Дальше →</button>'}
    </div>`;
  }

  function feedbackHtml(a) {
    if (a.correct) {
      return `<div class="alert ok">
        <div class="ico">🎉</div>
        <div><b>Верно! Ответ: ${esc(a.answer)}</b>
          <div style="margin-top:6px;font-weight:600;line-height:1.7">${a.explanation || ''}</div>
        </div>
      </div>`;
    }
    if (a.revealed) {
      return `<div class="alert info">
        <div class="ico">💡</div>
        <div><b>Ответ: ${esc(a.answer)}</b>
          <div style="margin-top:6px;font-weight:600;line-height:1.7">${a.explanation || ''}</div>
          <div class="tiny muted" style="margin-top:8px">Разбор открыт — награда за эту задачу не начисляется.</div>
          <button class="btn btn-sm mt" id="ai-explain" type="button" data-token="${esc(a.token || '')}">🤖 Объясни ошибку</button>
        </div>
      </div>`;
    }
    return '';
  }

  function lockAnswer(a) {
    const input = $('#answer-input');
    const btn = $('#check-btn');
    const reveal = $('#reveal-btn');
    if (input) input.disabled = true;
    if (btn) {
      btn.disabled = true;
      btn.textContent = a.correct ? '✓ Верно' : 'Разбор';
    }
    if (reveal) reveal.disabled = true;
  }

  function updateChips() {
    if (!session) return;
    document.querySelectorAll('.session-chips .chip').forEach(chip => {
      const i = Number(chip.dataset.goto);
      const task = session.tasks[i];
      if (!task) return;
      const st = statusOf(task);
      chip.classList.toggle('current', i === session.index);
      chip.classList.toggle('correct', st === 'correct');
      chip.classList.toggle('hinted', st === 'hinted');
      chip.classList.toggle('wrong', st === 'wrong');
    });
  }

  function renderSessionSide() {
    const box = $('#session-side');
    if (!box) return;
    if (!session || session.tasks.length < 2) {
      box.style.display = 'none';
      return;
    }
    box.style.display = '';
    const n = session.tasks.length;
    const done = answeredCount();
    const correct = correctCount();
    const label = $('#session-label');
    const score = $('#session-score');
    const bar = $('#session-bar');
    if (label) label.textContent = `${done} / ${n}`;
    if (score) score.textContent = `${correct} верно`;
    if (bar) bar.style.width = Math.round((done / n) * 100) + '%';
  }

  function renderSummary() {
    const card = $('#task-card');
    if (!card || !session) return;
    const tasks = session.tasks;
    const total = tasks.length;
    const correct = correctCount();
    const pct = total ? Math.round((correct / total) * 100) : 0;
    const verdict = pct >= 80 ? 'Отличный результат!' : pct >= 50 ? 'Неплохо, есть над чем поработать.' : 'Стоит повторить теорию и попробовать ещё раз.';

    card.innerHTML = `
      <div class="task-head">
        <span class="tag coral">Итоги · ${esc(MODE_LABEL[session.mode] || 'Сессия')}</span>
        <span class="tiny muted">${total} заданий</span>
      </div>
      <div class="summary-score">
        <div>
          <div class="big">${correct} / ${total}</div>
          <div class="tiny muted" style="font-weight:800">верных ответов · ${pct}%</div>
        </div>
        <div style="flex:1;min-width:200px">
          <div class="progress"><i style="width:${pct}%"></i></div>
          <p class="muted small" style="margin:8px 0 0;font-weight:700">${verdict}</p>
        </div>
      </div>
      <div class="summary-list">
        ${tasks.map((t, i) => {
          const a = session.answers[t.token] || {};
          const st = statusOf(t);
          const icon = st === 'correct' ? '✓' : st === 'hinted' ? '💡' : st === 'wrong' ? '✗' : '·';
          return `<button type="button" class="summary-row ${st}" data-goto="${i}">
            <span class="n">${i + 1}</span>
            <span class="t">№${t.ege} · ${esc(t.title)}</span>
            <span class="st">${icon}</span>
          </button>`;
        }).join('')}
      </div>
      <div class="session-actions">
        <button class="btn" id="summary-back" type="button">← К заданиям</button>
        <button class="btn btn-coral" id="summary-restart" type="button">Собрать ещё</button>
      </div>`;
    renderSessionSide();
  }

  /* -------------------------------------------------------------- answers */
  async function doCheck() {
    const t = cur();
    if (!t || busy) return;
    const input = $('#answer-input');
    if (!input) return;
    const value = input.value.trim();
    if (!value) { toast('Сначала введите ответ', 'error'); input.focus(); return; }

    const btn = $('#check-btn');
    if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner"></span> Проверяем...'; }
    busy = true;
    try {
      const d = await PQ.post('/api/exam/check', {
        token: t.token, answer: value, seconds: secondsFor(t),
      });
      if (d.correct) {
        session.answers[t.token] = {
          correct: true, answer: d.answer, explanation: d.explanation,
        };
        applyRewards(d);
        renderSession();
      } else {
        const a = session.answers[t.token] || {};
        session.answers[t.token] = Object.assign(a, { wrong: true, given: value });
        window.UI.sound.play('bad');
        $('#feedback').innerHTML = `<div class="alert warn">
          <div class="ico">🤔</div>
          <div><b>Пока не сходится.</b><br>${esc(d.hint || 'Проверьте вычисления или откройте разбор.')}
            <button class="btn btn-sm mt" id="ai-explain" type="button" data-token="${esc(t.token)}">🤖 Объясни ошибку</button>
          </div>
        </div>`;
        if (btn) { btn.disabled = false; btn.textContent = 'Проверить'; }
        input.focus({ preventScroll: true });
        input.select();
        updateChips();
        if (PQ.user) renderStudySide();
      }
    } catch (e) {
      toast(e.message, 'error');
      if (btn) { btn.disabled = false; btn.textContent = 'Проверить'; }
    } finally {
      busy = false;
    }
  }

  function applyRewards(d) {
    const t = cur();
    const firstTime = !!(d.rewards && (d.rewards.xp || d.rewards.gold));
    if (firstTime) {
      stats.solved += 1;
      if (t && !stats.numbers.includes(t.ege)) stats.numbers.push(t.ege);
      saveStats();
      if (PQ.user) {
        baseSolved += 1;
        if (d.user) PQ.setUser(d.user);
        paintNav();
      }
      window.UI.rewardToast(d.rewards, '🎉 ');
      window.UI.confetti();
      window.UI.sound.play('reward');
    }
    renderProgress();
    renderNumbers();
    paintActiveNumber();
    renderStudySide();
  }

  async function doReveal() {
    const t = cur();
    if (!t) return;
    const btn = $('#reveal-btn');
    if (btn) btn.disabled = true;
    try {
      const d = await PQ.post('/api/exam/reveal', { token: t.token, seconds: secondsFor(t) });
      session.answers[t.token] = {
        revealed: true, answer: d.answer, explanation: d.explanation, token: t.token,
      };
      renderSession();
      renderStudySide();
    } catch (e) {
      toast(e.message, 'error');
      if (btn) btn.disabled = false;
    }
  }

  async function explainCurrent() {
    const t = cur();
    if (!t) return;
    const btn = $('#ai-explain');
    const given = (session.answers[t.token] || {}).given || '';
    if (btn) { btn.disabled = true; btn.textContent = '🤖 Думаю...'; }
    try {
      const d = await PQ.post('/api/ai/explain', { token: t.token, answer: given });
      const fb = $('#feedback');
      if (!fb) return;
      const note = d.note ? `<div class="tiny muted" style="margin-top:8px">${esc(d.note)}</div>` : '';
      fb.innerHTML += `<div class="alert info" style="margin-top:10px">
        <div class="ico">🤖</div>
        <div><b>AI-тьютор${d.source === 'fallback' ? ' · умная подсказка' : ''}</b>
          <div style="margin-top:6px;font-weight:600;line-height:1.7">${d.text || ''}</div>${note}
        </div>
      </div>`;
      renderMath($('#feedback'));
      const stale = fb.querySelector('#ai-explain');
      if (stale) stale.remove();
    } catch (e) {
      toast(e.message, 'error');
      if (btn) { btn.disabled = false; btn.textContent = '🤖 Объясни ошибку'; }
    }
  }

  /* ------------------------------------------------------------- progress */
  function renderProgress() {
    const solved = Math.max(baseSolved, stats.solved);
    const known = new Set(numbers.map(r => r.ege));
    const covered = stats.numbers.filter(n => known.has(n)).length;
    const total = numbers.length || 27;
    const pct = total ? Math.min(100, Math.round((covered / total) * 100)) : 0;
    const s = $('#solved-count');
    if (s) s.textContent = solved;
    const label = $('#coverage-label');
    if (label) label.textContent = `${covered} / ${total}`;
    const bar = $('#coverage-bar');
    if (bar) bar.style.width = pct + '%';
  }

  /* ---------------------------------------------------------------- math */
  function renderMath(root) {
    if (!root || typeof window.renderMathInElement !== 'function') return;
    try {
      window.renderMathInElement(root, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '\\[', right: '\\]', display: true },
          { left: '\\(', right: '\\)', display: false },
          { left: '$', right: '$', display: false },
        ],
        throwOnError: false,
      });
    } catch (e) { /* KaTeX не загрузился — оставляем как есть */ }
  }
})();
