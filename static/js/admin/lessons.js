/* Python Quest — админка: список уроков, создание, дубли, удаление */
(function () {
  const { $, esc, fmt, toast, loading, errorBox, overlay, diffTag } = window.UI;
  const PQ = window.PQ;
  const DIFFS = ['EASY', 'MEDIUM', 'HARD'];

  let courses = [];
  let lessons = [];
  let filter = '';

  document.addEventListener('DOMContentLoaded', init);

  async function init() {
    const user = await AdminUI.boot('lessons');
    if (!user) return;
    filter = PQ.params().get('course') || '';
    try {
      const d = await PQ.get('/api/admin/courses');
      courses = d.courses;
      $('#course-filter').innerHTML = `<option value="">ВСЕ КУРСЫ</option>` +
        courses.map(c => `<option value="${c.id}" ${String(c.id) === filter ? 'selected' : ''}>${c.icon} ${esc(c.title)}</option>`).join('');
    } catch (e) { toast(e.message, 'error'); }

    $('#course-filter').onchange = e => { filter = e.target.value; load(); };
    $('#add-lesson').onclick = () => openForm(null);
    $('#lessons-content').addEventListener('click', e => {
      const edit = e.target.closest('[data-edit]');
      const dup = e.target.closest('[data-dup]');
      const del = e.target.closest('[data-del]');
      const pub = e.target.closest('[data-pub]');
      if (edit) location.href = '/admin/constructor/?lesson=' + edit.dataset.edit;
      if (dup) duplicate(Number(dup.dataset.dup));
      if (del) remove(Number(del.dataset.del));
      if (pub) togglePublish(Number(pub.dataset.pub));
    });
    load();
  }

  async function load() {
    const box = $('#lessons-content');
    loading(box, 'Загрузка уроков...');
    try {
      const d = await PQ.get('/api/admin/lessons' + (filter ? '?courseId=' + filter : ''));
      lessons = d.lessons;
      render();
    } catch (e) { errorBox(box, e, load); }
  }

  function render() {
    const box = $('#lessons-content');
    if (!lessons.length) {
      box.innerHTML = '<div class="card"><div class="empty-state"><span class="ico">📖</span><div class="pixel mb">УРОКОВ НЕТ</div><p>Создай урок или пересобери стандартные курсы на странице «Обзор».</p></div></div>';
      return;
    }
    box.innerHTML = `<div class="table-wrap"><table class="table admin-lessons">
      <thead><tr><th>ID</th><th>Урок</th><th>Курс</th><th>Сложность</th><th>Блоки</th><th>Статус</th><th>Обновлён</th><th></th></tr></thead>
      <tbody>${lessons.map(l => `<tr>
        <td>${l.id}</td>
        <td><div style="font-size:24px">${l.icon}</div><b>${esc(l.title)}</b><div class="muted" style="font-size:13px">${esc(l.description || '')}</div></td>
        <td>${esc(l.courseTitle || '—')}</td>
        <td>${diffTag(l.difficulty)}</td>
        <td><b>${l.blocksCount}</b> <span class="muted">· 🧠 ${l.quizCount} · ⚔️ ${l.monsterCount}</span></td>
        <td><button class="btn btn-small ${l.published ? 'btn-ghost' : 'btn-red'}" data-pub="${l.id}">${l.published ? '✅ ОПУБЛИКОВАН' : '🚫 СКРЫТ'}</button></td>
        <td class="muted" style="font-size:13px">${esc((l.updatedAt || '').slice(0, 16))}</td>
        <td style="white-space:nowrap">
          <button class="btn btn-small btn-yellow" data-edit="${l.id}">🛠 КОНСТРУКТОР</button>
          <button class="btn btn-small btn-blue" data-dup="${l.id}">⧉</button>
          <button class="btn btn-small btn-red" data-del="${l.id}">🗑</button>
        </td>
      </tr>`).join('')}</tbody>
    </table></div>`;
  }

  function openForm(lesson) {
    if (!courses.length) { toast('Сначала создай курс', 'error'); return; }
    const l = lesson || { title: '', icon: '📖', description: '', difficulty: 'EASY', published: true, courseId: filter || courses[0].id };
    const m = overlay(`
      <div class="modal-icon">📖</div>
      <h2>НОВЫЙ УРОК</h2>
      <div class="form-row" style="text-align:left">
        <div class="form-group"><label class="form-label">НАЗВАНИЕ</label><input class="form-input" id="l-title" value="${esc(l.title)}"></div>
        <div class="form-group"><label class="form-label">ИКОНКА</label><input class="form-input" id="l-icon" maxlength="4" value="${esc(l.icon)}"></div>
      </div>
      <div class="form-group" style="text-align:left"><label class="form-label">ОПИСАНИЕ</label><textarea class="form-textarea" id="l-desc" rows="3">${esc(l.description || '')}</textarea></div>
      <div class="form-row" style="text-align:left">
        <div class="form-group"><label class="form-label">КУРС</label><select class="form-select" id="l-course">${courses.map(c => `<option value="${c.id}" ${c.id === l.courseId ? 'selected' : ''}>${c.icon} ${esc(c.title)}</option>`).join('')}</select></div>
        <div class="form-group"><label class="form-label">СЛОЖНОСТЬ</label><select class="form-select" id="l-diff">${DIFFS.map(d => `<option ${d === l.difficulty ? 'selected' : ''}>${d}</option>`).join('')}</select></div>
      </div>
      <div class="form-group" style="text-align:left"><label class="form-check"><input type="checkbox" id="l-pub" ${l.published ? 'checked' : ''}> Опубликован</label></div>
      <div class="modal-actions">
        <button class="btn btn-ghost" data-cancel>ОТМЕНА</button>
        <button class="btn" data-save>💾 СОЗДАТЬ</button>
      </div>`, 'modal-wide');
    m.box.querySelector('[data-cancel]').onclick = () => m.close();
    m.box.querySelector('[data-save]').onclick = async () => {
      const body = {
        title: m.box.querySelector('#l-title').value.trim(),
        icon: m.box.querySelector('#l-icon').value.trim() || '📖',
        description: m.box.querySelector('#l-desc').value.trim(),
        courseId: Number(m.box.querySelector('#l-course').value),
        difficulty: m.box.querySelector('#l-diff').value,
        published: m.box.querySelector('#l-pub').checked ? 1 : 0,
        blocks: [],
      };
      if (!body.title) { toast('Название обязательно', 'error'); return; }
      try {
        const res = await PQ.post('/api/admin/lessons', body);
        m.close();
        toast('УРОК СОЗДАН. ДОБАВЬ БЛОКИ В КОНСТРУКТОРЕ', 'gold');
        location.href = '/admin/constructor/?lesson=' + res.id;
      } catch (e) { toast(e.message, 'error'); }
    };
  }

  async function duplicate(id) {
    try {
      const res = await PQ.post('/api/admin/lessons/' + id + '/duplicate');
      toast('КОПИЯ СОЗДАНА (СКРЫТА)', 'info');
      load();
      return res;
    } catch (e) { toast(e.message, 'error'); }
  }

  async function remove(id) {
    const l = lessons.find(x => x.id === id);
    const ok = await window.UI.confirm('УДАЛИТЬ УРОК?', `«${esc(l?.title || id)}» и прогресс по нему будут удалены.`, 'УДАЛИТЬ');
    if (!ok) return;
    try {
      await PQ.del('/api/admin/lessons/' + id);
      toast('УРОК УДАЛЁН', 'info');
      load();
    } catch (e) { toast(e.message, 'error'); }
  }

  async function togglePublish(id) {
    const l = lessons.find(x => x.id === id);
    if (!l) return;
    try {
      await PQ.patch('/api/admin/lessons/' + id, { published: l.published ? 0 : 1 });
      toast(l.published ? 'УРОК СКРЫТ' : 'УРОК ОПУБЛИКОВАН', 'info');
      load();
    } catch (e) { toast(e.message, 'error'); }
  }
})();
