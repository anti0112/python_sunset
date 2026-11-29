/* Python Quest — тренажёр ЕГЭ: конструктор задач с автопроверкой */
(function () {
  const { $, esc, toast } = window.UI;
  const PQ = window.PQ;
  const STATS_KEY = 'pq_exam_stats';

  let types = [];
  let current = null;
  let busy = false;
  let revealed = false;
  let baseSolved = 0;
  let stats = loadStats();

  const DIFF = { easy: 'Легко', medium: 'Средне', hard: 'Сложно' };

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('practice', {});
    paintNav();
    wireStatic();
    await loadTypes();
    renderProgress();
    const wanted = PQ.params().get('type');
    const valid = wanted && types.some(t => t.id === wanted);
    generate(valid ? wanted : 'random');
  }

  /* ------------------------------------------------------------- storage */
  function loadStats() {
    try {
      const d = JSON.parse(localStorage.getItem(STATS_KEY) || '{}');
      return { solved: Number(d.solved) || 0, types: Array.isArray(d.types) ? d.types : [] };
    } catch (e) {
      return { solved: 0, types: [] };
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

  /* -------------------------------------------------------------- types */
  async function loadTypes() {
    try {
      const d = await PQ.get('/api/exam/types');
      types = d.types || [];
      baseSolved = Number(d.solved) || 0;
      renderTypes();
    } catch (e) {
      $('#type-grid').innerHTML = `<span class="muted small">Не удалось загрузить типы: ${esc(e.message)}</span>`;
      toast(e.message, 'error');
    }
  }

  function renderTypes() {
    const grid = $('#type-grid');
    if (!grid || !types.length) return;
    const solvedSet = new Set(stats.types);
    grid.innerHTML = types.map(t => `
      <button type="button" class="${solvedSet.has(t.id) ? 'done' : ''} ${current && current.type === t.id ? 'active' : ''}"
              data-type="${esc(t.id)}" title="${esc(t.title)}">
        №${t.ege}
        <small>${esc(t.title)}</small>
      </button>`).join('');
  }

  function paintActiveType() {
    document.querySelectorAll('#type-grid button').forEach(b => {
      b.classList.toggle('active', !!current && b.dataset.type === current.type);
    });
  }

  /* ------------------------------------------------------------ progress */
  function renderProgress() {
    const solved = Math.max(baseSolved, stats.solved);
    const total = types.length || 20;
    const covered = new Set(stats.types).size;
    const pct = Math.min(100, Math.round((covered / total) * 100));
    const s = $('#solved-count');
    if (s) s.textContent = solved;
    const label = $('#coverage-label');
    if (label) label.textContent = `${covered} / ${total}`;
    const bar = $('#coverage-bar');
    if (bar) bar.style.width = pct + '%';
  }

  /* ------------------------------------------------------------- actions */
  function wireStatic() {
    const randomBtn = $('#random-btn');
    if (randomBtn) randomBtn.onclick = () => generate('random');

    document.addEventListener('click', e => {
      const typeBtn = e.target.closest('#type-grid [data-type]');
      if (typeBtn) { generate(typeBtn.dataset.type); return; }
      const start = e.target.closest('#start-btn');
      if (start) { generate('random'); return; }
      const retry = e.target.closest('#retry-generate');
      if (retry) { generate(current ? current.type : 'random'); return; }
      const next = e.target.closest('#next-btn');
      if (next) { generate(current ? current.type : 'random'); return; }
      const reveal = e.target.closest('#reveal-btn');
      if (reveal) { doReveal(); }
    });
  }

  async function generate(typeId) {
    if (busy) return;
    busy = true;
    revealed = false;
    const card = $('#task-card');
    card.innerHTML = `<div class="loading-box"><span class="ico">🎲</span> Генерируем задачу и проверяем решение...</div>`;
    try {
      const d = await PQ.post('/api/exam/generate', { typeId: typeId || 'random' });
      current = d.task;
      renderTask();
      paintActiveType();
    } catch (e) {
      card.innerHTML = `<div class="empty">
        <div class="ico">💀</div>
        <h3>Не удалось собрать задачу</h3>
        <p>${esc(e.message)}</p>
        <button class="btn btn-coral" id="retry-generate">Попробовать снова</button>
      </div>`;
    } finally {
      busy = false;
    }
  }

  function renderTask() {
    const t = current;
    const card = $('#task-card');
    card.innerHTML = `
      <div class="task-head">
        <div class="row" style="gap:6px;flex-wrap:wrap">
          <span class="tag coral">Задание №${t.ege}</span>
          <span class="tag soft">${esc(t.topic)}</span>
          <span class="tag yellow">${esc(DIFF[t.difficulty] || t.difficulty)}</span>
        </div>
        <span class="tiny muted">${esc(t.title)}</span>
      </div>

      <div class="task-q">${t.prompt}</div>

      <form class="answer-input-row" id="answer-form" autocomplete="off">
        <div class="field">
          <label for="answer-input">Ответ</label>
          <input class="input" id="answer-input" placeholder="Введите ответ"
                 ${t.answerKind === 'int' ? 'inputmode="numeric"' : ''} autocomplete="off">
        </div>
        <button class="btn btn-coral" id="check-btn" type="submit">Проверить</button>
        <button class="btn" id="reveal-btn" type="button">Разбор</button>
        <button class="btn btn-ghost" id="next-btn" type="button">Другая задача</button>
      </form>

      <div id="feedback"></div>

      <div class="check-strip">
        <span>✓ Проверено независимым решателем</span>
        <span>✓ Условие корректно</span>
      </div>
      <p class="tiny muted" style="margin-top:10px">
        Сгенерирована с попытки ${t.attempts} · награда: +6 XP и +2 💰 за первый верный ответ
      </p>`;

    const form = $('#answer-form');
    form.onsubmit = e => { e.preventDefault(); doCheck(); };
    const input = $('#answer-input');
    input.focus();
  }

  async function doCheck() {
    if (!current) return;
    const input = $('#answer-input');
    const value = input.value.trim();
    if (!value) { toast('Сначала введите ответ', 'error'); input.focus(); return; }

    const btn = $('#check-btn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Проверяем...';
    try {
      const d = await PQ.post('/api/exam/check', { token: current.token, answer: value });
      if (d.correct) showSuccess(d);
      else showWrong(d.hint);
    } catch (e) {
      toast(e.message, 'error');
      btn.disabled = false;
      btn.textContent = 'Проверить';
    }
  }

  function showSuccess(d) {
    const input = $('#answer-input');
    const btn = $('#check-btn');
    if (input) input.disabled = true;
    if (btn) { btn.disabled = true; btn.textContent = '✓ Верно'; }

    const firstTime = !!(d.rewards && (d.rewards.xp || d.rewards.gold));
    if (firstTime) {
      stats.solved += 1;
      if (current && !stats.types.includes(current.type)) stats.types.push(current.type);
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
    renderTypes();
    paintActiveType();

    $('#feedback').innerHTML = `
      <div class="alert ok">
        <div class="ico">🎉</div>
        <div>
          <b>Верно! Ответ: ${esc(d.answer)}</b>
          <div style="margin-top:6px;font-weight:600;line-height:1.7">${d.explanation}</div>
        </div>
      </div>`;
  }

  function showWrong(hint) {
    const btn = $('#check-btn');
    btn.disabled = false;
    btn.textContent = 'Проверить';
    window.UI.sound.play('bad');
    $('#feedback').innerHTML = `
      <div class="alert warn">
        <div class="ico">🤔</div>
        <div><b>Пока не сходится.</b><br>${esc(hint || 'Проверьте вычисления или откройте разбор.')}</div>
      </div>`;
    const input = $('#answer-input');
    if (input) { input.focus(); input.select(); }
  }

  async function doReveal() {
    if (!current) return;
    const btn = $('#reveal-btn');
    btn.disabled = true;
    try {
      const d = await PQ.post('/api/exam/reveal', { token: current.token });
      revealed = true;
      $('#feedback').innerHTML = `
        <div class="alert info">
          <div class="ico">💡</div>
          <div>
            <b>Ответ: ${esc(d.answer)}</b>
            <div style="margin-top:6px;font-weight:600;line-height:1.7">${d.explanation}</div>
            <div class="tiny muted" style="margin-top:8px">Разбор открыт — награда за эту задачу не начисляется. Сгенерируйте новую, чтобы получить XP.</div>
          </div>
        </div>`;
    } catch (e) {
      toast(e.message, 'error');
      btn.disabled = false;
    }
  }
})();
