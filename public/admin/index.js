/* Python Quest — админка: обзор, пользователи, экспорт/импорт */
(function () {
  const { $, esc, fmt, toast, loading, errorBox, overlay } = window.UI;
  const PQ = window.PQ;

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    const user = await AdminUI.boot('index.html');
    if (!user) return;
    load();

    $('#admin-content').addEventListener('click', e => {
      const edit = e.target.closest('[data-edit-user]');
      if (edit) openUser(Number(edit.dataset.editUser));
    });
  }

  async function load() {
    const box = $('#admin-content');
    loading(box, 'Загрузка статистики...');
    try {
      const d = await PQ.get('/api/admin/stats');
      render(d);
    } catch (e) {
      errorBox(box, e, load);
    }
  }

  function render(d) {
    const s = d.stats;
    const box = $('#admin-content');
    box.innerHTML = `
      <div class="flex-between mb">
<<<<<<< HEAD
        <h1 class="page-title" style="margin:0">📊 ОБЗОР ГИЛЬДИИ</h1>
=======
        <h1 class="page-title" style="margin:0">📊 ОБЗОР</h1>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
        <div class="btn-row">
          <button class="btn btn-blue btn-small" id="export-btn">⬇ ЭКСПОРТ JSON</button>
          <button class="btn btn-purple btn-small" id="import-btn">⬆ ИМПОРТ JSON</button>
          <button class="btn btn-red btn-small" id="reseed-btn">↺ ПЕРЕСОБРАТЬ КУРСЫ</button>
          <input type="file" id="import-file" accept="application/json" class="hidden">
        </div>
      </div>

      <div class="stats-grid">
<<<<<<< HEAD
        ${stat('👥', fmt(s.users), 'ГЕРОЕВ')}
=======
        ${stat('👥', fmt(s.users), 'ПОЛЬЗОВАТЕЛЕЙ')}
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
        ${stat('🐣', fmt(s.guests), 'ГОСТЕЙ')}
        ${stat('📚', fmt(s.courses), 'КУРСОВ')}
        ${stat('📖', fmt(s.lessons), 'УРОКОВ')}
        ${stat('🧩', fmt(s.blocks), 'БЛОКОВ')}
        ${stat('🎯', fmt(s.attempts), 'ПОПЫТОК')}
        ${stat('✅', fmt(s.correct), 'ВЕРНЫХ')}
        ${stat('🏁', fmt(s.completed), 'ПРОЙДЕНО')}
        ${stat('⚡', fmt(s.runs), 'ЗАПУСКОВ КОДА')}
      </div>

      <div class="dashboard-grid">
        <div class="card">
          <h2>🔥 ПОПУЛЯРНЫЕ УРОКИ</h2>
          ${d.popular.length ? `<div class="table-wrap"><table class="table">
            <thead><tr><th>Урок</th><th>Попыток</th></tr></thead>
            <tbody>${d.popular.map(r => `<tr><td>${r.icon || '📖'} ${esc(r.title)}</td><td><b>${fmt(r.cnt)}</b></td></tr>`).join('')}</tbody>
          </table></div>` : '<p class="muted">Пока нет данных.</p>'}
        </div>

        <div class="card">
          <h2>💀 САМЫЕ СЛОЖНЫЕ БЛОКИ</h2>
          ${d.hardBlocks.length ? `<div class="table-wrap"><table class="table">
            <thead><tr><th>Урок</th><th>Тип</th><th>Ошибок</th></tr></thead>
            <tbody>${d.hardBlocks.map(r => `<tr><td>${esc(r.title)}<br><span class="muted">${esc(r.block_id)}</span></td><td>${esc(r.kind)}</td><td><b>${fmt(r.fails)}</b> / ${fmt(r.total)}</td></tr>`).join('')}</tbody>
          </table></div>` : '<p class="muted">Пока нет данных.</p>'}
        </div>
      </div>

      <div class="card">
<<<<<<< HEAD
        <h2>🆕 НОВЫЕ ГЕРОИ</h2>
        <div class="table-wrap"><table class="table">
          <thead><tr><th>ID</th><th>Герой</th><th>XP</th><th>Золото</th><th>Роль</th><th>Создан</th><th></th></tr></thead>
=======
        <h2>🆕 НОВЫЕ ПОЛЬЗОВАТЕЛИ</h2>
        <div class="table-wrap"><table class="table">
          <thead><tr><th>ID</th><th>Пользователь</th><th>XP</th><th>Золото</th><th>Роль</th><th>Создан</th><th></th></tr></thead>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
          <tbody>${d.recentUsers.map(u => `<tr>
            <td>${u.id}</td>
            <td>${u.avatar} <b>${esc(u.nick)}</b></td>
            <td>${fmt(u.xp)}</td>
            <td>${fmt(u.gold)}</td>
<<<<<<< HEAD
            <td>${u.is_admin ? '👑 АДМИН' : (u.is_guest ? '🐣 ГОСТЬ' : '🧙 ГЕРОЙ')}</td>
=======
            <td>${u.is_admin ? '👑 АДМИН' : (u.is_guest ? '🐣 ГОСТЬ' : '👤 УЧЕНИК')}</td>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
            <td class="muted" style="font-size:13px">${esc((u.created_at || '').slice(0, 16))}</td>
            <td><button class="btn btn-small btn-blue" data-edit-user="${u.id}">✎ ПРАВИТЬ</button></td>
          </tr>`).join('')}</tbody>
        </table></div>
<<<<<<< HEAD
      </div>

      <div class="card card-dark">
        <h2>🐲 РЕЙД-БОСС</h2>
        <div class="flex-between">
          <div><div class="boss-monster" style="font-size:52px">${d.raid.icon}</div><div class="boss-name">${esc(d.raid.name)}</div></div>
          <div style="flex:1;min-width:220px">${bossBar(d.raid)}</div>
        </div>
=======
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      </div>`;

    $('#export-btn').onclick = exportAll;
    $('#import-btn').onclick = () => $('#import-file').click();
    $('#import-file').onchange = e => { if (e.target.files[0]) importFile(e.target.files[0]); e.target.value = ''; };
    $('#reseed-btn').onclick = reseed;
  }

  function stat(ico, value, label) {
    return `<div class="stat-card"><div class="stat-icon">${ico}</div><div class="stat-value">${value}</div><div class="stat-label">${label}</div></div>`;
  }

<<<<<<< HEAD
  function bossBar(r) {
    return `<div class="boss-hp" style="margin-top:0"><div class="boss-hp-fill" style="width:${r.pct}%"></div></div>
      <div class="boss-hp-text">HP: ${fmt(r.hp)} / ${fmt(r.hpMax)} · ГЕНЕРАЦИЯ ${r.generation}</div>`;
  }

=======
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
  async function openUser(id) {
    const d = await PQ.get('/api/admin/users');
    const u = d.users.find(x => x.id === id);
    if (!u) return;
    const m = overlay(`
<<<<<<< HEAD
      <div class="modal-icon">🧙</div>
=======
      <div class="modal-icon">👤</div>
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
      <h2>${esc(u.nick)}</h2>
      <div class="form-row" style="text-align:left">
        <div class="form-group"><label class="form-label">XP</label><input class="form-input" id="u-xp" type="number" min="0" value="${u.xp}"></div>
        <div class="form-group"><label class="form-label">ЗОЛОТО</label><input class="form-input" id="u-gold" type="number" min="0" value="${u.gold}"></div>
      </div>
      <div class="form-group" style="text-align:left">
        <label class="form-check"><input type="checkbox" id="u-admin" ${u.isAdmin ? 'checked' : ''}> Права администратора</label>
      </div>
      <p class="muted">Уровень ${u.level} · уроков пройдено: ${u.lessons}</p>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-cancel>ОТМЕНА</button>
        <button class="btn" data-save>💾 СОХРАНИТЬ</button>
      </div>`, 'modal-wide');
    m.box.querySelector('[data-cancel]').onclick = () => m.close();
    m.box.querySelector('[data-save]').onclick = async () => {
      try {
        await PQ.patch('/api/admin/users/' + id, {
          xp: Number(m.box.querySelector('#u-xp').value),
          gold: Number(m.box.querySelector('#u-gold').value),
          isAdmin: m.box.querySelector('#u-admin').checked,
        });
        m.close();
<<<<<<< HEAD
        toast('ГЕРОЙ ОБНОВЛЁН', 'gold');
=======
        toast('ПОЛЬЗОВАТЕЛЬ ОБНОВЛЁН', 'gold');
>>>>>>> bca8eabac10e547d28410799d12ed698f28b37a4
        load();
      } catch (e) { toast(e.message, 'error'); }
    };
  }

  async function exportAll() {
    try {
      const d = await PQ.get('/api/admin/export');
      const blob = new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'python-quest-export.json';
      a.click();
      URL.revokeObjectURL(url);
      toast('ЭКСПОРТ ГОТОВ ⬇', 'gold');
    } catch (e) { toast(e.message, 'error'); }
  }

  function importFile(file) {
    const reader = new FileReader();
    reader.onload = async e => {
      try {
        const data = JSON.parse(e.target.result);
        if (!data.lessons && !data.lesson) throw new Error('В файле нет уроков (lessons / lesson)');
        const res = await PQ.post('/api/admin/import', data);
        toast(`ИМПОРТ: ${res.lessonIds.length} уроков`, 'gold');
        load();
      } catch (err) { toast('Ошибка импорта: ' + err.message, 'error'); }
    };
    reader.readAsText(file);
  }

  async function reseed() {
    const ok = await window.UI.confirm('ПЕРЕСОБРАТЬ КУРСЫ?', 'Стандартные курсы будут перезаписаны из контент-файлов. Пользовательский прогресс по ним сохранится.', 'ПЕРЕСОБРАТЬ');
    if (!ok) return;
    try {
      const res = await PQ.post('/api/admin/reseed');
      toast(`ГОТОВО: уроков ${res.lessons}`, 'gold');
      load();
    } catch (e) { toast(e.message, 'error'); }
  }
})();
