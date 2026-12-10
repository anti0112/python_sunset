/* Python Quest — классы учителя: группы, код приглашения, задания и прогресс */
(function () {
  const { $, esc, toast, fmt, confirm } = window.UI;
  const PQ = window.PQ;

  const SUBJECT = { python: 'Python', ege: 'ЕГЭ', sql: 'SQL', mixed: 'Микс' };
  const KIND = {
    course: { ico: '📚', label: 'Курс' },
    lesson: { ico: '📖', label: 'Урок' },
    track: { ico: '🗺️', label: 'Трек' },
    exam: { ico: '🧠', label: 'Практика ЕГЭ' },
    project: { ico: '🧩', label: 'Проект' },
  };
  const STATUS = {
    done: ['mint', 'готово'],
    overdue: ['coral', 'просрочено'],
    active: ['yellow', 'в работе'],
    missing: ['soft', 'недоступно'],
  };

  let list = { owned: [], joined: [] };
  let detail = null;
  let options = null;
  let orgs = [];
  let kind = 'course';
  let tab = 'students';

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    if (!PQ.user) {
      $('#classes-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🔐</div><div class="empty-title">Войди в аккаунт</div>
        <p>Классы, задания учителя и прогресс учеников хранятся в профиле.</p>
        <a class="btn btn-coral" href="/login/?next=/classes/">Войти</a>
      </div></div>`;
      return;
    }
    wire();
    await load();
  }

  function wire() {
    document.addEventListener('click', onClick);
    document.addEventListener('submit', onSubmit);
    document.addEventListener('change', onChange);
  }

  async function load() {
    const id = Number(PQ.params().get('id') || 0);
    if (id) { await loadDetail(id); return; }
    await loadList();
  }

  async function loadList() {
    const root = $('#classes-root');
    try {
      const data = await Promise.all([PQ.get('/api/classrooms'), PQ.get('/api/orgs')]);
      list = data[0];
      orgs = (data[1].orgs || []).filter(o => o.canManage);
      renderList();
    } catch (e) {
      root.innerHTML = errorCard(e.message);
    }
  }

  async function loadDetail(id) {
    const root = $('#classes-root');
    try {
      if (!options) options = await PQ.get('/api/classrooms/options');
      detail = await PQ.get('/api/classrooms/' + id);
      if (detail.role === 'owner') {
        fillRefOptions();
      }
      renderDetail();
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🚫</div><div class="empty-title">Класс недоступен</div>
        <p>${esc(e.message)}</p>
        <a class="btn btn-coral" href="/classes/">← Все классы</a>
      </div></div>`;
    }
  }

  /* -------------------------------------------------------------- список */
  function renderList() {
    const root = $('#classes-root');
    const intro = $('#classes-intro');
    if (intro) intro.classList.remove('hidden');
    const owned = list.owned || [];
    const joined = list.joined || [];
    const code = (PQ.params().get('code') || '').toUpperCase();
    root.innerHTML = `
      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head">
              <h2>🏫 Мои классы</h2>
              <span class="tag soft">${owned.length}</span>
            </div>
            ${owned.length ? `<div class="class-grid">${owned.map(c => classCard(c, true)).join('')}</div>`
              : `<p class="muted" style="margin:0">Ты пока не ведёшь классы. Создай первый — код приглашения появится сразу.</p>`}
          </section>

          <section class="card">
            <div class="card-head">
              <h2>🎒 Классы, где я учусь</h2>
              <span class="tag soft">${joined.length}</span>
            </div>
            ${joined.length ? `<div class="class-grid">${joined.map(c => classCard(c, false)).join('')}</div>`
              : `<p class="muted" style="margin:0">Пока нет. Вступи по коду от учителя — задания и дедлайны появятся здесь.</p>`}
          </section>
        </div>

        <aside>
          <section class="card">
            <div class="card-head"><h2>➕ Создать класс</h2><span class="tag coral">учитель</span></div>
            <form id="create-class-form">
              <div class="field">
                <label for="class-name">Название</label>
                <input class="form-input" id="class-name" maxlength="80" placeholder="Например, 11А · информатика" required>
              </div>
              ${orgs.length ? `<div class="field">
                <label for="class-org">Организация</label>
                <select class="form-select" id="class-org">
                  ${orgs.map(o => `<option value="${o.id}">${esc(o.name)}${o.isPersonal ? ' · личный' : ''}</option>`).join('')}
                </select>
                <p class="tiny muted" style="margin:6px 0 0">Класс будет виден преподавателям организации. <a href="/orgs/">Команда →</a></p>
              </div>` : ''}
              <div class="field">
                <label for="class-subject">Предмет</label>
                <select class="form-select" id="class-subject">
                  <option value="python">Python</option>
                  <option value="ege">ЕГЭ по информатике</option>
                  <option value="sql">SQL</option>
                  <option value="mixed">Микс</option>
                </select>
              </div>
              <div class="field">
                <label for="class-desc">Описание <span class="hint">(необязательно)</span></label>
                <input class="form-input" id="class-desc" maxlength="400" placeholder="Цель класса или расписание">
              </div>
              <button class="btn btn-coral btn-block" type="submit">Создать класс</button>
            </form>
          </section>

          <section class="card">
            <div class="card-head"><h2>🔑 Вступить по коду</h2><span class="tag yellow">ученик</span></div>
            <form id="join-class-form">
              <div class="field">
                <label for="join-code">Код класса</label>
                <input class="form-input class-code-input" id="join-code" maxlength="12"
                       placeholder="ABC123" value="${esc(code)}" autocomplete="off" required>
              </div>
              <button class="btn btn-block" type="submit">Присоединиться</button>
            </form>
            <p class="tiny muted" style="margin:10px 0 0">Код выдаёт учитель. Вступить можно только из аккаунта.</p>
          </section>
        </aside>
      </div>`;
  }

  function classCard(c, owner) {
    const pct = Math.max(0, Math.min(100, Number(c.pct || 0)));
    const ownerRow = !owner && c.owner
      ? `<div class="tiny muted">Учитель: ${esc(c.owner.avatar || '🧑‍🏫')} ${esc(c.owner.nick || '—')}</div>`
      : '';
    const orgRow = c.org ? `<div class="tiny muted">🏢 ${esc(c.org.name)}</div>` : '';
    return `<a class="class-card" href="/classes/?id=${c.id}">
      <div class="row between" style="gap:8px;flex-wrap:wrap">
        <span class="tag coral">${esc(c.subjectLabel || SUBJECT[c.subject] || 'Python')}</span>
        <span class="tag soft">👥 ${fmt(c.members || 0)}</span>
      </div>
      <h3>${esc(c.name)}</h3>
      ${c.description ? `<p>${esc(c.description)}</p>` : ''}
      ${ownerRow}${orgRow}
      <div class="mini-progress"><i style="width:${pct}%"></i></div>
      <div class="row between tiny muted">
        <span>${owner ? 'средний прогресс' : `${c.done || 0} из ${c.total || 0} заданий`}</span>
        <b>${pct}%</b>
      </div>
      <div class="row between" style="gap:8px;flex-wrap:wrap;margin-top:2px">
        ${owner ? (c.role === 'teacher' ? '<span class="tag yellow">класс команды</span>' : `<span class="class-code">${esc(c.code || '')}</span>`) : '<span class="tiny muted">📌 заданий: ' + (c.assignments || 0) + '</span>'}
        <span class="btn btn-sm btn-coral">Открыть →</span>
      </div>
      ${c.overdue ? `<div class="tiny" style="color:var(--coral);font-weight:800">⚠ Просрочено: ${c.overdue}</div>` : ''}
    </a>`;
  }

  /* -------------------------------------------------------------- деталь */
  function renderDetail() {
    if (!detail) return;
    const intro = $('#classes-intro');
    if (intro) intro.classList.add('hidden');
    const c = detail.classroom;
    const canManage = !!detail.canManage;
    const isOwner = !!detail.isOwner;
    const hero = `
      <div class="page-head" style="padding-top:22px">
        <a href="/classes/" class="tiny" style="color:var(--coral);font-weight:800">← Все классы</a>
        <h1>🏫 ${esc(c.name)}</h1>
        <p class="lead">${esc(c.description || 'Класс без описания. Назначай задания и следи за прогрессом.')}</p>
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <span class="tag coral">${esc(c.subjectLabel || SUBJECT[c.subject] || 'Python')}</span>
          ${c.org ? `<a class="tag soft" href="/orgs/?id=${c.org.id}">🏢 ${esc(c.org.name)}</a>` : ''}
          <span class="tag soft">👥 ${fmt(detail.stats.members || 0)}</span>
          <span class="tag soft">📌 ${fmt(detail.stats.assignments || 0)}</span>
          ${canManage ? `<span class="tag yellow">Средний прогресс ${detail.stats.avgPct || 0}%</span>` : `<span class="tag mint">Мой прогресс ${detail.stats.myPct || 0}%</span>`}
          ${detail.stats.overdue ? `<span class="tag coral">⚠ Просрочено: ${detail.stats.overdue}</span>` : ''}
          ${canManage && !isOwner ? '<span class="tag yellow">класс команды</span>' : ''}
        </div>
      </div>`;

    const root = $('#classes-root');
    root.innerHTML = hero + (canManage ? detailOwner() : detailStudent());
    if (canManage) fillRefOptions();
  }

  function detailOwner() {
    const stats = detail.stats;
    return `
      <div class="class-hero">
        <div>
          <div class="tiny muted">Код приглашения</div>
          <div class="row" style="gap:10px;flex-wrap:wrap;margin-top:6px">
            <span class="class-code class-code-big" id="class-code">${esc(detail.classroom.code)}</span>
            <button class="btn btn-sm" type="button" id="copy-code">📋 Скопировать</button>
            <button class="btn btn-sm btn-ghost" type="button" id="rotate-code">↻ Новый код</button>
          </div>
          <p class="tiny muted" style="margin:8px 0 0">Отправь код ученикам или ссылку
            <b>/classes/?code=${esc(detail.classroom.code)}</b>. Старый код перестанет работать после смены.</p>
        </div>
        <div class="class-hero-stats">
          <div class="stat"><div class="v">${fmt(stats.members || 0)}</div><div class="l">учеников</div></div>
          <div class="stat"><div class="v">${fmt(stats.assignments || 0)}</div><div class="l">заданий</div></div>
          <div class="stat"><div class="v">${stats.avgPct || 0}%</div><div class="l">средний прогресс</div></div>
        </div>
      </div>

      <div class="mode-tabs">
        <button type="button" data-class-tab="students" class="${tab === 'students' ? 'active' : ''}">👥 Ученики · ${detail.members.length}</button>
        <button type="button" data-class-tab="assignments" class="${tab === 'assignments' ? 'active' : ''}">📌 Задания · ${detail.assignments.length}</button>
      </div>

      ${tab === 'students' ? ownerStudents() : ownerAssignments()}

      <section class="card" style="margin-top:18px">
        <div class="card-head"><h2>⚙️ Управление классом</h2><span class="tag ${detail.isOwner ? 'soft' : 'yellow'}">${detail.isOwner ? 'учитель' : 'команда'}</span></div>
        <div class="row" style="gap:10px;flex-wrap:wrap">
          ${detail.canDelete ? '<button class="btn btn-red btn-sm" type="button" id="delete-class">🗑 Удалить класс</button>' : ''}
          <a class="btn btn-sm" href="/homework/?class=${detail.classroom.id}">📝 Домашки класса</a>
          ${detail.classroom.org ? `<a class="btn btn-sm" href="/orgs/?id=${detail.classroom.org.id}">🧑‍🏫 Команда организации</a>` : ''}
          <a class="btn btn-sm btn-ghost" href="/classes/">← К списку классов</a>
        </div>
        <p class="tiny muted" style="margin:10px 0 0">${detail.canDelete ? 'Удаление убирает задания и список учеников. Прогресс учеников в курсах и тренажёре остаётся.' : 'Класс ведёт команда организации. Удалить его может учитель класса или владелец организации.'}</p>
      </section>`;
  }

  function ownerStudents() {
    const members = detail.members || [];
    if (!members.length) {
      return `<section class="card"><div class="empty-state">
        <div class="ico">👥</div><div class="empty-title">Пока никого</div>
        <p>Скопируй код и отправь ученикам. Как только они вступят, здесь появится прогресс по каждому заданию.</p>
      </div></section>`;
    }
    const rows = members.map(m => `
      <tr>
        <td>
          <div class="class-student">
            <span class="class-avatar">${esc(m.avatar || '🧙')}</span>
            <div><b>${esc(m.nick)}</b><div class="tiny muted">ур. ${m.level} · ${fmt(m.xp)} XP</div></div>
          </div>
        </td>
        <td style="min-width:150px">
          <div class="mini-progress"><i style="width:${m.pct}%"></i></div>
          <div class="tiny muted">${m.done} / ${m.total} · <b>${m.pct}%</b></div>
        </td>
        <td>${m.overdue ? `<span class="tag coral">${m.overdue}</span>` : '<span class="tag mint">0</span>'}</td>
        <td class="tiny muted">${fmtDate(m.lastActive) || '—'}</td>
        <td>
          <div class="row" style="gap:6px;flex-wrap:wrap">
            <button class="btn btn-sm" type="button" data-member-toggle="${m.id}">Подробнее</button>
            <button class="btn btn-sm btn-ghost" type="button" data-remove-member="${m.id}" data-nick="${esc(m.nick)}">Убрать</button>
          </div>
        </td>
      </tr>
      <tr class="class-member-detail hidden" id="member-${m.id}">
        <td colspan="5">${memberBreakdown(m)}</td>
      </tr>`).join('');
    return `<section class="card">
      <div class="card-head"><h2>👥 Ученики</h2><span class="tag soft">${members.length}</span></div>
      <div class="table-wrap"><table class="table">
        <thead><tr><th>Ученик</th><th>Прогресс</th><th>Просрочено</th><th>Был(а)</th><th>Действия</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>`;
  }

  function memberBreakdown(m) {
    const assigns = detail.assignments || [];
    if (!assigns.length) return `<span class="muted">В классе ещё нет заданий.</span>`;
    return `<div class="member-breakdown">${m.progress.map(p => {
      const a = assigns.find(x => x.id === p.assignmentId) || {};
      const [cls, label] = STATUS[p.status] || STATUS.active;
      return `<a class="member-assign" href="${esc(p.href || '#')}" target="_blank" rel="noopener">
        <span>${esc(p.icon || (KIND[a.kind] || {}).ico || '📌')}</span>
        <div><b>${esc(a.title || p.title || 'Задание')}</b>
          <div class="tiny muted">${esc((KIND[a.kind] || {}).label || '')}${a.dueAt ? ' · до ' + fmtDate(a.dueAt) : ''}${p.status === 'done' ? '' : ' · ' + p.done + '/' + p.total}</div>
        </div>
        <span class="tag ${cls}">${label}</span>
      </a>`;
    }).join('')}</div>`;
  }

  function ownerAssignments() {
    const assigns = detail.assignments || [];
    return `
      <section class="card">
        <div class="card-head"><h2>➕ Новое задание</h2><span class="tag coral">сразу всем</span></div>
        <form id="assign-form">
          <div class="form-row">
            <div class="field">
              <label for="assign-kind">Тип</label>
              <select class="form-select" id="assign-kind">
                ${Object.entries(KIND).map(([k, v]) => `<option value="${k}"${k === kind ? ' selected' : ''}>${v.ico} ${v.label}</option>`).join('')}
              </select>
            </div>
            <div class="field" style="flex:2">
              <label for="assign-ref">Что назначить</label>
              <select class="form-select" id="assign-ref"></select>
            </div>
            <div class="field" id="assign-target-wrap">
              <label for="assign-target">Нужно верных</label>
              <input class="form-input" type="number" id="assign-target" min="1" max="20" value="1">
            </div>
          </div>
          <div class="form-row">
            <div class="field">
              <label for="assign-due">Дедлайн <span class="hint">(необязательно)</span></label>
              <input class="form-input" type="date" id="assign-due" min="${new Date().toISOString().slice(0, 10)}">
            </div>
            <div class="field" style="flex:2">
              <label for="assign-note">Заметка для учеников</label>
              <input class="form-input" id="assign-note" maxlength="300" placeholder="Что сделать и на что обратить внимание">
            </div>
          </div>
          <button class="btn btn-coral" type="submit">Добавить задание</button>
        </form>
      </section>

      <section class="card">
        <div class="card-head"><h2>📌 Задания класса</h2><span class="tag soft">${assigns.length}</span></div>
        ${assigns.length ? `<div class="class-assign-list">${assigns.map(a => ownerAssignRow(a)).join('')}</div>`
          : `<div class="empty-state"><div class="ico">📌</div><div class="empty-title">Заданий пока нет</div>
             <p>Добавь курс для всей группы, отдельный номер ЕГЭ или проект — прогресс появится у каждого ученика.</p></div>`}
      </section>`;
  }

  function ownerAssignRow(a) {
    const k = KIND[a.kind] || { ico: '📌', label: a.kind };
    const total = detail.members.length;
    let done = 0;
    (detail.members || []).forEach(m => {
      const p = (m.progress || []).find(x => x.assignmentId === a.id);
      if (p && p.status === 'done') done += 1;
    });
    const pct = total ? Math.round(done / total * 100) : 0;
    return `<div class="class-assign">
      <div class="class-assign-ico">${k.ico}</div>
      <div class="class-assign-body">
        <div class="row between" style="gap:8px;flex-wrap:wrap">
          <b>${esc(a.title)}</b>
          <span class="tag soft">${esc(k.label)}</span>
        </div>
        <div class="tiny muted">${a.dueAt ? 'до ' + fmtDate(a.dueAt) : 'без дедлайна'}${a.note ? ' · ' + esc(a.note) : ''}</div>
        <div class="mini-progress"><i style="width:${pct}%"></i></div>
        <div class="tiny muted"><b>${done}</b> из ${total} учеников закрыли · ${pct}%</div>
      </div>
      ${a.kind === 'lesson' ? `<a class="btn btn-sm btn-ghost" href="/lessons/${Number(a.ref)}/teach/" target="_blank" rel="noopener" title="Провести урок">▶</a>` : ''}
      <button class="btn btn-sm btn-ghost" type="button" data-del-assign="${a.id}" title="Удалить задание">✕</button>
    </div>`;
  }

  function detailStudent() {
    const assigns = detail.assignments || [];
    const board = detail.leaderboard || [];
    return `
      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head"><h2>📌 Задания учителя</h2><span class="tag soft">${assigns.length}</span></div>
            ${assigns.length ? `<div class="class-assign-list">${assigns.map(studentAssignRow).join('')}</div>`
              : `<p class="muted" style="margin:0">Учитель ещё не добавил задания. Загляни позже.</p>`}
          </section>
        </div>
        <aside>
          <section class="card">
            <div class="card-head"><h2>🏆 Класс</h2><span class="tag soft">${board.length}</span></div>
            ${board.length ? `<div class="class-board">${board.map((m, i) => `
              <div class="class-board-row ${m.id === PQ.user.id ? 'me' : ''}">
                <span class="class-board-place">${i + 1}</span>
                <span class="class-avatar">${esc(m.avatar || '🧙')}</span>
                <div class="class-board-name"><b>${esc(m.nick)}</b><small>ур. ${m.level}</small></div>
                <b>${m.pct}%</b>
              </div>`).join('')}</div>`
              : '<p class="muted" style="margin:0">Пока никого нет.</p>'}
          </section>
          <section class="card">
            <div class="card-head"><h2>🧑‍🏫 Учитель</h2></div>
            <div class="row" style="gap:10px;align-items:center">
              <span class="class-avatar" style="font-size:26px">${esc((detail.classroom.owner || {}).avatar || '🧑‍🏫')}</span>
              <b>${esc((detail.classroom.owner || {}).nick || '—')}</b>
            </div>
            ${detail.classroom.org ? `<a class="tiny" style="display:inline-block;margin-top:8px;color:var(--coral);font-weight:800" href="/orgs/?id=${detail.classroom.org.id}">🏢 ${esc(detail.classroom.org.name)}</a>` : ''}
            <button class="btn btn-red btn-sm mt" type="button" id="leave-class">Выйти из класса</button>
            <a class="btn btn-ghost btn-sm mt" href="/homework/?class=${detail.classroom.id}">📝 Домашки класса</a>
          </section>
        </aside>
      </div>`;
  }

  function studentAssignRow(a) {
    const k = KIND[a.kind] || { ico: '📌', label: a.kind };
    const p = a.progress || {};
    const [cls, label] = STATUS[p.status] || STATUS.active;
    const overdue = p.status === 'overdue' && a.dueAt;
    return `<div class="class-assign">
      <div class="class-assign-ico">${k.ico}</div>
      <div class="class-assign-body">
        <div class="row between" style="gap:8px;flex-wrap:wrap">
          <b>${esc(a.title)}</b>
          <span class="tag ${cls}">${label}</span>
        </div>
        <div class="tiny muted">${esc(k.label)}${a.dueAt ? ' · до ' + fmtDate(a.dueAt) : ''}${overdue ? ' · просрочено' : ''}${a.note ? ' · ' + esc(a.note) : ''}</div>
        <div class="mini-progress"><i style="width:${Math.max(0, Math.min(100, Number(p.pct || 0)))}%"></i></div>
        <div class="row between tiny muted">
          <span>${p.status === 'done' ? 'Готово' : `${p.done || 0} из ${p.total || 0}`}</span>
          <b>${p.pct || 0}%</b>
        </div>
      </div>
      ${p.href ? `<a class="btn btn-sm btn-coral" href="${esc(p.href)}">Открыть</a>` : ''}
    </div>`;
  }

  /* -------------------------------------------------------------- действия */
  function onClick(e) {
    const tabBtn = e.target.closest('[data-class-tab]');
    if (tabBtn) { tab = tabBtn.dataset.classTab; renderDetail(); return; }
    const memberBtn = e.target.closest('[data-member-toggle]');
    if (memberBtn) {
      const row = document.getElementById('member-' + memberBtn.dataset.memberToggle);
      if (row) row.classList.toggle('hidden');
      return;
    }
    if (e.target.closest('#copy-code')) {
      const code = detail && detail.classroom ? detail.classroom.code : '';
      navigator.clipboard?.writeText(code).then(
        () => toast('Код скопирован 📋', 'info'),
        () => toast('Не удалось скопировать — выдели код вручную', 'error'));
      return;
    }
    if (e.target.closest('#rotate-code')) { rotateCode(); return; }
    if (e.target.closest('#delete-class')) { deleteClass(); return; }
    if (e.target.closest('#leave-class')) { leaveClass(); return; }
    const removeBtn = e.target.closest('[data-remove-member]');
    if (removeBtn) { removeMember(removeBtn.dataset.removeMember, removeBtn.dataset.nick); return; }
    const delBtn = e.target.closest('[data-del-assign]');
    if (delBtn) { deleteAssignment(delBtn.dataset.delAssign); return; }
  }

  async function onSubmit(e) {
    if (e.target.id === 'create-class-form') { e.preventDefault(); await createClass(e.target); }
    if (e.target.id === 'join-class-form') { e.preventDefault(); await joinClass(e.target); }
    if (e.target.id === 'assign-form') { e.preventDefault(); await addAssignment(e.target); }
  }

  function onChange(e) {
    if (e.target.id === 'assign-kind') {
      kind = e.target.value;
      fillRefOptions();
      const wrap = $('#assign-target-wrap');
      if (wrap) wrap.classList.toggle('hidden', kind !== 'exam');
    }
  }

  async function createClass(form) {
    const name = $('#class-name').value.trim();
    if (name.length < 3) { toast('Название — минимум 3 символа', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const orgSel = $('#class-org');
      const d = await PQ.post('/api/classrooms', {
        name,
        subject: $('#class-subject').value,
        description: $('#class-desc').value.trim(),
        orgId: orgSel ? Number(orgSel.value) : null,
      });
      toast('Класс создан 🏫', 'gold');
      location.href = '/classes/?id=' + d.classroom.id;
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function joinClass(form) {
    const code = $('#join-code').value.trim();
    if (!code) { toast('Введи код класса', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const d = await PQ.post('/api/classrooms/join', { code });
      toast('Ты в классе 🎒', 'gold');
      location.href = '/classes/?id=' + d.classroom.id;
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  function fillRefOptions() {
    const sel = $('#assign-ref');
    if (!sel || !options) return;
    let items = [];
    if (kind === 'course') {
      items = (options.courses || []).map(c => ({ v: c.id, label: `${c.icon} ${c.title} · ${c.lessons} ур.` }));
    } else if (kind === 'lesson') {
      items = (options.lessons || []).map(l => ({ v: l.id, label: `${l.icon} ${l.course} · ${l.title}` }));
    } else if (kind === 'track') {
      items = (options.tracks || []).map(t => ({ v: t.slug, label: `${t.icon} ${t.title}` }));
    } else if (kind === 'project') {
      items = (options.projects || []).map(p => ({ v: p.slug, label: `${p.icon} ${p.title}` }));
    } else {
      items = (options.exam || []).map(n => ({ v: n.ege, label: `№${n.ege} · ${n.title}` }));
    }
    sel.innerHTML = items.length
      ? items.map(x => `<option value="${esc(x.v)}">${esc(x.label)}</option>`).join('')
      : '<option value="">Нет доступных вариантов</option>';
    const wrap = $('#assign-target-wrap');
    if (wrap) wrap.classList.toggle('hidden', kind !== 'exam');
  }

  async function addAssignment(form) {
    const ref = $('#assign-ref').value;
    if (!ref) { toast('Выбери, что назначить', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      await PQ.post(`/api/classrooms/${detail.classroom.id}/assignments`, {
        kind,
        ref,
        target: $('#assign-target').value,
        dueAt: $('#assign-due').value,
        note: $('#assign-note').value.trim(),
      });
      toast('Задание добавлено, ученики получили уведомление 📌', 'gold');
      await loadDetail(detail.classroom.id);
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function deleteAssignment(id) {
    if (!await confirm('Удалить задание?', 'Ученики перестанут видеть его в классе. Прогресс в курсах и тренажёре останется.', 'УДАЛИТЬ')) return;
    try {
      await PQ.del(`/api/classrooms/${detail.classroom.id}/assignments/${id}`);
      toast('Задание удалено', 'info');
      await loadDetail(detail.classroom.id);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function removeMember(id, nick) {
    if (!await confirm('Убрать ученика?', `Ученик «${esc(nick)}» потеряет доступ к классу. Его прогресс в курсах сохранится.`, 'УБРАТЬ')) return;
    try {
      await PQ.post(`/api/classrooms/${detail.classroom.id}/members/${id}/remove`, {});
      toast('Ученик убран из класса', 'info');
      await loadDetail(detail.classroom.id);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function rotateCode() {
    if (!await confirm('Сменить код?', 'Старый код перестанет работать. Ученики, которые уже в классе, останутся.', 'СМЕНИТЬ', false)) return;
    try {
      const d = await PQ.post(`/api/classrooms/${detail.classroom.id}/rotate-code`, {});
      detail.classroom.code = d.code;
      renderDetail();
      toast('Новый код готов 🔑', 'gold');
    } catch (e) { toast(e.message, 'error'); }
  }

  async function deleteClass() {
    if (!await confirm('Удалить класс?', `Класс «${esc(detail.classroom.name)}» и все задания будут удалены. Это действие нельзя отменить.`, 'УДАЛИТЬ')) return;
    try {
      await PQ.del('/api/classrooms/' + detail.classroom.id);
      toast('Класс удалён', 'info');
      location.href = '/classes/';
    } catch (e) { toast(e.message, 'error'); }
  }

  async function leaveClass() {
    if (!await confirm('Выйти из класса?', 'Задания учителя больше не будут отображаться. Вернуться можно по коду.', 'ВЫЙТИ')) return;
    try {
      await PQ.post(`/api/classrooms/${detail.classroom.id}/leave`, {});
      toast('Ты вышел из класса', 'info');
      location.href = '/classes/';
    } catch (e) { toast(e.message, 'error'); }
  }

  /* -------------------------------------------------------------- утилиты */
  function fmtDate(value) {
    if (!value) return '';
    const s = String(value).slice(0, 10);
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
    return m ? `${m[3]}.${m[2]}.${m[1]}` : s;
  }

  function errorCard(message) {
    return `<div class="card"><div class="empty-state"><div class="ico">💀</div>
      <div class="empty-title">Не удалось загрузить классы</div>
      <p>${esc(message)}</p><button class="btn btn-coral" onclick="location.reload()">Попробовать снова</button>
    </div></div>`;
  }
})();
