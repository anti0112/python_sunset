/* Python Quest — каталог курсов и страница курса в стиле Sunset Pop */
(function () {
  const { $, esc, fmt, toast, loading, errorBox } = window.UI;
  const PQ = window.PQ;

  let courses = [];
  let filter = 'all';
  let query = '';

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    window.UI.renderShell('lessons', {});
    paintNav();
    if ($('#courses-grid')) await loadCourses();
    if ($('#course-root')) await loadCourse();
  }

  function paintNav() {
    const box = $('#nav-user');
    if (!box) return;
    if (PQ.user) {
      box.innerHTML = `
        <a class="hero-mini" href="profile.html" title="Профиль">
          <span class="hero-mini-avatar">${esc(PQ.user.avatar || '🧙')}</span>
          <span class="hero-mini-name">${esc(PQ.user.nick)}</span>
        </a>
        <a class="btn btn-sm" href="dashboard.html">Кабинет</a>`;
    }
  }

  /* ---------------------------------------------------------------- CATALOG */
  async function loadCourses() {
    const box = $('#courses-grid');
    loading(box, 'Загрузка курсов...');
    try {
      const d = await PQ.get('/api/courses');
      courses = d.courses || [];
      renderCourses();
    } catch (e) {
      errorBox(box, e, loadCourses);
    }
  }

  function renderCourses() {
    const box = $('#courses-grid');
    const shown = courses.filter(c => {
      const okDiff = filter === 'all' || c.difficulty === filter;
      const text = (c.title + ' ' + (c.description || '')).toLowerCase();
      return okDiff && (!query || text.includes(query));
    });
    $('#courses-count').textContent = `${shown.length} из ${courses.length}`;
    if (!shown.length) {
      box.innerHTML = `<div class="card" style="grid-column:1/-1"><div class="empty">
        <div class="ico">🔎</div><h3>Ничего не найдено</h3>
        <p>Попробуй другой запрос или сбрось фильтры.</p>
        <button class="btn" id="reset-filters">Сбросить фильтры</button></div></div>`;
      $('#reset-filters').onclick = () => {
        filter = 'all'; query = '';
        $('#course-search').value = '';
        document.querySelectorAll('.chip[data-diff]').forEach(c => c.classList.toggle('active', c.dataset.diff === 'all'));
        renderCourses();
      };
      return;
    }
    box.innerHTML = shown.map(c => `
      <a class="course-card" href="${c.locked ? '#' : 'course.html?id=' + c.id}" data-id="${c.id}">
        <div class="cover">${c.icon || '📚'}${c.pct >= 100 ? '<span class="done-flag">🏁</span>' : ''}</div>
        <div class="body">
          <div class="row" style="gap:6px;flex-wrap:wrap">
            <span class="tag ${c.difficulty === 'EASY' ? 'mint' : c.difficulty === 'HARD' ? 'coral' : 'yellow'}">${esc(diffLabel(c.difficulty))}</span>
            <span class="tag soft">Ур. ${c.requiredLevel}+</span>
          </div>
          <h3>${esc(c.title)}</h3>
          <p class="muted small" style="font-weight:700">${esc(c.description || 'Курс Python Quest')}</p>
          <div class="meta">📚 ${c.lessonsCount} уроков · ✅ ${c.completedCount}/${c.lessonsCount}</div>
          <div class="progress progress-sm ${c.pct >= 100 ? 'mint' : ''}"><i style="width:${c.pct || 0}%"></i></div>
          <div class="foot">
            <b style="font-size:15px">${c.locked ? '🔒 Нужен ' + c.requiredLevel + ' ур.' : c.pct > 0 ? c.pct + '% пройдено' : 'Бесплатно'}</b>
            <span class="btn btn-sm ${c.locked ? '' : 'btn-coral'}">${c.locked ? 'Закрыт' : 'Открыть →'}</span>
          </div>
        </div>
      </a>`).join('');

    box.querySelectorAll('.course-card').forEach(card => {
      card.addEventListener('click', e => {
        const c = courses.find(x => x.id === +card.dataset.id);
        if (c && c.locked) {
          e.preventDefault();
          toast(`Курс откроется на ${c.requiredLevel} уровне`, 'error');
        }
      });
    });
  }

  function diffLabel(d) {
    return { EASY: 'Для новичков', MEDIUM: 'Средний', HARD: 'Сложный' }[d] || d || 'Курс';
  }

  const search = $('#course-search');
  if (search) {
    search.addEventListener('input', () => { query = search.value.trim().toLowerCase(); renderCourses(); });
    const searchBtn = $('#course-search-btn');
    if (searchBtn) searchBtn.onclick = () => { query = search.value.trim().toLowerCase(); renderCourses(); };
  }
  document.querySelectorAll('.chip[data-diff]').forEach(chip => {
    chip.addEventListener('click', () => {
      filter = chip.dataset.diff;
      document.querySelectorAll('.chip[data-diff]').forEach(c => c.classList.toggle('active', c === chip));
      renderCourses();
    });
  });

  /* ---------------------------------------------------------------- COURSE */
  async function loadCourse() {
    const root = $('#course-root');
    const id = PQ.params().get('id');
    if (!id) { errorBox(root, new Error('Не указан id курса'), null); return; }
    loading(root, 'Загрузка курса...');
    try {
      const d = await PQ.get('/api/courses/' + id);
      renderCourse(d);
    } catch (e) {
      errorBox(root, e, loadCourse);
    }
  }

  function plural(n, one, few, many) {
    const m = n % 100, k = n % 10;
    if (m >= 11 && m <= 14) return many;
    if (k === 1) return one;
    if (k >= 2 && k <= 4) return few;
    return many;
  }

  function renderCourse(d) {
    const c = d.course;
    const lessons = d.lessons || [];
    const root = $('#course-root');
    document.title = `${c.title} — Python Quest`;
    window.UI.setAppbarTitle(c.title, 'Курс');
    const next = lessons.find(l => !l.progress?.completed) || lessons[0];
    const done = lessons.filter(l => l.progress?.completed).length;
    const pct = c.pct || 0;

    root.innerHTML = `
      <section class="course-hero">
        <div class="wrap">
          <div class="crumbs"><a href="index.html">Главная</a> › <a href="courses.html">Курсы</a> › <span>${esc(c.title)}</span></div>
          <div class="row" style="gap:8px;flex-wrap:wrap">
            <span class="tag ${c.difficulty === 'EASY' ? 'mint' : c.difficulty === 'HARD' ? 'coral' : 'yellow'}">${esc(diffLabel(c.difficulty))}</span>
            <span class="tag soft">Ур. ${c.requiredLevel}+</span>
            ${pct >= 100 ? '<span class="tag mint">Пройден</span>' : ''}
          </div>
          <h1>${c.icon || '📚'} ${esc(c.title)}</h1>
          <p class="lead" style="max-width:640px;color:var(--ink)">${esc(c.description || 'Курс Python Quest с автопроверкой кода.')}</p>
          <div class="hero-meta" style="margin-top:18px">
            <span>📚 ${lessons.length} уроков</span>
            <span>🧠 ${lessons.reduce((s, l) => s + (l.quizCount || 0), 0)} ${plural(lessons.reduce((s, l) => s + (l.quizCount || 0), 0), 'задание', 'задания', 'заданий')}</span>
            <span>💻 ${lessons.reduce((s, l) => s + (l.monsterCount || 0), 0)} ${plural(lessons.reduce((s, l) => s + (l.monsterCount || 0), 0), 'практика', 'практики', 'практик')}</span>
            <span>✅ ${done} пройдено</span>
          </div>
        </div>
      </section>

      <div class="wrap course-layout">
        <div>
          <h2 style="margin-bottom:18px">Программа курса</h2>
          <div class="module">
            <div class="module-head">
              <div><div class="n">Курс</div>${esc(c.title)}</div>
              <span class="tag soft">${lessons.length} уроков</span>
            </div>
            <div class="module-body">
              ${lessons.map((l, i) => {
                const p = l.progress || {};
                const locked = c.locked;
                return `<a class="lesson-row ${p.completed ? 'done' : ''} ${locked ? 'locked' : ''}"
                          href="${locked ? '#' : 'lesson.html?id=' + l.id}" ${locked ? 'data-locked="1"' : ''}>
                  <div class="n">${p.completed ? '✓' : i + 1}</div>
                  <div class="t">
                    <b>${esc(l.icon || '📖')} ${esc(l.title)}</b>
                    <small>${l.quizCount} ${plural(l.quizCount, 'задание', 'задания', 'заданий')} · ${l.monsterCount} ${plural(l.monsterCount, 'практика', 'практики', 'практик')} · +${l.xpTotal} XP${p.pct ? ' · ' + p.pct + '%' : ''}</small>
                  </div>
                  <span class="arrow">${locked ? '🔒' : '→'}</span>
                </a>`;
              }).join('') || '<p class="muted" style="padding:10px">В курсе пока нет уроков.</p>'}
            </div>
          </div>
        </div>

        <aside>
          <div class="sidebar-card">
            <div class="tiny muted mb-1">Твой прогресс</div>
            <div class="row between mb-2">
              <b style="font-size:28px;letter-spacing:-1px">${pct}%</b>
              <span class="muted small" style="font-weight:800">${done} / ${lessons.length} уроков</span>
            </div>
            <div class="progress ${pct >= 100 ? 'mint' : ''} mb-3"><i style="width:${pct}%"></i></div>
            ${c.locked
              ? `<div class="alert warn" style="margin-top:0"><div class="ico">🔒</div><div>Курс откроется на <b>${c.requiredLevel}</b> уровне.</div></div>`
              : `<a href="${next ? 'lesson.html?id=' + next.id : 'courses.html'}" class="btn btn-coral btn-block btn-lg mb-2">${done ? 'Продолжить' : 'Начать курс'} →</a>`}
            <a href="practice.html" class="btn btn-block">К тренажёру ЕГЭ</a>
            <hr style="border:none;border-top:2px dashed var(--line);margin:20px 0">
            <div class="col" style="gap:10px;font-size:13.5px;font-weight:700">
              <div class="row between"><span class="muted">Уроков</span><b>${lessons.length}</b></div>
              <div class="row between"><span class="muted">Заданий</span><b>${lessons.reduce((s, l) => s + (l.quizCount || 0), 0)}</b></div>
              <div class="row between"><span class="muted">Доступ</span><b style="color:var(--sun-burnt)">Навсегда</b></div>
            </div>
          </div>
        </aside>
      </div>`;

    root.querySelectorAll('[data-locked]').forEach(a => {
      a.addEventListener('click', e => {
        e.preventDefault();
        toast(`Курс откроется на ${c.requiredLevel} уровне`, 'error');
      });
    });
  }
})();
