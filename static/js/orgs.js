/* Python Quest — организации репетиторов: команда, роли, классы и лимиты */
(function () {
  const { $, esc, toast, fmt, confirm } = window.UI;
  const PQ = window.PQ;

  const ROLE = { owner: 'Владелец', teacher: 'Преподаватель', assistant: 'Помощник' };
  const PLAN = { pilot: 'Пилот', pro: 'Pro', studio: 'Studio' };

  let list = { orgs: [] };
  let detail = null;
  let options = { roles: [], plans: [] };

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    await PQ.loadUser();
    if (!PQ.user) {
      $('#orgs-root').innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🔐</div><div class="empty-title">Войди в аккаунт</div>
        <p>Организации, команда и классы хранятся в профиле.</p>
        <a class="btn btn-coral" href="/login/?next=/orgs/">Войти</a>
      </div></div>`;
      return;
    }
    document.addEventListener('click', onClick);
    document.addEventListener('submit', onSubmit);
    document.addEventListener('change', onChange);
    await load();
  }

  async function load() {
    const id = Number(PQ.params().get('id') || 0);
    if (id) { await loadDetail(id); return; }
    await loadList();
  }

  async function loadList() {
    const root = $('#orgs-root');
    try {
      list = await PQ.get('/api/orgs');
      if (!options.roles.length) options = await PQ.get('/api/orgs/options');
      renderList();
    } catch (e) {
      root.innerHTML = errorCard(e.message);
    }
  }

  async function loadDetail(id) {
    const root = $('#orgs-root');
    try {
      detail = await PQ.get('/api/orgs/' + id);
      if (!options.roles.length) options = await PQ.get('/api/orgs/options');
      renderDetail();
    } catch (e) {
      root.innerHTML = `<div class="card"><div class="empty-state">
        <div class="ico">🚫</div><div class="empty-title">Организация недоступна</div>
        <p>${esc(e.message)}</p>
        <a class="btn btn-coral" href="/orgs/">← Все пространства</a>
      </div></div>`;
    }
  }

  /* -------------------------------------------------------------- список */
  function renderList() {
    const root = $('#orgs-root');
    const intro = $('#orgs-intro');
    if (intro) intro.classList.remove('hidden');
    const orgs = list.orgs || [];
    const archived = list.archived || [];
    const personal = orgs.filter(o => o.isPersonal);
    const shared = orgs.filter(o => !o.isPersonal);
    root.innerHTML = `
      <div class="proj-layout">
        <div>
          <section class="card">
            <div class="card-head"><h2>🏢 Мои пространства</h2><span class="tag soft">${orgs.length}</span></div>
            ${orgs.length ? `<div class="org-grid">
              ${personal.map(orgCard).join('')}
              ${shared.map(orgCard).join('')}
            </div>` : '<p class="muted" style="margin:0">Пространств пока нет — создай организацию справа.</p>'}
          </section>

          ${archived.length ? `<section class="card">
            <div class="card-head"><h2>🗄 Архив</h2><span class="tag soft">${archived.length}</span></div>
            <div class="org-grid">${archived.map(o => `<div class="org-card">
              <div class="row between" style="gap:8px;flex-wrap:wrap">
                <span class="tag soft">архив</span>
                <span class="tag yellow">${esc(o.roleLabel || ROLE[o.role] || o.role)}</span>
              </div>
              <h3>${esc(o.name)}</h3>
              <div class="tiny muted">Классов: ${fmt(o.classes || 0)} · учеников: ${fmt(o.students || 0)}</div>
              <button class="btn btn-sm" type="button" data-restore-org="${o.id}">↩ Вернуть в работу</button>
            </div>`).join('')}</div>
          </section>` : ''}

          <section class="card">
            <div class="card-head"><h2>🎓 Как это работает</h2><span class="tag coral">команда</span></div>
            <div class="org-steps">
              <div><b>1. Создай организацию</b><span>Название школы или кабинета. Тариф «Пилот» — для первых учеников.</span></div>
              <div><b>2. Позови преподавателя</b><span>Он увидит классы организации и сможет вести свои. Помощник — только смотрит.</span></div>
              <div><b>3. Веди классы вместе</b><span>Передавай классы между учителями. Ученики и задания остаются на месте.</span></div>
            </div>
          </section>
        </div>

        <aside>
          <section class="card">
            <div class="card-head"><h2>➕ Создать организацию</h2><span class="tag coral">владелец</span></div>
            <form id="create-org-form">
              <div class="field">
                <label for="org-name">Название</label>
                <input class="form-input" id="org-name" maxlength="80" placeholder="Например, Школа Python" required>
              </div>
              <div class="field">
                <label for="org-plan">Тариф</label>
                <select class="form-select" id="org-plan">
                  ${(options.plans || []).map(p => `<option value="${esc(p.key)}">${esc(p.label)} · ${p.teachers} учит. / ${p.classes} кл.</option>`).join('')}
                </select>
              </div>
              <button class="btn btn-coral btn-block" type="submit">Создать</button>
            </form>
            <p class="tiny muted" style="margin:10px 0 0">Ты станешь владельцем. Личный кабинет останется отдельно.</p>
          </section>

          <section class="card">
            <div class="card-head"><h2>📦 Тарифы</h2></div>
            <div class="org-plans">
              ${(options.plans || []).map(p => `<div class="org-plan-row${p.key === 'pilot' ? ' current' : ''}">
                <b>${esc(p.label)}</b>
                <span>${p.teachers} преподавателей · ${p.classes} классов · ${fmt(p.students)} учеников</span>
              </div>`).join('')}
            </div>
            <p class="tiny muted" style="margin:10px 0 0">Лимиты мягкие: организация продолжает работать, но новые преподаватели и классы не добавляются сверх тарифа.</p>
          </section>
        </aside>
      </div>`;
  }

  function orgCard(o) {
    return `<a class="org-card" href="/orgs/?id=${o.id}">
      <div class="row between" style="gap:8px;flex-wrap:wrap">
        <span class="tag ${o.isPersonal ? 'soft' : 'coral'}">${o.isPersonal ? 'личный кабинет' : esc((o.plan || {}).label || 'Команда')}</span>
        <span class="tag yellow">${esc(o.roleLabel || ROLE[o.role] || o.role)}</span>
      </div>
      <h3>${esc(o.name)}</h3>
      <div class="org-stats">
        <span><b>${fmt(o.classes || 0)}</b><small>классов</small></span>
        <span><b>${fmt(o.teachers || 0)}</b><small>учителей</small></span>
        <span><b>${fmt(o.students || 0)}</b><small>учеников</small></span>
      </div>
      <div class="row between" style="gap:8px;flex-wrap:wrap">
        <span class="tiny muted">${o.isPersonal ? 'Только твои классы' : 'Общие классы команды'}</span>
        <span class="btn btn-sm btn-coral">Открыть →</span>
      </div>
    </a>`;
  }

  /* -------------------------------------------------------------- деталь */
  function renderDetail() {
    if (!detail) return;
    const intro = $('#orgs-intro');
    if (intro) intro.classList.add('hidden');
    const o = detail.organization;
    const plan = o.plan || {};
    const counts = detail.counts || {};
    const over = detail.overLimit || {};
    const owner = detail.isOwner;
    const hero = `
      <div class="page-head" style="padding-top:22px">
        <a href="/orgs/" class="tiny" style="color:var(--coral);font-weight:800">← Все пространства</a>
        <h1>🏢 ${esc(o.name)}</h1>
        <p class="lead">${o.isPersonal
          ? 'Личный кабинет: твои классы, задания и ученики. Пригласи коллег, чтобы вести классы вместе.'
          : 'Общее пространство преподавателей. Классы и ученики доступны команде, данные других организаций изолированы.'}</p>
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <span class="tag ${o.isPersonal ? 'soft' : 'coral'}">${o.isPersonal ? 'Личный' : esc(plan.label || 'Команда')}</span>
          <span class="tag yellow">${esc(detail.roleLabel || ROLE[detail.role] || detail.role)}</span>
          <span class="tag soft">👥 ${fmt(counts.teachers || 0)} учителей</span>
          <span class="tag soft">🏫 ${fmt(counts.classes || 0)} классов</span>
          <span class="tag soft">🎓 ${fmt(counts.students || 0)} учеников</span>
        </div>
      </div>`;

    const limits = `
      <section class="card">
        <div class="card-head"><h2>📊 Лимиты тарифа</h2><span class="tag ${Object.values(over).some(Boolean) ? 'coral' : 'mint'}">${esc(plan.label || 'Пилот')}</span></div>
        <div class="org-limits">
          ${limitRow('Преподаватели', counts.teachers, plan.teachers, over.teachers)}
          ${limitRow('Классы', counts.classes, plan.classes, over.classes)}
          ${limitRow('Ученики', counts.students, plan.students, over.students)}
        </div>
        <a class="btn btn-sm btn-ghost" style="margin-top:12px" href="/tariffs/?org=${o.id}">💳 Тарифы и подписка</a>
        ${owner && !o.isPersonal ? `<form id="org-setting-form" class="org-setting">
          <div class="field"><label for="org-title">Название</label>
            <input class="form-input" id="org-title" maxlength="80" value="${esc(o.name)}" required></div>
          <div class="field"><label for="org-plan-select">Тариф</label>
            <select class="form-select" id="org-plan-select">
              ${(options.plans || []).map(p => `<option value="${esc(p.key)}"${p.key === (plan.key || 'pilot') ? ' selected' : ''}>${esc(p.label)}</option>`).join('')}
            </select></div>
          <button class="btn btn-sm btn-coral" type="submit">Сохранить</button>
        </form>` : ''}
      </section>`;

    const members = `
      <section class="card">
        <div class="card-head"><h2>🧑‍🏫 Команда</h2><span class="tag soft">${detail.members.length}</span></div>
        <div class="table-wrap"><table class="table">
          <thead><tr><th>Участник</th><th>Роль</th><th>Классов</th><th>Действия</th></tr></thead>
          <tbody>${detail.members.map(memberRow).join('')}</tbody>
        </table></div>
        ${detail.members.length === 1 && !owner ? '<p class="tiny muted" style="margin:10px 0 0">В организации пока только владелец.</p>' : ''}
      </section>`;

    const classes = `
      <section class="card">
        <div class="card-head"><h2>🏫 Классы организации</h2><span class="tag soft">${detail.classes.length}</span></div>
        ${detail.classes.length ? `<div class="table-wrap"><table class="table">
          <thead><tr><th>Класс</th><th>Учитель</th><th>Ученики</th><th>Действия</th></tr></thead>
          <tbody>${detail.classes.map(classRow).join('')}</tbody>
        </table></div>`
          : `<div class="empty-state"><div class="ico">🏫</div><div class="empty-title">Классов пока нет</div>
             <p>Создай класс на странице «Классы» и выбери эту организацию.</p>
             <a class="btn btn-coral btn-sm" href="/classes/">Создать класс →</a></div>`}
      </section>`;

    const invite = owner ? `
      <section class="card">
        <div class="card-head"><h2>➕ Позвать в команду</h2><span class="tag coral">по нику</span></div>
        <form id="invite-org-form">
          <div class="field"><label for="invite-nick">Ник пользователя</label>
            <input class="form-input" id="invite-nick" maxlength="40" placeholder="Например, teacher_anna" required></div>
          <div class="field"><label for="invite-role">Роль</label>
            <select class="form-select" id="invite-role">
              ${(options.roles || []).map(r => `<option value="${esc(r.key)}">${esc(r.label)}</option>`).join('')}
            </select></div>
          <button class="btn btn-coral btn-block" type="submit">Пригласить</button>
        </form>
        <p class="tiny muted" style="margin:10px 0 0">Преподаватель видит и ведёт классы организации. Помощник только смотрит прогресс.</p>
      </section>` : `
      <section class="card">
        <div class="card-head"><h2>🔒 Управление</h2></div>
        <p class="muted" style="margin:0">Состав команды и тариф меняет владелец организации.</p>
      </section>`;

    const danger = owner && !o.isPersonal ? `
      <section class="card org-danger">
        <div class="card-head"><h2>⚙️ Опасная зона</h2><span class="tag coral">владелец</span></div>
        <div class="row" style="gap:10px;flex-wrap:wrap">
          <button class="btn btn-sm btn-ghost" type="button" id="archive-org">🗄 В архив</button>
          <button class="btn btn-sm btn-red" type="button" id="delete-org">🗑 Удалить организацию</button>
        </div>
        <p class="tiny muted" style="margin:10px 0 0">Архив скрывает пространство из списка. Удалить можно только пустую организацию без классов и участников.</p>
      </section>` : '';

    $('#orgs-root').innerHTML = hero + `
      <div class="proj-layout">
        <div>${members}${classes}</div>
        <aside>${limits}${invite}${danger}</aside>
      </div>`;
  }

  function limitRow(label, used, total, over) {
    const pct = total ? Math.min(100, Math.round((used || 0) / total * 100)) : 0;
    return `<div class="org-limit${over ? ' over' : ''}">
      <div class="row between"><span>${label}</span><b>${fmt(used || 0)} / ${fmt(total || 0)}</b></div>
      <div class="mini-progress"><i style="width:${pct}%"></i></div>
    </div>`;
  }

  function memberRow(m) {
    const isOwner = m.role === 'owner';
    const canManage = detail.isOwner;
    const actions = !canManage || isOwner
      ? (isOwner ? '<span class="tag soft">владелец</span>' : '<span class="tiny muted">—</span>')
      : `<div class="row" style="gap:6px;flex-wrap:wrap">
          <button class="btn btn-sm btn-ghost" type="button" data-remove-member="${m.id}" data-nick="${esc(m.nick)}">Убрать</button>
        </div>`;
    return `<tr>
      <td><div class="class-student">
        <span class="class-avatar">${esc(m.avatar || '🧑‍🏫')}</span>
        <div><b>${esc(m.nick)}</b><div class="tiny muted">ур. ${m.level}${m.status !== 'active' ? ' · неактивен' : ''}</div></div>
      </div></td>
      <td>${canManage && !isOwner ? `<select class="form-select org-role-select" data-member-role="${m.id}">
          <option value="teacher"${m.role === 'teacher' ? ' selected' : ''}>Преподаватель</option>
          <option value="assistant"${m.role === 'assistant' ? ' selected' : ''}>Помощник</option>
        </select>` : `<span class="tag ${isOwner ? 'coral' : 'soft'}">${esc(ROLE[m.role] || m.role)}</span>`}</td>
      <td>${m.classes ? `<a class="tag yellow" href="/classes/">${m.classes}</a>` : '<span class="tiny muted">0</span>'}</td>
      <td>${actions}</td>
    </tr>`;
  }

  function classRow(c) {
    const managers = detail.members.filter(m => m.role === 'owner' || m.role === 'teacher');
    const transfer = detail.isOwner && managers.length > 1
      ? `<div class="row" style="gap:6px;flex-wrap:wrap">
          <select class="form-select org-transfer-select" data-transfer-select="${c.id}">
            ${managers.map(m => `<option value="${m.id}"${m.id === c.owner.id ? ' selected' : ''}>${esc(m.nick)}</option>`).join('')}
          </select>
          <button class="btn btn-sm btn-ghost" type="button" data-transfer-class="${c.id}">Передать</button>
        </div>`
      : '';
    return `<tr>
      <td><a href="/classes/?id=${c.id}"><b>${esc(c.name)}</b></a>
        <div class="tiny muted">${esc(c.subjectLabel || c.subject || 'Python')}</div></td>
      <td><div class="class-student">
        <span class="class-avatar">${esc((c.owner || {}).avatar || '🧑‍🏫')}</span>
        <b>${esc((c.owner || {}).nick || '—')}</b>
      </div></td>
      <td>${fmt(c.members || 0)}</td>
      <td>${transfer || `<a class="btn btn-sm" href="/classes/?id=${c.id}">Открыть</a>`}</td>
    </tr>`;
  }

  /* -------------------------------------------------------------- действия */
  function onClick(e) {
    if (e.target.closest('#archive-org')) { archiveOrg(); return; }
    if (e.target.closest('#delete-org')) { deleteOrg(); return; }
    const restore = e.target.closest('[data-restore-org]');
    if (restore) { restoreOrg(restore.dataset.restoreOrg); return; }
    const remove = e.target.closest('[data-remove-member]');
    if (remove) { removeMember(remove.dataset.removeMember, remove.dataset.nick); return; }
    const transfer = e.target.closest('[data-transfer-class]');
    if (transfer) { transferClass(transfer.dataset.transferClass); return; }
  }

  async function onSubmit(e) {
    if (e.target.id === 'create-org-form') { e.preventDefault(); await createOrg(e.target); }
    if (e.target.id === 'invite-org-form') { e.preventDefault(); await invite(e.target); }
    if (e.target.id === 'org-setting-form') { e.preventDefault(); await saveSettings(e.target); }
  }

  async function onChange(e) {
    const role = e.target.closest('[data-member-role]');
    if (role) { await setRole(role.dataset.memberRole, role.value, role); }
  }

  async function createOrg(form) {
    const name = $('#org-name').value.trim();
    if (name.length < 3) { toast('Название — минимум 3 символа', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const d = await PQ.post('/api/orgs', { name, plan: $('#org-plan').value });
      toast('Организация создана 🏢', 'gold');
      location.href = '/orgs/?id=' + d.organization.id;
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function invite(form) {
    const nick = $('#invite-nick').value.trim();
    if (!nick) { toast('Укажи ник', 'error'); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      await PQ.post(`/api/orgs/${detail.organization.id}/members`, { nick, role: $('#invite-role').value });
      toast('Участник добавлен в команду 🧑‍🏫', 'gold');
      await loadDetail(detail.organization.id);
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function saveSettings(form) {
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      await PQ.patch('/api/orgs/' + detail.organization.id, {
        name: $('#org-title').value.trim(),
        plan: $('#org-plan-select').value,
      });
      toast('Настройки сохранены', 'gold');
      await loadDetail(detail.organization.id);
    } catch (err) {
      toast(err.message, 'error');
      btn.disabled = false;
    }
  }

  async function setRole(id, role, select) {
    select.disabled = true;
    try {
      await PQ.patch(`/api/orgs/${detail.organization.id}/members/${id}`, { role });
      toast('Роль обновлена', 'info');
      await loadDetail(detail.organization.id);
    } catch (err) {
      toast(err.message, 'error');
      select.disabled = false;
    }
  }

  async function removeMember(id, nick) {
    if (!await confirm('Убрать из команды?', `«${esc(nick)}» потеряет доступ к классам организации. Его личные классы останутся у него.`, 'УБРАТЬ')) return;
    try {
      await PQ.post(`/api/orgs/${detail.organization.id}/members/${id}/remove`, {});
      toast('Участник убран', 'info');
      await loadDetail(detail.organization.id);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function transferClass(classId) {
    const select = document.querySelector(`[data-transfer-select="${classId}"]`);
    if (!select) return;
    const ownerId = Number(select.value);
    if (!await confirm('Передать класс?', 'Новый учитель увидит учеников и задания, а прежний останется в команде.', 'ПЕРЕДАТЬ', false)) return;
    try {
      await PQ.post(`/api/orgs/${detail.organization.id}/classes/${classId}/transfer`, { ownerId });
      toast('Класс передан 🤝', 'gold');
      await loadDetail(detail.organization.id);
    } catch (e) { toast(e.message, 'error'); }
  }

  async function archiveOrg() {
    if (!await confirm('Архивировать организацию?', 'Пространство скроется из списка. Классы и данные останутся в базе.', 'В АРХИВ', false)) return;
    try {
      await PQ.post(`/api/orgs/${detail.organization.id}/archive`, {});
      toast('Организация в архиве 🗄', 'info');
      location.href = '/orgs/';
    } catch (e) { toast(e.message, 'error'); }
  }

  async function restoreOrg(id) {
    try {
      await PQ.post(`/api/orgs/${id}/restore`, {});
      toast('Организация возвращена в работу', 'gold');
      await loadList();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function deleteOrg() {
    if (!await confirm('Удалить организацию?', `«${esc(detail.organization.name)}» будет удалена. Сначала нужно убрать классы и участников.`, 'УДАЛИТЬ')) return;
    try {
      await PQ.del('/api/orgs/' + detail.organization.id);
      toast('Организация удалена', 'info');
      location.href = '/orgs/';
    } catch (e) { toast(e.message, 'error'); }
  }

  function errorCard(message) {
    return `<div class="card"><div class="empty-state"><div class="ico">💀</div>
      <div class="empty-title">Не удалось загрузить команду</div>
      <p>${esc(message)}</p><button class="btn btn-coral" onclick="location.reload()">Попробовать снова</button>
    </div></div>`;
  }
})();
