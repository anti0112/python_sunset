/* Кабинет учителя: сводка по классам, ученикам, темам и проверкам. */
(function () {
  const { $, esc, fmt } = window.UI;
  const PQ = window.PQ;

  let data = null;
  let query = '';
  let sort = 'weak';
  let loading = false;

  const SORTS = {
    weak: (a, b) => a.pct - b.pct || a.nick.localeCompare(b.nick, 'ru'),
    strong: (a, b) => b.pct - a.pct || a.nick.localeCompare(b.nick, 'ru'),
    overdue: (a, b) => b.overdue - a.overdue || a.pct - b.pct,
    name: (a, b) => a.nick.localeCompare(b.nick, 'ru'),
  };

  async function init() {
    await PQ.requireAuth();
    document.addEventListener('click', onClick);
    document.addEventListener('input', onInput);
    document.addEventListener('change', onChange);
    await load();
  }

  async function load() {
    if (loading) return;
    loading = true;
    const root = $('#teacher-root');
    if (root && !data) {
      root.innerHTML = '<div class="loading-box"><span class="ico">⏳</span> Собираем аналитику...</div>';
    }
    try {
      data = await PQ.get('/api/teacher');
      render();
    } catch (err) {
      if (root) {
        root.innerHTML = `<div class="empty-state"><div class="ico">⚠️</div>
          <div class="empty-title">Не удалось загрузить аналитику</div>
          <p>${esc(err.message)}</p>
          <button class="btn" type="button" data-teacher-retry>Повторить</button></div>`;
      }
    } finally {
      loading = false;
    }
  }

  function render() {
    const root = $('#teacher-root');
    if (!root || !data) return;
    const intro = $('#teacher-intro');
    if (intro) intro.classList.toggle('hidden', !!data.canTeach);
    if (!data.canTeach) {
      root.innerHTML = emptyState();
      return;
    }
    root.innerHTML = [
      kpiCards(data.stats || {}),
      `<div class="teacher-grid">${classesCard()}${reviewCard()}</div>`,
      studentsCard(),
      topicsCard(),
    ].join('');
    paintStudents();
  }

  function emptyState() {
    return `<section class="card"><div class="empty-state">
      <div class="ico">🏫</div>
      <div class="empty-title">Пока нечего анализировать</div>
      <p>Кабинет учителя собирает данные из классов. Создай класс, пригласи учеников по коду и выдай первое задание — прогресс, темы и работы появятся здесь автоматически.</p>
      <div class="row" style="justify-content:center;gap:10px;flex-wrap:wrap">
        <a class="btn btn-coral" href="/classes/">Создать класс</a>
        <a class="btn btn-ghost" href="/homework/">Выдать домашку</a>
      </div>
    </div></section>`;
  }

  function kpiCards(st) {
    return `<div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon">👥</div>
        <div class="stat-value">${fmt(st.students)}</div>
        <div class="stat-label">Учеников</div>
        <div class="stat-sub">${fmt(st.active7)} активны за неделю</div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🏫</div>
        <div class="stat-value">${fmt(st.classes)}</div>
        <div class="stat-label">Классов</div>
        <div class="stat-sub">${fmt(st.assignments)} заданий</div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">📈</div>
        <div class="stat-value">${st.avgPct || 0}%</div>
        <div class="stat-label">Средний прогресс</div>
        <div class="stat-sub">${fmt(st.done)} из ${fmt(st.total)} выполнено</div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🔎</div>
        <div class="stat-value">${fmt(st.toReview)}</div>
        <div class="stat-label">На проверке</div>
        <div class="stat-sub">${fmt(st.weakTopics)} слабых тем</div>
      </div>
    </div>`;
  }

  function pctBar(pct) {
    const value = Math.max(0, Math.min(100, Number(pct) || 0));
    const tone = value >= 70 ? 'mint' : value >= 40 ? 'yellow' : 'coral';
    return `<div class="progress progress-sm ${tone}"><i style="width:${value}%"></i></div>`;
  }

  function classesCard() {
    const rows = data.classes.map(c => `<tr>
      <td><a href="/classes/?id=${c.id}"><b>${esc(c.name)}</b></a>
        <div class="tiny muted">${esc(c.subjectLabel)} · ${fmt(c.assignments)} заданий</div></td>
      <td>${fmt(c.members)}</td>
      <td style="min-width:130px">${pctBar(c.avgPct)}
        <div class="tiny muted">${c.done} / ${c.total}</div></td>
      <td>${c.overdue ? `<span class="tag coral">${fmt(c.overdue)}</span>` : '<span class="tiny muted">—</span>'}</td>
    </tr>`).join('');
    return `<section class="card">
      <div class="card-head"><h2>🏫 Классы</h2><span class="tag soft">${data.classes.length}</span></div>
      <div class="table-wrap"><table class="table">
        <thead><tr><th>Класс</th><th>Ученики</th><th>Прогресс</th><th>Просрочено</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>`;
  }

  function reviewCard() {
    const rows = data.review.map(r => `<div class="teacher-review">
      <div class="row" style="gap:9px;flex-wrap:nowrap">
        <span class="class-avatar">${esc(r.user.avatar || '🧙')}</span>
        <div><b>${esc(r.user.nick)}</b>
          <div class="tiny muted">${esc(r.classroomName)} · ${esc(ago(r.createdAt))}</div></div>
      </div>
      <div class="teacher-review-body">
        <b>${esc(r.homeworkTitle)}</b>
        <div class="tiny muted">Макс. ${fmt(r.maxScore)} баллов</div>
      </div>
      <a class="btn btn-sm btn-coral" href="${esc(r.url)}">Проверить</a>
    </div>`).join('');
    return `<section class="card">
      <div class="card-head"><h2>🔎 Очередь проверки</h2>
        <span class="tag ${rows ? 'yellow' : 'soft'}">${data.review.length}</span></div>
      ${rows || `<div class="empty-state"><div class="ico">✅</div>
        <div class="empty-title">Всё проверено</div>
        <p>Новые сданные работы появятся здесь.</p></div>`}
    </section>`;
  }

  function studentsCard() {
    return `<section class="card">
      <div class="card-head"><h2>👥 Ученики</h2>
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <input class="form-input" id="teacher-search" type="search" placeholder="🔎 Найти ученика"
            value="${esc(query)}" style="max-width:220px;padding:8px 12px">
          <select class="form-select" id="teacher-sort" style="max-width:190px;padding:8px 12px">
            <option value="weak"${sort === 'weak' ? ' selected' : ''}>Слабые сначала</option>
            <option value="overdue"${sort === 'overdue' ? ' selected' : ''}>Больше просрочек</option>
            <option value="strong"${sort === 'strong' ? ' selected' : ''}>Сильные сначала</option>
            <option value="name"${sort === 'name' ? ' selected' : ''}>По имени</option>
          </select>
          <a class="btn btn-sm btn-ghost" href="/api/teacher/export.csv?kind=students">⬇ CSV</a>
        </div>
      </div>
      <div class="table-wrap"><table class="table">
        <thead><tr><th>Ученик</th><th>Классы</th><th>Прогресс</th>
          <th>Просрочено</th><th>Тренажёр</th><th>Активность</th></tr></thead>
        <tbody id="teacher-students-body"></tbody>
      </table></div>
      <p class="tiny muted teacher-note" id="teacher-students-note"></p>
    </section>`;
  }

  function paintStudents() {
    const body = $('#teacher-students-body');
    if (!body) return;
    const q = query.trim().toLowerCase();
    const rows = data.students
      .filter(s => !q
        || s.nick.toLowerCase().includes(q)
        || s.classes.join(' ').toLowerCase().includes(q))
      .sort(SORTS[sort] || SORTS.weak);
    body.innerHTML = rows.length ? rows.map(studentRow).join('') : `<tr><td colspan="6">
      <div class="empty-state" style="padding:24px"><div class="ico">🔎</div>
      <div class="empty-title">Никого не нашли</div><p>Попробуй другое имя или класс.</p></div>
    </td></tr>`;
    const note = $('#teacher-students-note');
    if (note) {
      note.textContent = rows.length === data.students.length
        ? `Всего учеников: ${data.students.length}.`
        : `Показано ${rows.length} из ${data.students.length}.`;
    }
  }

  function studentRow(s) {
    const attemptPct = s.attempts ? Math.round(s.correct / s.attempts * 100) : 0;
    return `<tr>
      <td><div class="row" style="gap:9px;flex-wrap:nowrap">
        <span class="class-avatar">${esc(s.avatar || '🧙')}</span>
        <div><b>${esc(s.nick)}</b>
          <div class="tiny muted">${s.level} ур. · ${fmt(s.xp)} XP</div></div>
      </div></td>
      <td><div class="row" style="gap:5px;flex-wrap:wrap">
        ${s.classes.map((name, i) => `<a class="tag soft" href="/classes/?id=${s.classIds[i]}">${esc(name)}</a>`).join('')}
      </div></td>
      <td style="min-width:150px">${pctBar(s.pct)}
        <div class="tiny muted">${s.pct}% · ${s.done}/${s.total}</div></td>
      <td>${s.overdue ? `<span class="tag coral">${fmt(s.overdue)}</span>` : '<span class="tiny muted">—</span>'}</td>
      <td>${s.attempts ? `<b>${attemptPct}%</b>
        <div class="tiny muted">${fmt(s.correct)} из ${fmt(s.attempts)}</div>`
        : '<span class="tiny muted">нет попыток</span>'}</td>
      <td><span class="tiny">${esc(ago(s.lastActive))}</span></td>
    </tr>`;
  }

  function topicsCard() {
    if (!data.topics.length) {
      return `<section class="card">
        <div class="card-head"><h2>🧠 Слабые темы</h2></div>
        <div class="empty-state"><div class="ico">🧠</div>
          <div class="empty-title">Пока нет данных тренажёра</div>
          <p>Как только ученики начнут решать задания ЕГЭ, здесь появятся темы с процентом верных ответов.</p></div>
      </section>`;
    }
    const rows = data.topics.slice(0, 12).map(t => {
      const tone = t.pct >= 70 ? 'mint' : t.pct >= 40 ? 'yellow' : 'coral';
      return `<div class="teacher-topic">
        <div class="teacher-topic-num">${t.ege}</div>
        <div class="teacher-topic-main">
          <div class="row between" style="gap:10px;flex-wrap:wrap">
            <b>${esc(t.title)}</b>
            <span class="tag ${tone}">${t.pct}%</span>
          </div>
          <div class="tiny muted">${esc(t.topic || 'ЕГЭ')} · ${fmt(t.attempts)} попыток · ${fmt(t.students)} учеников</div>
          <div class="progress progress-sm ${tone}" style="margin-top:6px"><i style="width:${t.pct}%"></i></div>
        </div>
      </div>`;
    }).join('');
    return `<section class="card">
      <div class="card-head"><h2>🧠 Слабые темы</h2>
        <a class="btn btn-sm btn-ghost" href="/api/teacher/export.csv?kind=topics">⬇ CSV</a>
      </div>
      <p class="tiny muted teacher-note" style="margin:0 0 12px">Сортировка по проценту верных ответов: сверху темы, где ученикам нужна помощь.</p>
      <div class="teacher-topics">${rows}</div>
    </section>`;
  }

  function ago(value) {
    const raw = String(value || '').slice(0, 10);
    if (!raw) return 'не заходил';
    const d = new Date(raw + 'T00:00:00');
    if (Number.isNaN(d.getTime())) return raw;
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const diff = Math.round((today.getTime() - d.getTime()) / 86400000);
    if (diff <= 0) return 'сегодня';
    if (diff === 1) return 'вчера';
    if (diff < 7) return `${diff} дн. назад`;
    return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' });
  }

  function onClick(e) {
    if (e.target.closest('[data-teacher-retry]')) load();
  }

  function onInput(e) {
    if (e.target.id !== 'teacher-search') return;
    query = e.target.value;
    paintStudents();
  }

  function onChange(e) {
    if (e.target.id !== 'teacher-sort') return;
    sort = e.target.value;
    paintStudents();
  }

  init();
})();
